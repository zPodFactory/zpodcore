"""The About page's facts: what runs, what is released, what changed. GitHub is read
at most every 6 hours; without network the page shows what is known locally."""

import logging
import os
import re

import httpx
from sqlalchemy import text

import zpodapi
from zpodcommon.lib.zpodengine_client import ZpodEngineClient

from . import stat__cache, stat__host

logger = logging.getLogger(__name__)

REPO = "zPodFactory/zpodcore"
WEB_REPO = "zPodFactory/zpodweb"
GITHUB_TTL = 6 * 3600


def _get(url: str) -> httpx.Response | None:
    try:
        r = httpx.get(
            url, timeout=5, follow_redirects=True, headers={"User-Agent": "zpodapi"}
        )
        return r if r.status_code == 200 else None
    except httpx.HTTPError as e:
        logger.info(f"about: {url}: {e}")
        return None


def latest_release(repo: str) -> dict | None:
    """The repository's latest GitHub release (tag, date, url), cached 6 hours."""

    def fetch():
        r = _get(f"https://api.github.com/repos/{repo}/releases/latest")
        if r is None:
            return None
        d = r.json()
        return {
            "version": (d.get("tag_name") or "").removeprefix("v"),
            "published_at": d.get("published_at"),
            "url": d.get("html_url"),
        }

    return stat__cache.cached(("latest_release", repo), fetch, ttl=GITHUB_TTL)


def changelog_section(version: str) -> str | None:
    """CHANGELOG.md's section for a version, read from its tag on GitHub, cached."""

    def fetch():
        r = _get(f"https://raw.githubusercontent.com/{REPO}/v{version}/CHANGELOG.md")
        return section(r.text, version) if r is not None else None

    return stat__cache.cached(("changelog", version), fetch, ttl=GITHUB_TTL)


def section(changelog: str, version: str) -> str | None:
    """The body of '## [version]' up to the next '## ['."""
    m = re.search(
        rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)",
        changelog,
        re.M | re.S,
    )
    return m.group(1).strip() if m else None


def newer(latest: str | None, running: str) -> bool:
    def parts(v):
        return tuple(int(x) for x in re.findall(r"\d+", v)[:3])

    try:
        return bool(latest) and parts(latest) > parts(running)
    except ValueError:
        return False


def prefect_ui_url(hostport: str | None, request_host: str | None) -> str | None:
    """Prefect's UI from ZPODENGINE_HOSTPORT (a port or host:port); an empty host or
    0.0.0.0 means every address, so the one the browser reached the API on."""
    if not hostport:
        return None
    host, _, port = hostport.rpartition(":")
    if host in ("", "0.0.0.0"):
        host = request_host
    return f"http://{host}:{port}" if host and port else None


def about(session, request_host: str | None = None) -> dict:
    api = zpodapi.__version__
    try:
        postgres = session.exec(text("show server_version")).one()[0]
    except Exception:
        session.rollback()
        postgres = None
    try:
        prefect = ZpodEngineClient().client.get("/admin/version").json()
    except Exception:
        prefect = None
    latest = latest_release(REPO)
    web_latest = latest_release(WEB_REPO)
    return {
        "zpodapi": api,
        "prefect": prefect if isinstance(prefect, str) else None,
        "postgres": postgres,
        "latest": latest,
        "update_available": newer((latest or {}).get("version"), api),
        "zpodweb_latest": web_latest,
        "changelog": changelog_section(api),
        "uptime_seconds": stat__host.uptime_seconds(),
        "host_status": stat__host.host_status(),
        "prefect_ui_url": prefect_ui_url(
            os.environ.get("ZPODENGINE_HOSTPORT"), request_host
        ),
    }
