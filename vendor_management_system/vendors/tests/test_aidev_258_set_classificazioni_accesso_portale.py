"""AIDEV-258: set proposti alla scelta di una classificazione e avviso
sull'utente di gestione primario nella creazione dell'accesso portale."""

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.messages.storage.fallback import FallbackStorage
from django.urls import reverse

from vendor_management_system.documents.models import (
    DocumentCatalog,
    DocumentSet,
)
from vendor_management_system.users.models import User
from vendor_management_system.vendors import category_sets
from vendor_management_system.vendors.admin import VendorAdmin
from vendor_management_system.vendors.category_sets import (
    apply_category_sets,
    summary_text,
)
from vendor_management_system.vendors.models import (
    Category,
    Company,
    Competence,
    CompetenceSet,
    DeletedVendor,
    ServiceSet,
    ServiceType,
    Vendor,
    VendorCompany,
)
from vendor_management_system.vendors.tests.factories import VendorFactory

PASSWORD = "test-pass-1234"


@pytest.fixture
def admin_client(client, db):
    superuser = User.objects.create_superuser(
        email="super-258@example.invalid", password=PASSWORD, role="admin"
    )
    client.login(email=superuser.email, password=PASSWORD)
    return client


@pytest.fixture
def categories(db):
    parent = Category.objects.create(code="T258P", name="Padre 258")
    child = Category.objects.create(
        code="T258C", name="Figlia 258", parent=parent
    )
    other = Category.objects.create(code="T258O", name="Altra 258")
    return parent, child, other


def _sets_for(client, *ids):
    url = reverse("admin:vendors_vendor_category_sets")
    return client.get(url, {"categories": ",".join(str(i) for i in ids)})


@pytest.mark.django_db
def test_category_sets_include_ancestors_and_skip_universal(
    admin_client, categories
):
    parent, child, other = categories
    DocumentSet.objects.create(name="Doc padre", category=parent)
    DocumentSet.objects.create(name="Doc altra", category=other)
    DocumentSet.objects.create(name="Doc universale", category=None)
    CompetenceSet.objects.create(name="Req figlia", category=child)
    ServiceSet.objects.create(
        name="Serv inattivo", category=child, is_active=False
    )

    data = _sets_for(admin_client, child.pk).json()

    assert [s["name"] for s in data["document_sets"]] == ["Doc padre"]
    assert [s["name"] for s in data["competence_sets"]] == ["Req figlia"]
    assert data["service_sets"] == []


@pytest.mark.django_db
def test_category_sets_empty_and_invalid_input(admin_client):
    data = _sets_for(admin_client).json()
    assert data["document_sets"] == []
    assert data["competence_sets"] == []
    assert data["service_sets"] == []
    assert _sets_for(admin_client, "non-un-uuid").status_code == 400


@pytest.mark.django_db
def test_category_sets_lists_editable_sections_of_the_vendor(
    admin_client, categories
):
    vendor = VendorFactory()
    VendorCompany.objects.create(vendor=vendor, company_id="IGEAM")
    url = reverse("admin:vendors_vendor_category_sets")

    data = admin_client.get(
        url, {"categories": str(categories[0].pk), "vendor": vendor.pk}
    ).json()

    assert [s["code"] for s in data["sections"]] == ["COMUNE", "IGEAM"]


def _catalog(db_prefix):
    docs = [
        DocumentCatalog.objects.create(name=f"{db_prefix} doc {i}")
        for i in range(3)
    ]
    comps = [
        Competence.objects.create(code=f"{db_prefix}C{i}", name=f"Req {i}")
        for i in range(2)
    ]
    root = ServiceType.objects.create(code=f"{db_prefix}R", name="Radice")
    servs = [
        ServiceType.objects.create(
            code=f"{db_prefix}S{i}", name=f"Serv {i}", parent=root
        )
        for i in range(2)
    ]
    return docs, comps, servs


@pytest.fixture
def two_sets(categories):
    """Due classificazioni i cui set condividono la voce di indice 1."""
    parent, child, _ = categories
    docs, comps, servs = _catalog("T258")
    for category, sl in ((parent, slice(0, 2)), (child, slice(1, 3))):
        DocumentSet.objects.create(
            name=f"Doc {category.code}", category=category
        ).document_types.set(docs[sl])
    for category, sl in ((parent, slice(0, 1)), (child, slice(0, 2))):
        CompetenceSet.objects.create(
            name=f"Req {category.code}", category=category
        ).competences.set(comps[sl])
        ServiceSet.objects.create(
            name=f"Serv {category.code}", category=category
        ).service_types.set(servs[sl])
    return categories


