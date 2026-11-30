"""Keep a flow's own Failed state from ending its run log with a traceback.

A deployment run (worker) calls run_flow(return_type="result"): a flow that returns
Failed(message=...) makes Prefect raise FailedRun, which run_flow logs as "Engine
execution exited with unexpected exception" with its traceback. The state and its
message already say everything, so drop that record, and only that one: a flow that
raises keeps its full traceback (its exception is re-raised as is, not FailedRun).
"""

import logging

from prefect.exceptions import FailedRun

ENGINE_EXIT = "Engine execution exited with unexpected exception"


class DropReturnedFailed(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        exc = record.exc_info[1] if record.exc_info else None
        return not (record.msg == ENGINE_EXIT and isinstance(exc, FailedRun))


def install() -> None:
    """On run_flow's error logger, the flow-run logger; safe to call more than once."""
    logger = logging.getLogger("prefect.flow_runs")
    if not any(isinstance(f, DropReturnedFailed) for f in logger.filters):
        logger.addFilter(DropReturnedFailed())
