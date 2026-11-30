"""One-off: read the default sizing of every library component already
downloaded (its JSON's component_deploy_sizing, else its OVA's hardware section),
and the sizing of the components of live zPods deployed before it was recorded
(their VM, read from vCenter). New downloads and deploys get theirs on their own.
Safe to run again."""

from prefect import flow
from sqlmodel import select

from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus
from zpodcommon.lib.vmware import vCenter
from zpodengine.lib import database
from zpodengine.lib.run_names import at_scheduled_time
from zpodengine.lib.sizing import default_sizing, record_sizing


@flow(
    name="components_sizing_backfill",
    flow_run_name=at_scheduled_time("sizing-backfill-run"),
    log_prints=True,
)
def flow_components_sizing_backfill():
    counts = {"components": 0, "ovf": 0, "json": 0, "none": 0}
    with database.get_session_ctx() as session:
        for component in session.exec(select(M.Component)).all():
            counts["components"] += 1
            sizing = default_sizing(component)
            counts[sizing["source"] if sizing else "none"] += 1
            if sizing != component.default_sizing:
                component.default_sizing = sizing
                session.add(component)
        session.commit()
    counts["zpod_components"] = zpod_components_backfill()
    print(f"components sizing backfill: {counts}")
    return counts


NESTED = ("vcsa",)  # installed by itself on a nested ESXi: no VM of its own


def zpod_components_backfill() -> dict:
    """Read the VM of each component of a live zPod that has no sizing yet."""
    out = {"recorded": 0, "no_vm": 0, "failed": 0}
    with database.get_session_ctx() as session:
        rows = session.exec(
            select(M.ZpodComponent)
            .join(M.Zpod)
            .where(M.Zpod.status != ZpodStatus.DELETED, M.ZpodComponent.vcpu.is_(None))
        ).all()
        by_zpod: dict[int, list] = {}
        for zc in rows:
            if zc.component.component_name not in NESTED:
                by_zpod.setdefault(zc.zpod_id, []).append(zc)
        for zpod_components in by_zpod.values():
            try:
                with vCenter.auth_by_zpod_endpoint(zpod=zpod_components[0].zpod) as vc:
                    for zc in zpod_components:
                        vm = vc.get_vm(name=zc.fqdn)
                        if vm is None:
                            out["no_vm"] += 1
                            continue
                        record_sizing(session, zc, vm)
                        out["recorded"] += zc.vcpu is not None
            except Exception as e:  # one unreachable endpoint doesn't stop the others
                print(f"{zpod_components[0].zpod.name}: {type(e).__name__}: {e}")
                out["failed"] += len(zpod_components)
    return out
