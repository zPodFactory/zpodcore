from zpodapi.stats import stat__about, stat__cache

CHANGELOG = """# Changelog

## [Unreleased]

## [0.9.2] — 2026-10-29

### zPod API
- Fixed a thing.

## [0.9.1] — 2026-10-28

- Older.
"""


def test_changelog_section():
    assert stat__about.section(CHANGELOG, "0.9.2") == "### zPod API\n- Fixed a thing."
    assert stat__about.section(CHANGELOG, "1.0.0") is None


def test_newer():
    assert stat__about.newer("0.9.3", "0.9.2")
    assert stat__about.newer("0.10.0", "0.9.2")
    assert not stat__about.newer("0.9.2", "0.9.2")
    assert not stat__about.newer(None, "0.9.2")


def test_about_offline(client, monkeypatch):
    stat__cache.clear()
    monkeypatch.setattr(stat__about, "_get", lambda url: None)
    a = client.get(
        "/stats/about", headers={"access_token": "APITOKEN_NORMALUSER"}
    ).json()
    assert (
        a["zpodapi"]
        and a["latest"] is None
        and a["update_available"] is False
        and a["changelog"] is None
    )


def test_prefect_ui_url():
    f = stat__about.prefect_ui_url
    assert f("172.16.42.192:8060", "zpod.example") == "http://172.16.42.192:8060"
    assert f("0.0.0.0:8060", "10.42.111.1") == "http://10.42.111.1:8060"
    assert f("8060", "10.42.111.1") == "http://10.42.111.1:8060"
    assert f(None, "10.42.111.1") is None and f("", "10.42.111.1") is None


def test_about_prefect_ui_url_from_the_request_host(client, monkeypatch):
    stat__cache.clear()
    monkeypatch.setattr(stat__about, "_get", lambda url: None)
    monkeypatch.setenv("ZPODENGINE_HOSTPORT", "0.0.0.0:8060")
    a = client.get(
        "/stats/about", headers={"access_token": "APITOKEN_NORMALUSER"}
    ).json()
    assert a["prefect_ui_url"] == "http://testserver:8060"
    monkeypatch.delenv("ZPODENGINE_HOSTPORT")
    a = client.get(
        "/stats/about", headers={"access_token": "APITOKEN_NORMALUSER"}
    ).json()
    assert a["prefect_ui_url"] is None
