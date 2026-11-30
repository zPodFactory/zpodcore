"""Mark a pool's in-flight runs CRASHED when its worker starts.

A process pool's runs live in the worker's container: a restart (update, reboot,
`docker compose restart`) kills them, but Prefect keeps them RUNNING. With the pool's
concurrency limit of 1, that dead run would hold the only slot forever. At worker
start no run of the pool can be alive, so every in-flight one is dead.

    python -m zpodengine.lib.crash_dead_runs zpodengine-metrics
"""

import sys

from prefect import get_client
from prefect.client.schemas.filters import (
    FlowRunFilter,
    FlowRunFilterState,
    FlowRunFilterStateType,
    WorkPoolFilter,
    WorkPoolFilterName,
)
from prefect.client.schemas.objects import StateType
from prefect.states import Crashed

IN_FLIGHT = [StateType.RUNNING, StateType.PENDING, StateType.CANCELLING]
MESSAGE = "worker restarted while the run was in flight"


def crash_dead_runs(pool: str, client) -> list[str]:
    runs = client.read_flow_runs(
        flow_run_filter=FlowRunFilter(
            state=FlowRunFilterState(type=FlowRunFilterStateType(any_=IN_FLIGHT))
        ),
        work_pool_filter=WorkPoolFilter(name=WorkPoolFilterName(any_=[pool])),
    )
    for run in runs:
        client.set_flow_run_state(run.id, Crashed(message=MESSAGE), force=True)
        print(f"{pool}: {run.state_type.value} run {run.name} ({run.id}) set CRASHED")
    return [run.name for run in runs]


if __name__ == "__main__":
    with get_client(sync_client=True) as client:
        crash_dead_runs(sys.argv[1], client)
