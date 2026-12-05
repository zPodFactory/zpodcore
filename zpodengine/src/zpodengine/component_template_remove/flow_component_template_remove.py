"""Delete a disabled component's staged OVA template (ff_endpoint_ova_staging) from
every endpoint vCenter, started by PUT /components/{id}/disable.

The template sits in <vmfolder>/components-staging/<component_uid>, once per vCenter
and VM folder, whatever the flag says now: it may have been staged while it was on.
Deploys made full clones of it, so no zPod VM depends on it.
"""

from prefect import flow
from prefect.states import Failed
from sqlmodel import select

from zpodcommon import models as M
from zpodcommon.enums import EndpointStatus
from zpodcommon.lib.vmware import vCenter
from zpodengine.lib import database, ova_staging, returned_failed

# The flow returns Failed when a vCenter fails: no engine traceback after it.
returned_failed.install()


def staging_targets() -> list[dict]:
    """One entry per vCenter and VM folder: endpoints sharing both share a template.
    `maintenance` names its endpoints in maintenance: the vCenter is left alone."""
    targets: dict[tuple[str, str], dict] = {}
    with database.get_session_ctx() as session:
        endpoints = session.exec(
            select(M.Endpoint)
            .where(M.Endpoint.status != EndpointStatus.DELETED)
            .order_by(M.Endpoint.id)
        ).all()
        for endpoint in endpoints:
            compute = endpoint.endpoints["compute"]
            key = (compute["hostname"], compute["vmfolder"])
            target = targets.setdefault(
                key,
                {
                    "host": key[0],
                    "vmfolder": key[1],
                    "name": endpoint.name,
                    "ids": [],
                    "maintenance": [],
                },
            )
            target["ids"].append(endpoint.id)
            if endpoint.status == EndpointStatus.MAINTENANCE:
                target["maintenance"].append(endpoint.name)
    return list(targets.values())


def remove_on(target: dict, uid: str) -> str:
    """Delete the template on one vCenter, unless a deploy is staging it right now
    (it holds the staging lock of one of the target's endpoints)."""
    claimed = []
    try:
        for endpoint_id in target["ids"]:
            if not ova_staging.try_claim(endpoint_id, uid):
                return "being staged by a deploy right now, left in place"
            claimed.append(endpoint_id)
        with vCenter.auth_by_endpoint(endpoint_id=target["ids"][0]) as vc:
            if ova_staging.remove_template(vc, vmfolder=target["vmfolder"], uid=uid):
                return "template deleted"
            return "no template"
    finally:
        for endpoint_id in claimed:
            ova_staging.release_claim(endpoint_id, uid)


@flow(
    name="component_template_remove",
    flow_run_name="{uid}-template-remove",
    log_prints=True,
)
def flow_component_template_remove(uid: str):
    failed = []
    for target in staging_targets():
        where = f"{target['name']} ({target['host']}, {target['vmfolder']})"
        if target["maintenance"]:
            names = ", ".join(target["maintenance"])
            print(f"{uid} on {where}: {names} in maintenance, left in place")
            continue
        try:
            print(f"{uid} on {where}: {remove_on(target, uid)}")
        except Exception as e:  # noqa: BLE001
            print(f"{uid} on {where}: FAILED {type(e).__name__}: {e}")
            failed.append(where)
    if failed:
        return Failed(
            message=f"component_template_remove: {uid} left on {', '.join(failed)}"
        )