@pytest.mark.django_db
def test_apply_category_sets_dedupes_across_sets_and_reruns(two_sets):
    _, child, _ = two_sets
    vendor = VendorFactory()
    common = Company.objects.get(code="COMUNE")

    result = apply_category_sets(vendor, [child.pk], common)

    # Il set della figlia e quello del padre (antenato) condividono voci
    assert result["documents"] == {
        "added": 3,
        "skipped": 1,
        "over": 0,
        "common": 0,
    }
    assert result["competences"] == {"added": 2, "skipped": 1, "over": 0}
    assert result["services"] == {"added": 2, "skipped": 1, "over": 0}
    assert vendor.documents.count() == 3

    again = apply_category_sets(vendor, [child.pk], common)
    assert all(c["added"] == 0 for c in again.values())
    assert vendor.documents.count() == 3


@pytest.mark.django_db
def test_apply_category_sets_caps_rows_and_targets_chosen_section(
    two_sets, monkeypatch
):
    _, child, _ = two_sets
    vendor = VendorFactory()
    igeam = Company.objects.get(code="IGEAM")
    monkeypatch.setattr(category_sets, "MAX_ROWS_PER_TAB", 2)

    result = apply_category_sets(vendor, [child.pk], igeam)

    assert result["documents"]["added"] == 2
    assert result["documents"]["over"] == 1
    assert set(vendor.documents.values_list("company_id", flat=True)) == {
        "IGEAM"
    }
    assert "non aggiunti per il limite" in summary_text(result)


@pytest.mark.django_db
def test_admin_applies_requested_sets_only_on_allowed_section(
    admin_client, two_sets, rf
):
    _, child, _ = two_sets
    vendor = VendorFactory()
    VendorCompany.objects.create(vendor=vendor, company_id="IGEAM")
    model_admin = VendorAdmin(Vendor, AdminSite())

    def post(section):
        request = rf.post(
            "/",
            {
                "apply_sets_section": section,
                "apply_sets_categories": str(child.pk),
            },
        )
        request.user = User.objects.get(email="super-258@example.invalid")
        request.session = {}
        request._messages = FallbackStorage(request)
        return model_admin._apply_requested_sets(request, vendor)

    assert post("IGEAM") == "IGEAM"
    assert vendor.documents.filter(company_id="IGEAM").count() == 3
    # Sezione non presente sul fornitore: nulla viene applicato
    assert post("SICURA") is None
    assert not vendor.documents.filter(company_id="SICURA").exists()


@pytest.mark.django_db
def test_next_url_accepts_only_same_site(rf):
    def safe(url):
        request = rf.post("/", {"vms_next_url": url})
        return VendorAdmin._safe_next_url(request)

    assert safe("/admin/vendors/vendor/") == "/admin/vendors/vendor/"
    assert safe("https://evil.example/x") is None
    assert safe("") is None


def _portal_url(vendor):
    return reverse("admin:vendors_vendor_portal_access", args=[vendor.pk])


@pytest.mark.django_db
def test_portal_access_warns_when_primary_manager_missing(admin_client):
    vendor = VendorFactory(email="senza-gestore@example.invalid")

    content = admin_client.get(_portal_url(vendor)).content.decode()

    assert "utente di gestione primario" in content


@pytest.mark.django_db
def test_portal_access_create_assigns_requester_as_primary_manager(
    admin_client, settings
):
    settings.EMAIL_REDIRECT_TO = []
    vendor = VendorFactory(email="assegna-gestore@example.invalid")

    admin_client.post(_portal_url(vendor), {"action": "create"})

    vendor.refresh_from_db()
    assert vendor.managed_by.email == "super-258@example.invalid"


@pytest.mark.django_db
def test_portal_access_create_keeps_existing_primary_manager(
    admin_client, settings
):
    settings.EMAIL_REDIRECT_TO = []
    manager = User.objects.create_user(
        email="gestore-258@example.invalid",
        password=PASSWORD,
        role="bo_user",
    )
    vendor = VendorFactory(
        email="con-gestore@example.invalid", managed_by=manager
    )

    content = admin_client.get(_portal_url(vendor)).content.decode()
    admin_client.post(_portal_url(vendor), {"action": "create"})

    vendor.refresh_from_db()
    assert "verrà impostato in automatico" not in content
    assert vendor.managed_by.email == manager.email


