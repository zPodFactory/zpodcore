import logging
import subprocess

import pytest

from zpodcommon.enums import ComponentDownloadStatus
from zpodengine.component_download import flow_component_download as dl

TOKEN_URL = "https://dl.broadcom.com/SECRET/PROD/COMP/ESX_HOST/esxi.iso"


@pytest.mark.parametrize(
    "stderr, status",
    [
        (
            "HTTP request sent, awaiting response... 404 Not Found\nERROR 404: Not Found.",
            "FAILED_NOT_FOUND",
        ),
        (
            "HTTP request sent, awaiting response... 403 Forbidden\nERROR 403: Forbidden.",
            "FAILED_AUTHENTICATION",
        ),
        (
            "HTTP request sent, awaiting response... 500 Internal Server Error",
            "FAILED_UNKNOWN",
        ),
    ],
)
def test_wget_http_error_maps_to_status(monkeypatch, caplog, tmp_path, stderr, status):
    seen = []
    monkeypatch.setattr(dl, "get_run_logger", lambda: logging.getLogger("dl"))
    monkeypatch.setattr(dl, "PRODUCTS_PATH", str(tmp_path))
    monkeypatch.setattr(dl, "update_db", lambda uid, s: seen.append(s))

    def run(**kw):
        raise subprocess.CalledProcessError(
            8, kw["args"], stderr=f"--  {TOKEN_URL}\n{stderr}".encode()
        )

    monkeypatch.setattr(dl.subprocess, "run", run)
    comp = dl.Component(
        component_uid="esxi-8.0u3c",
        component_name="esxi",
        component_version="8.0u3c",
        component_download_engine="https",
        component_dl_url=TOKEN_URL,
        component_download_file="esxi.iso",
        component_download_file_size="1 GB",
    )
    with pytest.raises(subprocess.CalledProcessError):
        dl.download_component.fn(comp)
    assert seen == [ComponentDownloadStatus(status)]
    assert "SECRET" not in caplog.text
