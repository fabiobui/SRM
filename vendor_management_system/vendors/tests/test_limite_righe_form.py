"""Limiti della scheda fornitore con molte righe (set di servizi).

Prima il form con troppe righe superava i 1000 campi di default di Django,
il server rispondeva 400 e le modifiche andavano perse. Il browser ora
blocca prima (static/admin/js/vms_form_limits.js) e il server ha un tetto
più alto come ultima rete di sicurezza.
"""

import re

import pytest
from django.conf import settings
from django.contrib.staticfiles import finders
from django.urls import reverse

from vendor_management_system.users.models import User
from vendor_management_system.vendors.admin import VendorAdmin
from vendor_management_system.vendors.models import (
    ServiceType,
    VendorCompany,
    VendorService,
)
from vendor_management_system.vendors.tests.factories import VendorFactory
from vendor_management_system.vendors.tests.test_vendor_admin_sections import (
    _formset_post_data,
)

pytestmark = pytest.mark.django_db


def _client_limits():
    path = finders.find("admin/js/vms_form_limits.js")
    source = open(path, encoding="utf-8").read()
    return {
        key: int(value) for key, value in re.findall(r"(\w+):\s*(\d+)", source)
    }


def test_limite_server_sopra_la_soglia_del_browser():
    limits = _client_limits()
    assert limits["maxFormFields"] < settings.DATA_UPLOAD_MAX_NUMBER_FIELDS
    assert settings.DATA_UPLOAD_MAX_NUMBER_FIELDS > 1000


def test_scheda_carica_gli_script_dei_limiti():
    scripts = VendorAdmin.Media.js
    for name in ("vms_form_limits.js", "form_size_guard.js"):
        assert f"admin/js/{name}" in scripts
        assert finders.find(f"admin/js/{name}")
    # le soglie devono essere definite prima di chi le legge
    assert scripts.index("admin/js/vms_form_limits.js") < scripts.index(
        "admin/js/form_size_guard.js"
    )
    assert scripts.index("admin/js/vms_form_limits.js") < scripts.index(
        "admin/js/set_applier_base.js"
    )


def test_salvataggio_oltre_1000_campi_non_da_400(client):
    vendor = VendorFactory()
    VendorCompany.objects.create(vendor=vendor, company_id="SICURA")
    user = User.objects.create_user(
        email="limite@example.invalid",
        password="x",
        role="admin",
        company_id="SICURA",
    )
    client.force_login(user)
    parent = ServiceType.objects.create(code="LIMP", name="parent")
    types = ServiceType.objects.bulk_create(
        [
            ServiceType(code=f"LIM{i}", name=f"servizio {i}", parent=parent)
            for i in range(150)
        ]
    )
    url = reverse("admin:vendors_vendor_change", args=[vendor.pk])
    url += "?sezione=SICURA"
    data = _formset_post_data(client.get(url))
    data["vendor_services-TOTAL_FORMS"] = str(len(types))
    for i, service_type in enumerate(types):
        prefix = f"vendor_services-{i}-"
        data.update(
            {
                prefix + "service_type": service_type.pk,
                prefix + "vendor": vendor.pk,
                prefix + "hourly_rate": "",
                prefix + "start_date": "",
                prefix + "end_date": "",
                prefix + "contract": "",
                prefix + "notes": "",
                prefix + "id": "",
            }
        )
    data["_save"] = "Salva"
    assert len(data) > 1000

    response = client.post(url, data)

    assert response.status_code == 302
    assert VendorService.objects.filter(vendor=vendor).count() == 150
