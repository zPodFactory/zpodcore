from prefect import flow

from zpodcommon import models as M
from zpodcommon.enums import ZpodStatus
from zpodcommon.lib.zpod_status import set_zpod_status
from zpodengine.lib import database
from zpodengine.lib.event_hooks import flow_hook
from zpodengine.lib.options import task_options_setup
from zpodengine.zpod_destroy.zpod_destroy_1_prep import zpod_destroy_prep
from zpodengine.zpod_destroy.zpod_destroy_2_dnsmasq import (
    zpod_destroy_dnsmasq,
)
from zpodengine.zpod_destroy.zpod_destroy_3_vapp import zpod_destroy_vapp
from zpodengine.zpod_destroy.zpod_destroy_4_networking import (
    zpod_destroy_networking,
)
from zpodengine.zpod_destroy.zpod_destroy_5_config_scripts import (
    zpod_destroy_config_scripts,
)
from zpodengine.zpod_destroy.zpod_destroy_6_finalize import (
    zpod_destroy_finalize,
)


def flow_failed(flow, flow_run, state):
    with database.get_session_ctx() as session:
        zpod = session.get(M.Zpod, flow_run.parameters["zpod_id"])
        set_zpod_status(zpod, ZpodStatus.DESTROY_FAILED, destroy=True)
        session.add(zpod)
        session.commit()


@flow(
    name="zpod_destroy",
    flow_run_name="Destroy {zpod_name}",
    on_failure=[flow_failed, flow_hook],
    on_completion=[flow_hook],
    on_cancellation=[flow_hook],
    on_crashed=[flow_hook],
    log_prints=True,
)
def flow_zpod_destroy(
    zpod_id: int,
    zpod_name: str,
):
    options = task_options_setup(prefix=zpod_name)

    prep = zpod_destroy_prep.with_options(
        **options(name="prep"),
    ).submit(
        zpod_id=zpod_id,
    )

    dnsmasq = zpod_destroy_dnsmasq.with_options(
        **options(name="dnsmasq"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[prep],
    )

    vapp = zpod_destroy_vapp.with_options(
        **options(name="vapp"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[prep],
    )

    networking = zpod_destroy_networking.with_options(
        **options(name="top level networking"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[vapp],
    )

    config_scripts = zpod_destroy_config_scripts.with_options(
        **options(name="config_scripts"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[dnsmasq, networking],
    )

    # Finalize — call .result() to propagate task failures to the flow
    # (Prefect 3 no longer auto-propagates). Ensures on_failure fires.
    zpod_destroy_finalize.with_options(
        **options(name="finalize"),
    ).submit(
        zpod_id=zpod_id,
        wait_for=[config_scripts],
    ).result()


if __name__ == "__main__":
    flow_zpod_destroy(
        zpod_id=3,
        zpod_name="abc",
    )
