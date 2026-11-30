import time
from typing import Annotated

import typer
from rich.console import Console
from rich.text import Text

from zpodcli.lib.global_flags import GLOBAL_FLAGS
from zpodcli.lib.utils import JsonOption, NoColorOption, json_print
from zpodcli.lib.zpod_client import ZpodClient, unexpected_status_handler

POLL_SECONDS = 5
SEVERITY_STYLE = {"err": "red", "warning": "yellow", "notice": "cyan", "info": ""}


def styled(line: str) -> Text:
    """Color a log line by its severity, the second field."""
    parts = line.split(maxsplit=3)
    style = SEVERITY_STYLE.get(parts[2] if len(parts) > 2 else "", "")
    return Text(line, style=style)


@unexpected_status_handler
def zpod_events(
    zpod_name: Annotated[str, typer.Argument(help="zPod Name", show_default=False)],
    kind: Annotated[
        str | None,
        typer.Option(
            "--kind", "-k", help="action, operation or step", show_default=False
        ),
    ] = None,
    action: Annotated[
        str | None,
        typer.Option(
            "--action",
            "-a",
            help="Action prefix, e.g. network or disk.add",
            show_default=False,
        ),
    ] = None,
    limit: Annotated[
        int, typer.Option("--limit", "-n", help="Latest events to show")
    ] = 50,
    follow: Annotated[
        bool, typer.Option("--follow", "-f", help="Keep printing new events")
    ] = False,
    json_: JsonOption = False,
    no_color: NoColorOption = False,
):
    """
    Show a zPod's activity log
    """
    z: ZpodClient = ZpodClient()
    zid = f"name={zpod_name}"
    filters = {"kind": kind, "action": action}
    rows = z.zpods_events_get_all.sync(id=zid, limit=limit, **filters)
    if json_:
        json_print([r.to_dict() for r in rows])
        return
    console = Console(no_color=GLOBAL_FLAGS["no_color"], highlight=False)
    for line in z.zpods_events_log.sync(id=zid, limit=limit, **filters).splitlines():
        console.print(styled(line))
    last = rows[-1].id if rows else 0
    while follow:
        time.sleep(POLL_SECONDS)
        new = z.zpods_events_get_all.sync(id=zid, after_id=last, **filters)
        if new:
            for line in z.zpods_events_log.sync(
                id=zid, after_id=last, **filters
            ).splitlines():
                console.print(styled(line))
            last = new[-1].id
