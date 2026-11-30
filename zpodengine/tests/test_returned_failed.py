import logging

import pytest
from prefect import flow
from prefect.exceptions import FailedRun
from prefect.flow_engine import run_flow
from prefect.states import Failed
from prefect.testing.utilities import prefect_test_harness

from zpodengine.lib import returned_failed
from zpodengine.lib.returned_failed import ENGINE_EXIT, DropReturnedFailed


def record(exc):
    return logging.LogRecord(
        "prefect.flow_runs",
        logging.ERROR,
        __file__,
        1,
        ENGINE_EXIT,
        None,
        (type(exc), exc, None),
    )


def test_drops_the_engine_record_of_a_returned_failed_state():
    assert not DropReturnedFailed().filter(record(FailedRun("1 of 1 vCenter failed")))


def test_keeps_a_raised_exception():
    assert DropReturnedFailed().filter(record(ValueError("real")))


@flow(retries=0, persist_result=False)
def returns_failed():
    return Failed(message="usage_collect: 1 of 1 vCenter failed: lab (vc.lab)")


@flow(retries=0, persist_result=False)
def raises():
    raise ValueError("real")


def test_a_deployment_style_run(caplog):
    """run_flow as a worker calls it: the returned Failed stays Failed, without the
    engine's traceback; a raised exception keeps it."""
    returned_failed.install()
    logger = logging.getLogger("prefect.flow_runs")
    with prefect_test_harness(), caplog.at_level(logging.ERROR):
        with pytest.raises(FailedRun, match="1 of 1 vCenter failed"):
            run_flow(returns_failed, return_type="result", error_logger=logger)
        assert ENGINE_EXIT not in caplog.text
        with pytest.raises(ValueError):
            run_flow(raises, return_type="result", error_logger=logger)
        assert ENGINE_EXIT in caplog.text
