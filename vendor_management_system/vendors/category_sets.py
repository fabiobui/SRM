"""Set legati alle classificazioni e loro applicazione a una sezione.

Quando nella scheda fornitore si aggiunge una classificazione, l'operatore può
applicare in blocco i set documentali, di requisiti e di servizi collegati
(antenati compresi). L'applicazione avviene lato server, sulla sezione scelta
(Comune o società), senza duplicare le voci già presenti.
"""

from vendor_management_system.documents.models import (
    Document,
    DocumentSet,
)
from vendor_management_system.vendors.models import (
    COMMON_SECTION,
    SCOPE_COMMON,
    Category,
    Company,
    CompetenceSet,
    ServiceSet,
    VendorCompetence,
    VendorService,
    category_scope_ids,
)

# Righe massime per tab e sezione: stessa soglia di vms_form_limits.js, oltre
# la quale il form della sezione supererebbe i campi accettati dal server.
MAX_ROWS_PER_TAB = 100

KIND_LABELS = {
    "documents": "Documenti",
    "competences": "Requisiti professionali",
    "services": "Servizi",
}


def category_scope(category_ids):
    """Id delle classificazioni indicate e dei loro antenati."""
    scope = []
    for category in Category.objects.filter(pk__in=category_ids):
        scope.extend(category_scope_ids(category))
    return scope


def sets_for_categories(category_ids):
    """Set attivi collegati alle classificazioni (antenati compresi), per
    tipo. Esclusi i set universali (categoria nulla): non dipendono dalla
    classificazione scelta."""
    scope = category_scope(category_ids)
    if not scope:
        return {"documents": [], "competences": [], "services": []}
    return {
        "documents": list(
            DocumentSet.objects.filter(
                is_active=True, category_id__in=scope
            ).prefetch_related("document_types")
        ),
        "competences": list(
            CompetenceSet.objects.filter(
                is_active=True, category_id__in=scope
            ).prefetch_related("competences")
        ),
        "services": list(
            ServiceSet.objects.filter(
                is_active=True, category_id__in=scope
            ).prefetch_related("service_types")
        ),
    }


def _add_rows(existing, candidates, make_row):
    """Aggiunge le voci mancanti fino a MAX_ROWS_PER_TAB. `existing` è
    l'insieme degli id già presenti nella sezione. Ritorna (aggiunte,
    già presenti, escluse per il limite)."""
    added = skipped = over = 0
    for item_id, item in candidates:
        if item_id in existing:
            skipped += 1
        elif len(existing) >= MAX_ROWS_PER_TAB:
            over += 1
        else:
            make_row(item)
            existing.add(item_id)
            added += 1
    return added, skipped, over


def apply_category_sets(vendor, category_ids, company):
    """Applica i set delle classificazioni alla sezione `company` del
    fornitore. Ritorna, per tipo, {"added", "skipped", "over"}; un set di
    tipo vuoto non compare."""
    sets = sets_for_categories(category_ids)
    result = {}

    # Documenti: ogni set porta il proprio stato predefinito. I tipi con
    # ambito "Comune" finiscono sempre nella sezione Comune, qualunque sia la
    # sezione scelta; gli altri nella sezione scelta.
    if sets["documents"]:
        common = Company.objects.get(code=COMMON_SECTION)
        existing = {}

        def present(target):
            if target.code not in existing:
                existing[target.code] = set(
                    Document.objects.filter(
                        vendor=vendor, company=target
                    ).values_list("document_type_id", flat=True)
                )
            return existing[target.code]

        added = skipped = over = moved = 0
        for document_set in sets["documents"]:
            for doc_type in document_set.document_types.all():
                target = common if doc_type.scope == SCOPE_COMMON else company
                rows = present(target)
                if doc_type.pk in rows:
                    skipped += 1
                elif len(rows) >= MAX_ROWS_PER_TAB:
                    over += 1
                else:
                    Document.objects.create(
                        vendor=vendor,
                        company=target,
                        document_type=doc_type,
                        status=document_set.default_status or "PENDING",
                    )
                    rows.add(doc_type.pk)
                    added += 1
                    if target.pk != company.pk:
                        moved += 1
        result["documents"] = {
            "added": added,
            "skipped": skipped,
            "over": over,
            "common": moved,
        }

    if sets["competences"]:
        existing = {
            str(c.competence_id)
            for c in VendorCompetence.objects.filter(
                vendor=vendor, company=company
            )
        }
        counts = [0, 0, 0]
        for competence_set in sets["competences"]:
            candidates = [
                (str(c.pk), c)
                for c in competence_set.competences.filter(is_active=True)
            ]
            part = _add_rows(
                existing,
                candidates,
                lambda c: VendorCompetence.objects.create(
                    vendor=vendor, company=company, competence=c
                ),
            )
            counts = [a + b for a, b in zip(counts, part, strict=True)]
        result["competences"] = dict(
            zip(("added", "skipped", "over"), counts, strict=True)
        )

    if sets["services"]:
        existing = {
            str(s.service_type_id)
            for s in VendorService.objects.filter(
                vendor=vendor, company=company
            )
        }
        counts = [0, 0, 0]
        for service_set in sets["services"]:
            # Solo i servizi specifici, come nell'inline Servizi
            candidates = [
                (str(st.pk), st)
                for st in service_set.service_types.filter(
                    is_active=True, parent__isnull=False
                )
            ]
            part = _add_rows(
                existing,
                candidates,
                lambda st: VendorService.objects.create(
                    vendor=vendor, company=company, service_type=st
                ),
            )
            counts = [a + b for a, b in zip(counts, part, strict=True)]
        result["services"] = dict(
            zip(("added", "skipped", "over"), counts, strict=True)
        )
    return result


def summary_text(result):
    """Riepilogo leggibile dell'esito di `apply_category_sets`."""
    parts = []
    for kind, label in KIND_LABELS.items():
        if kind not in result:
            continue
        counts = result[kind]
        text = f"{label}: {counts['added']} aggiunti"
        if counts.get("common"):
            text += (
                f" (di cui {counts['common']} comuni a tutte le società, "
                "messi nella sezione Comune)"
            )
        if counts["skipped"]:
            text += f", {counts['skipped']} già presenti"
        if counts["over"]:
            text += (
                f", {counts['over']} non aggiunti per il limite di "
                f"{MAX_ROWS_PER_TAB} righe"
            )
        parts.append(text)
    return "; ".join(parts)