@pytest.mark.django_db
def test_deferred_loading_does_not_recurse():
    """Il collector della cancellazione carica le righe con .only(): la
    memorizzazione dello stato di qualifica non deve rileggere i campi
    differiti (RecursionError)."""
    vendor = VendorFactory()
    VendorCompany.objects.create(vendor=vendor, company_id="IGEAM")

    section = VendorCompany.objects.only("pk").get(vendor=vendor)
    assert section._loaded_qualification is None
    assert Vendor.objects.only("vendor_code").get(pk=vendor.pk)


@pytest.mark.django_db
def test_admin_deletes_vendor_with_sections(admin_client):
    vendor = VendorFactory()
    VendorCompany.objects.create(vendor=vendor, company_id="IGEAM")
    url = reverse("admin:vendors_vendor_delete", args=[vendor.pk])

    assert admin_client.get(url).status_code == 200
    response = admin_client.post(url, {"post": "yes"})

    assert response.status_code == 302
    assert not Vendor.objects.filter(pk=vendor.pk).exists()


@pytest.mark.django_db
def test_common_scope_documents_always_go_to_common_section(two_sets):
    _, child, _ = two_sets
    # Una delle tre voci del catalogo diventa "comune a tutte le società"
    DocumentCatalog.objects.filter(name="T258 doc 0").update(scope="COMMON")
    vendor = VendorFactory()
    igeam = Company.objects.get(code="IGEAM")

    result = apply_category_sets(vendor, [child.pk], igeam)

    assert result["documents"]["common"] == 1
    by_section = {
        d.document_type.name: d.company_id for d in vendor.documents.all()
    }
    assert by_section["T258 doc 0"] == "COMUNE"
    assert by_section["T258 doc 1"] == "IGEAM"
    assert by_section["T258 doc 2"] == "IGEAM"
    assert "messi nella sezione Comune" in summary_text(result)


@pytest.mark.django_db
def test_changelist_has_delete_icon_next_to_vendor_code(admin_client):
    vendor = VendorFactory()

    content = admin_client.get(reverse("admin:vendors_vendor_changelist"))

    html = content.content.decode()
    assert reverse("admin:vendors_vendor_delete", args=[vendor.pk]) in html
    assert "fa-trash" in html


@pytest.mark.django_db
def test_single_delete_is_logged_with_user_and_details(admin_client):
    vendor = VendorFactory(
        name="Da eliminare Srl",
        vat_number="01234567890",
        email="x@example.invalid",
    )
    VendorCompany.objects.create(vendor=vendor, company_id="IGEAM")
    url = reverse("admin:vendors_vendor_delete", args=[vendor.pk])

    admin_client.post(url, {"post": "yes"})

    entry = DeletedVendor.objects.get()
    assert entry.vendor_code == vendor.pk
    assert entry.name == "Da eliminare Srl"
    assert entry.vat_number == "01234567890"
    assert entry.company_sections == "IGEAM"
    assert entry.deleted_by_email == "super-258@example.invalid"
    assert entry.source == DeletedVendor.SOURCE_ADMIN
    assert entry.deleted_at is not None


@pytest.mark.django_db
def test_bulk_delete_logs_each_vendor(admin_client):
    first, second = VendorFactory(), VendorFactory()

    admin_client.post(
        reverse("admin:vendors_vendor_changelist"),
        {
            "action": "delete_selected",
            "_selected_action": [first.pk, second.pk],
            "post": "yes",
        },
    )

    assert set(
        DeletedVendor.objects.values_list("vendor_code", flat=True)
    ) == {
        first.pk,
        second.pk,
    }
    assert not Vendor.objects.filter(pk__in=[first.pk, second.pk]).exists()
    assert {e.source for e in DeletedVendor.objects.all()} == {
        DeletedVendor.SOURCE_ADMIN_BULK
    }


@pytest.mark.django_db
def test_deleted_vendor_log_is_read_only(admin_client):
    vendor = VendorFactory()
    DeletedVendor.record(vendor, None)
    entry = DeletedVendor.objects.get()

    changelist = admin_client.get(
        reverse("admin:vendors_deletedvendor_changelist")
    )
    add = admin_client.get(reverse("admin:vendors_deletedvendor_add"))

    assert changelist.status_code == 200
    assert vendor.pk in changelist.content.decode()
    assert add.status_code == 403
    assert entry.deleted_by is None
