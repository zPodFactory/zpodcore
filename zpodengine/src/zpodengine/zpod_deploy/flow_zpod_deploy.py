from prefect import flow

from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus
from zpodcommon.lib.zpod_status import GONE, set_zpod_status
from zpodengine.lib import database
from zpodengine.lib.datastore_floor import zpod_datastore_floor
from zpodengine.lib.event_hooks import flow_hook
from zpodengine.lib.options import task_options_setup
from zpodengine.zpod_component_add.zpod_component_add import (
    zpod_component_add,
)
from zpodengine.zpod_deploy.zpod_deploy_1_prep import zpod_deploy_prep
from zpodengine.zpod_deploy.zpod_deploy_2_dnsmasq import zpod_deploy_dnsmasq
from zpodengine.zpod_deploy.zpod_deploy_3_networking import (
    zpod_deploy_networking,
)
from zpodengine.zpod_deploy.zpod_deploy_4_vapp import zpod_deploy_vapp
from zpodengine.zpod_deploy.zpod_deploy_5_get_profile import (
    zpod_deploy_get_profile,
)
from zpodengine.zpod_deploy.zpod_deploy_6_config_scripts import (
    zpod_deploy_config_scripts,
)
from zpodengine.zpod_deploy.zpod_deploy_7_finalize import (
    zpod_deploy_finalize,
)


def flow_failed(flow, flow_run, state):
    from prefect.logging.loggers import flow_run_logger

    logger = flow_run_logger(flow_run, flow)
    logger.info("FAILED")

    with database.get_session_ctx() as session:
        zpod = session.get(M.Zpod, flow_run.parameters["zpod_id"])
        if zpod.status in GONE:
            logger.info(f"zPod is {zpod.status}: leaving its status alone")
            return
        set_zpod_status(zpod, ZpodStatus.DEPLOY_FAILED)
        session.add(zpod)
        session.commit()


@flow(
    name="zpod_deploy",
    flow_run_name="Deploy {zpod_name}",
    on_failure=[flow_failed, flow_hook],
    on_completion=[flow_hook],
    on_cancellation=[flow_hook],
    on_crashed=[flow_hook],
    log_prints=True,
)
def flow_zpod_deploy(
    zpod_id: int,
    profile: str,
    zpod_name: str,
    enet_name: str | None,
):
    options = task_options_setup(prefix=zpod_name)

    # The endpoint's datastore keeps its free-space floor (D11): checked before
    # anything is created, so a full datastore fails the deploy at once.
    zpod_datastore_floor.with_options(
        **options(name="datastore floor"),
    ).submit(zpod_id=zpod_id, what=f"zpod deploy {zpod_name}").result()

    # Prep
    prep = zpod_deploy_prep.with_options(
        **options(name="prep"),
    ).submit(zpod_id=zpod_id)

    # Configure dnsmasq
    dnsmasq = zpod_deploy_dnsmasq.with_options(
        **options(name="dnsmasq"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[prep],
    )

    # Configure Top Level Networking
    networking = zpod_deploy_networking.with_options(
        **options(name="top level networking"),
    ).submit(
        zpod_id=zpod_id,
        enet_name=enet_name,
        wait_for=[dnsmasq],
    )

    # Create zPod vapp
    vapp = zpod_deploy_vapp.with_options(
        **options(name="vapp"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[networking],
    )

    # Get profile
    profile_obj = zpod_deploy_get_profile.with_options(
        **options(name="get_profile"),
    )(
        profile_name=profile,
        wait_for=[vapp],
    )

    # Deploy profile components
    last_component_item = None
    wait_for = [profile_obj]
    for profile_item in profile_obj:
        print(profile_item)
        if isinstance(profile_item, list):
            # Add in parallel
            last_component_item = [
                zpod_component_add(
                    zpod_id=zpod_id,
                    zpod_name=zpod_name,
                    component_uid=sub_profile_item.get("component_uid"),
                    host_id=sub_profile_item.get("host_id"),
                    hostname=sub_profile_item.get("hostname"),
                    vcpu=sub_profile_item.get("vcpu"),
                    vmem=sub_profile_item.get("vmem"),
                    vnics=sub_profile_item.get("vnics"),
                    vdisks=sub_profile_item.get("vdisks"),
                    nested=sub_profile_item.get("nested"),
                    network=sub_profile_item.get("network"),
                    vlan_id=sub_profile_item.get("vlan_id"),
                    wait_for=wait_for,
                )
                for sub_profile_item in profile_item
            ]
        else:
            # Add serial (wait for previous to finish)
            last_component_item = zpod_component_add(
                zpod_id=zpod_id,
                zpod_name=zpod_name,
                component_uid=profile_item.get("component_uid"),
                host_id=profile_item.get("host_id"),
                hostname=profile_item.get("hostname"),
                vcpu=profile_item.get("vcpu"),
                vmem=profile_item.get("vmem"),
                vnics=profile_item.get("vnics"),
                vdisks=profile_item.get("vdisks"),
                nested=profile_item.get("nested"),
                network=profile_item.get("network"),
                vlan_id=profile_item.get("vlan_id"),
                wait_for=wait_for,
            )
        wait_for = [last_component_item]

    # Execute config scripts
    config_scripts = zpod_deploy_config_scripts.with_options(
        **options(name="config_scripts"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[last_component_item],
    )

    # Finalize — call .result() on the final future so that any upstream
    # task failure propagates as an exception. Without this, Prefect 3
    # considers the flow Completed even if tasks failed (task failures
    # no longer auto-propagate). This ensures the on_failure hook fires.
    zpod_deploy_finalize.with_options(
        **options(name="finalize"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[config_scripts],
    ).result()


if __name__ == "__main__":
    flow_zpod_deploy(
        zpod_id=21,
        profile="sddc",
        zpod_name="kv8",
    )
