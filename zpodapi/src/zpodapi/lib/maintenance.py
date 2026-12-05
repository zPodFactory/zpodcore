"""Endpoints in maintenance (status MAINTENANCE): no new operation may target them,
superadmins included. An admin working on an endpoint may not have told a
colleague, so the refusal says what is going on."""

from fastapi import HTTPException, status

from zpodcommon import models as M
from zpodcommon.enums import EndpointStatus


def refuse_if_maintenance(endpoint: M.Endpoint, what: str) -> None:
    """503 when `endpoint` is in maintenance. `what` names the refused operation for
    the log only: the message stays short."""
    if endpoint.status == EndpointStatus.MAINTENANCE:
        print(f"Endpoint {endpoint.name} in maintenance: refused {what}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                f"Endpoint {endpoint.name} is in maintenance, please contact an "
                "administrator."
            ),
        )
