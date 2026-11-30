"""Write a zPod action to its activity log from a route.

Called before the service makes the change: the event joins the request's
session, so it commits with a database change, and is dropped with it when the
service raises. A change made on zcore (zboxapi) commits the event once the call
returned.
"""

from zpodcommon import models as M
from zpodcommon.lib import events


def action(
    service, zpod: M.Zpod, name: str, message: str, *, target=None, details=None
) -> None:
    if hasattr(details, "model_dump"):
        details = details.model_dump(exclude_none=True)
    events.record(
        service.session,
        zpod.id,
        action=name,
        message=message,
        actor=service.current_user,
        target=target,
        details=details,
    )
