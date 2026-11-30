from typing import Annotated

import typer

from zpodcli.lib.utils import JsonOption, NoColorOption, console_print, json_print
from zpodcli.lib.utils import ZcliTable as Table
from zpodcli.lib.zpod_client import ZpodClient, unexpected_status_handler
from zpodsdk.models.stats_range import StatsRange

SPARK = "▁▂▃▄▅▆▇█"


def sparkline(values: list[int]) -> str:
    top = max(values, default=0)
    if not top:
        return SPARK[0] * len(values)
    return "".join(SPARK[round(v / top * (len(SPARK) - 1))] for v in values)


def duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    if seconds < 3600:
        return f"{seconds / 60:.0f} min"
    if seconds < 86400 * 2:
        return f"{seconds / 3600:.1f} h"
    return f"{seconds / 86400:.1f} d"


def generate_table(o, library=None) -> None:
    title = f"Instance Statistics ({o.range_.value})"
    table = Table(title=title, title_style="bold", show_header=False)
    table.add_column("Metric", style="bold")
    table.add_column("Value")
    table.add_column("Detail", style="grey63", overflow="fold")
    table.add_row(
        "Active zPods", f"[tan]{o.active_now}[/tan]", f"peak {o.active_peak} in range"
    )
    table.add_row(
        "Created / deleted",
        f"[tan]{o.created}[/tan] / {o.deleted}",
        f"{sparkline([b.created for b in o.buckets])}  per {o.bucket.value}",
    )
    if o.deploy_runs is None:
        table.add_row("Deploy failures", "—", "Prefect unreachable")
    else:
        rate = o.deploy_failed / o.deploy_runs * 100 if o.deploy_runs else 0.0
        color = "red" if o.deploy_failed else "green"
        table.add_row(
            "Deploy failures",
            f"[{color}]{o.deploy_failed}[/{color}]",
            f"{rate:.1f}% of {o.deploy_runs} deploys",
        )
    table.add_row(
        "Top profiles",
        "\n".join(f"{p.profile} [grey63]{p.created}[/grey63]" for p in o.top_profiles)
        or "—",
        "created in range",
    )
    storage = getattr(library, "storage", None) if library else None
    if storage:
        color = (
            "red"
            if storage.free_pct < 10
            else "yellow"
            if storage.free_pct < 20
            else "green"
        )
        types = " · ".join(
            f"{t.component_name} {t.size_gb:g}" for t in library.by_type[:3]
        )
        table.add_row(
            "Library storage",
            f"[{color}]{storage.free_gb:g} GB free[/{color}] of {storage.total_gb:g}",
            f"components {storage.components_gb:g} GB ({types})",
        )
    table.add_row(
        "Median lifetime",
        duration(o.lifetime_median_seconds),
        f"p90 {duration(o.lifetime_p90_seconds)} · zPods deleted in range",
    )
    console_print(title, table)


@unexpected_status_handler
def stats(
    range_: Annotated[
        StatsRange,
        typer.Option("--range", "-r", help="Time range"),
    ] = StatsRange("30d"),
    tz: Annotated[
        str,
        typer.Option("--tz", help="IANA timezone for day and month edges"),
    ] = "UTC",
    json_: JsonOption = False,
    no_color: NoColorOption = False,
):
    """
    Show instance statistics
    """
    z: ZpodClient = ZpodClient()
    overview = z.stats_overview.sync(range_=range_, tz=tz)
    library = z.stats_library.sync(range_=range_, tz=tz)
    if json_:
        json_print(
            {**overview.to_dict(), "library_storage": library.to_dict().get("storage")}
        )
    else:
        generate_table(overview, library)
