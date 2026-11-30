"""Sizing data: a deployed component records the sizing its VM got, and a library
component knows its default sizing from its OVA, so a profile's footprint is known
before deploy.

Calls the API over HTTP: the PyPI zpodsdk doesn't know the new fields yet.
"""

import time

import httpx


def api(e2e_config, path, **params):
    r = httpx.get(
        f"{e2e_config.api_base_url.rstrip('/')}{path}",
        params=params,
        headers={"access_token": e2e_config.superadmin_token},
        timeout=60,
    )
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text}"
    return r.json()


def zcore_of(e2e_config, zpod_name):
    comps = api(e2e_config, f"/zpods/name={zpod_name}/components")
    return next(c for c in comps if c["hostname"] == "zcore")


def test_deployed_sizing_is_what_the_vm_has(zcore_zpod, zcore_ssh, e2e_config):
    zcore = zcore_of(e2e_config, zcore_zpod)
    assert zcore["vcpu"] and zcore["vmem"] and zcore["vnics"] and zcore["vdisks"], zcore
    assert int(zcore_ssh("nproc").stdout) == zcore["vcpu"]
    mem_kb = int(zcore_ssh("awk '/MemTotal/ {print $2}' /proc/meminfo").stdout)
    assert abs(mem_kb / 2**20 - zcore["vmem"]) < 1, f"zcore sees {mem_kb} kB, recorded {zcore['vmem']} GB"
    # the system disk and the 1024 GiB filer disk added at deploy
    assert 1024 in zcore["vdisks"], zcore["vdisks"]


def test_library_default_sizing_comes_from_the_ova(zcore_zpod, e2e_config):
    prefect = e2e_config.prefect_api_url.rstrip("/")
    [dep] = httpx.post(f"{prefect}/deployments/filter", json={"deployments": {"name": {"any_": ["components_sizing_backfill"]}}}, timeout=30).json()
    run = httpx.post(f"{prefect}/deployments/{dep['id']}/create_flow_run", json={"state": {"type": "SCHEDULED"}}, timeout=30).json()
    deadline = time.monotonic() + 600
    while True:
        state = httpx.get(f"{prefect}/flow_runs/{run['id']}", timeout=30).json()["state"]["type"]
        if state in ("COMPLETED", "FAILED", "CRASHED", "CANCELLED") or time.monotonic() > deadline:
            break
        time.sleep(5)
    assert state == "COMPLETED", f"components_sizing_backfill ended {state}"

    zcore = zcore_of(e2e_config, zcore_zpod)
    uid = zcore["component"]["component_uid"]
    [lib] = [c for c in api(e2e_config, "/components", all=True) if c["component_uid"] == uid]
    default = lib["default_sizing"]
    assert default and default["source"] in ("ovf", "json"), lib
    # zcore deploys with its OVA's CPU and memory (no profile override here)
    assert (default["vcpu"], default["vmem"]) == (zcore["vcpu"], zcore["vmem"])
