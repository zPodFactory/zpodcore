import json
import os

from zpodapi.components.component__schemas import ComponentViewFull, download_info


def test_download_info_from_json_and_reread_on_change(tmp_path):
    f = tmp_path / "c.json"

    def write(d, t):
        f.write_text(json.dumps(d) if isinstance(d, dict) else d)
        os.utime(f, (t, t))

    write({"component_download_engine": "customerconnect"}, 1000)
    assert download_info(str(f)) == ("customerconnect", "unsupported")
    write(
        {
            "component_download_engine": "https",
            "component_download_file": "https://dl.broadcom.com/${BROADCOM_DOWNLOAD_TOKEN}/PROD/x.ova",
        },
        2000,
    )
    assert download_info(str(f)) == ("https", "broadcom_token")
    write(
        {
            "component_download_engine": "https",
            "component_download_file": "https://cloud-images.ubuntu.com/x.ova",
        },
        3000,
    )
    assert download_info(str(f)) == ("https", "open")
    assert download_info(str(tmp_path / "missing.json")) == (None, None)
    write("not json", 4000)
    assert download_info(str(f)) == (None, None)


def test_component_url_from_the_library_json(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(
        json.dumps(
            {
                "component_url": "https://github.com/zPodFactory",
                "component_isnested": True,
            }
        )
    )
    base = {
        "id": 1,
        "component_uid": "zbox-12.5",
        "component_name": "zbox",
        "component_version": "12.5",
        "component_description": "zbox",
        "library_name": "default",
        "filename": "zbox.ova",
        "status": "ACTIVE",
        "file_checksum": "sha256:0",
    }
    view = ComponentViewFull(**base, jsonfile=str(f))
    assert view.component_url == "https://github.com/zPodFactory"
    assert view.component_isnested is True
    f.write_text(json.dumps({"component_name": "zbox"}))
    os.utime(f, (6000, 6000))
    view = ComponentViewFull(**base, jsonfile=str(f))
    assert view.component_url is None and view.component_isnested is None
    missing = ComponentViewFull(**base, jsonfile=str(tmp_path / "missing.json"))
    assert missing.component_url is None and missing.component_isnested is None
