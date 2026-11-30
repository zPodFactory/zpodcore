from types import SimpleNamespace

from prefect.client.schemas.objects import StateType

from zpodengine.lib.crash_dead_runs import IN_FLIGHT, crash_dead_runs


class FakeClient:
    def __init__(self, runs):
        self.runs, self.filters, self.set = runs, None, []

    def read_flow_runs(self, flow_run_filter, work_pool_filter):
        self.filters = (flow_run_filter, work_pool_filter)
        return self.runs

    def set_flow_run_state(self, flow_run_id, state, force=False):
        self.set.append((flow_run_id, state.type, state.message, force))


def test_in_flight_runs_of_the_pool_are_forced_crashed(capsys):
    run = SimpleNamespace(
        id="r1", name="collection-run-15:00-UTC", state_type=StateType.RUNNING
    )
    client = FakeClient([run])
    assert crash_dead_runs("zpodengine-metrics", client) == ["collection-run-15:00-UTC"]
    runs, pools = client.filters
    assert pools.name.any_ == ["zpodengine-metrics"]  # never zpodengine-pool
    assert runs.state.type.any_ == IN_FLIGHT
    assert client.set == [
        ("r1", StateType.CRASHED, "worker restarted while the run was in flight", True)
    ]
    assert "collection-run-15:00-UTC (r1) set CRASHED" in capsys.readouterr().out


def test_nothing_in_flight_changes_nothing():
    client = FakeClient([])
    assert crash_dead_runs("zpodengine-metrics", client) == []
    assert client.set == []
