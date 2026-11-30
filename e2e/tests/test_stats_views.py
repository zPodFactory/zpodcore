"""The read-only views the web UI is built on: superadmin-only views refuse other
users, the settings registry and about page describe the running factory, and
the per-profile, per-library, per-user and access views agree with the lists
they summarise.

Calls the routes over HTTP: the suite installs zpodsdk/zcli from PyPI, which
lack these methods until the release.
"""

import httpx
import pytest

SUPERADMIN_ONLY = [
    "/stats/users/activity",
    "/stats/attention",
    "/stats/access",
    "/stats/endpoints/summary",
    "/settings/retention",
]


def api(e2e_config, path, token=None, **params):
    return httpx.get(
        f"{e2e_config.api_base_url.rstrip('/')}{path}",
        params={"include_excluded": True, **params},
        headers={"access_token": token or e2e_config.superadmin_token},
        timeout=120,
    )


def ok(r: httpx.Response):
    assert r.status_code == 200, f"{r.request.url}: {r.status_code} {r.text}"
    return r.json()


@pytest.mark.parametrize("path", SUPERADMIN_ONLY)
def test_superadmin_only_views_refuse_other_users(path, e2e_config, _role_identities):
    """A superadmin reads the view; a plain user gets 403, never a partial answer."""
    ok(api(e2e_config, path))
    user = _role_identities["test_user"]["token"]
    r = api(e2e_config, path, token=user)
    assert r.status_code == 403, f"{path} as a plain user: {r.status_code} {r.text}"


def test_settings_registry_describes_usage_collection(e2e_config):
    """The registry lists ff_usage_collect as a bool, on by default, and who reads it."""
    name = "ff_usage_collect"
    reg = {s["name"]: s for s in ok(api(e2e_config, "/settings/registry"))}
    assert name in reg, f"{name} missing from the registry: {sorted(reg)}"
    assert reg[name]["type"] == "bool", reg[name]
    assert reg[name]["default"] == "true", f"{name} should default to on: {reg[name]}"
    assert reg[name]["used_by"], f"{name} says nothing about what reads it"


def test_settings_retention_reports_each_table(e2e_config):
    """Each retention entry names its tables and gives a row count and size that are not negative."""
    rows = ok(api(e2e_config, "/settings/retention"))
    assert rows, "no retention entries"
    for r in rows:
        assert r["tables"], f"{r['name']} names no table"
        assert r["rows"] >= 0 and r["size_bytes"] >= 0, r


def test_about_reports_the_running_versions(e2e_config):
    """About gives the zpodapi, Prefect and Postgres versions the factory runs."""
    a = ok(api(e2e_config, "/stats/about"))
    assert a["zpodapi"], a
    assert a["prefect"], f"Prefect version missing (Prefect unreachable?): {a}"
    assert a["postgres"], f"Postgres version missing: {a}"
    assert isinstance(a["update_available"], bool)


def test_libraries_agree_with_the_component_list(e2e_config):
    """Per library, available / enabled / downloaded match what GET /components holds."""
    libs = ok(api(e2e_config, "/stats/libraries"))
    comps = ok(api(e2e_config, "/components"))
    assert libs, "no library"
    for lib in libs:
        mine = [c for c in comps if c["library_name"] == lib["name"] and c["status"] != "DELETED"]
        enabled = [c for c in mine if c["status"] == "ACTIVE"]
        downloaded = [c for c in enabled if c.get("download_status") == "COMPLETED"]
        got = (lib["available"], lib["enabled"], lib["downloaded"])
        want = (len(mine), len(enabled), len(downloaded))
        assert got == want, f"{lib['name']}: /stats/libraries {got}, /components {want}"
        assert lib["on_disk_gb"] >= 0 and lib["failed_downloads"] >= 0, lib


def test_profile_use_counts_the_shared_zpod(zcore_zpod, superadmin_client, e2e_config):
    """The shared zcore zPod's profile shows one active zPod and its deploy in 30 days."""
    profile = superadmin_client.zpods_get.sync(id=f"name={zcore_zpod}").profile
    uses = {p["profile"]: p for p in ok(api(e2e_config, "/stats/profiles", range="30d"))}
    assert profile in uses, f"{profile} missing from /stats/profiles"
    p = uses[profile]
    assert p["active_zpods"] >= 1, p
    assert p["deploys_30d"] >= 1 and p["runs_30d"] >= 1, p
    assert p["failed_30d"] <= p["runs_30d"], p


def test_user_activity_is_consistent(e2e_config):
    """Each user's zPod count is its zPod list, and failures never exceed deploys."""
    acts = ok(api(e2e_config, "/stats/users/activity"))
    assert acts, "no user activity"
    for a in acts:
        assert a["zpods"] == len(a["zpod_ids"]), a
        assert a["failed_30d"] <= a["deploys_30d"], a
        assert a["quota"] >= 0, a


def test_access_lists_the_test_identities(e2e_config, _role_identities):
    """The access view knows the suite's own users, with the right superadmin flag."""
    access = ok(api(e2e_config, "/stats/access"))
    users = {u["username"]: u for u in access["users"]}
    for role in ("test_admin", "test_user"):
        name = _role_identities[role]["username"]
        assert name in users, f"{name} missing from /stats/access"
        assert users[name]["superadmin"] is (role == "test_admin"), users[name]
    assert {"groups", "endpoints", "zpods"} <= access.keys()


def test_attention_items_are_well_formed(e2e_config):
    """Every attention item has a known severity, a title and an in-app link."""
    items = ok(api(e2e_config, "/stats/attention"))
    for i in items:
        assert i["severity"] in ("info", "warning", "critical"), i
        assert i["title"] and i["kind"], i
        assert i["link"].startswith("/"), f"link should stay in the app: {i}"
