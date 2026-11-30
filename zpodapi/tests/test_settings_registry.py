"""Settings page support: license masking, the known-settings registry, retention counts."""

from datetime import UTC, datetime, timedelta

from zpodapi.settings import setting__registry as registry
from zpodapi.settings.setting__registry import mask_license
from zpodcommon import models as M

NORMAL = {"access_token": "APITOKEN_NORMALUSER"}
SUPER = {"access_token": "APITOKEN_SUPERUSER"}


def test_mask_license():
    assert mask_license("AAAAA-BBBBB-CCCCC-DDDDD-EEEEE") == "AAAAA-…-EEEEE"
    assert mask_license("") == ""


def test_licenses_masked_for_non_superadmins(session, client):
    session.add(
        M.Setting(
            name="license_vcsa-8_vcenter",
            description="",
            value="AAAAA-BBBBB-CCCCC-DDDDD-EEEEE",
        )
    )
    session.commit()
    plain = {
        s["name"]: s["value"] for s in client.get("/settings", headers=NORMAL).json()
    }
    full = {
        s["name"]: s["value"] for s in client.get("/settings", headers=SUPER).json()
    }
    assert plain["license_vcsa-8_vcenter"] == "AAAAA-…-EEEEE"
    assert full["license_vcsa-8_vcenter"] == "AAAAA-BBBBB-CCCCC-DDDDD-EEEEE"
    one = client.get("/settings/name=license_vcsa-8_vcenter", headers=NORMAL).json()
    assert one["value"] == "AAAAA-…-EEEEE"


def test_registry(client):
    known = {
        k["name"]: k for k in client.get("/settings/registry", headers=NORMAL).json()
    }
    assert known["zpodfactory_metrics_keep_5m_days"] == {
        "name": "zpodfactory_metrics_keep_5m_days",
        "type": "days",
        "default": "14",
        "used_by": "metrics_rollup (5-minute samples)",
    }


def test_retention_counts(session, client):
    now = datetime.now(UTC).replace(tzinfo=None)
    for days in (1, 20, 40):
        session.add(M.HostUsageSample(resolution="5m", ts=now - timedelta(days=days)))
    session.commit()
    assert client.get("/settings/retention", headers=NORMAL).status_code == 403
    rows = {
        r["name"]: r for r in client.get("/settings/retention", headers=SUPER).json()
    }
    assert rows["zpodfactory_metrics_keep_5m_days"]["rows"] == 3
    one = client.get(
        "/settings/retention",
        params={"name": "zpodfactory_metrics_keep_5m_days", "days": 14},
        headers=SUPER,
    ).json()
    assert len(one) == 1 and one[0]["drops"] == 2


def test_per_user_quota_setting_refused(client):
    body = {"name": "ff_max_zpods_alice", "description": "", "value": "10"}
    r = client.post("/settings", json=body, headers=SUPER)
    assert r.status_code == 422
    assert "zcli user update alice --max-zpods N" in r.json()["detail"]
    body = {"name": "ff_max_zpods_per_user", "description": "", "value": "3"}
    assert client.post("/settings", json=body, headers=SUPER).status_code == 201


def test_every_secret_setting_is_masked():
    from zpodapi.settings.setting__schemas import SENSITIVE_SETTINGS

    secrets = {k.name for k in registry.KNOWN.values() if k.type == "secret"}
    assert "ff_unique_zpod_password" in secrets
    assert secrets <= SENSITIVE_SETTINGS
