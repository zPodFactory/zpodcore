from prefect import flow

from zpodengine.lib.event_hooks import flow_hook
from zpodengine.zpod_component_add.zpod_component_add import (
    zpod_component_add,
)


@flow(
    name="zpod_component_add",
    on_failure=[flow_hook],
    on_completion=[flow_hook],
    on_cancellation=[flow_hook],
    on_crashed=[flow_hook],
    log_prints=True,
)
def flow_zpod_component_add(
    zpod_id: int,
    zpod_name: str,
    component_uid: str,
    host_id: int | None = None,
    hostname: str | None = None,
    vcpu: int | None = None,
    vmem: int | None = None,
    vnics: int | None = None,
    vdisks: list[int] | None = None,
    nested: bool | None = None,
    network: dict | None = None,
    vlan_id: int | None = None,
):
    # Call .result() on the returned future so the flow waits for all
    # tasks to complete. Without this, Prefect 3 marks the flow as
    # Completed immediately while tasks still run in the background.
    zpod_component_add(
        zpod_id=zpod_id,
        zpod_name=zpod_name,
        component_uid=component_uid,
        host_id=host_id,
        hostname=hostname,
        vcpu=vcpu,
        vmem=vmem,
        vnics=vnics,
        vdisks=vdisks,
        nested=nested,
        network=network,
        vlan_id=vlan_id,
    ).result()


if __name__ == "__main__":
    print(
        flow_zpod_component_add(
            zpod_id=1,
            zpod_name="Demo",
            component_uid="vcd-10.6.1.1",
        )
    )
