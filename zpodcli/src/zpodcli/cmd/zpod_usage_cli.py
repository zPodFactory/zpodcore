from typing import Annotated

import typer

from zpodcli.lib.utils import JsonOption, NoColorOption, console_print, json_print
from zpodcli.lib.utils import ZcliTable as Table
from zpodcli.lib.zpod_client import ZpodClient, unexpected_status_handler


@unexpected_status_handler
def zpod_usage(
    zpod_name: Annotated[str, typer.Argument(help="zPod Name", show_default=False)],
    refresh: Annotated[
        bool,
        typer.Option("--refresh", "-r", help="Read the zPod's VMs from vCenter now"),
    ] = False,
    json_: JsonOption = False,
    no_color: NoColorOption = False,
):
    """
    Show the vSphere usage of a zPod's VMs
    """
    z: ZpodClient = ZpodClient()
    u = z.zpods_usage_get.sync(id=f"name={zpod_name}", refresh=refresh)
    if json_:
        json_print(u.to_dict())
        return
    when = u.updated_at.strftime("%Y-%m-%d %H:%M UTC") if u.updated_at else "never"
    title = f"zPod {zpod_name} usage"
    table = Table(
        title=title,
        title_style="bold",
        caption=f"collected {when}",
        show_header=True,
        header_style="bold cyan",
    )
    for col, just in [
        ("VM", "left"),
        ("Power", "left"),
        ("vCPU", "right"),
        ("vMEM GB", "right"),
        ("NICs", "right"),
        ("Disks", "right"),
        ("Prov. GB", "right"),
        ("Used GB", "right"),
        ("CPU MHz", "right"),
        ("Mem GB", "right"),
    ]:
        table.add_column(col, justify=just)
    for vm in u.vms:
        on = vm.power_state == "on"
        table.add_row(
            f"[tan]{vm.name}[/tan]",
            "[green]on[/green]" if on else "[grey63]off[/grey63]",
            str(vm.vcpu),
            f"{vm.vmem_mb / 1024:g}",
            str(vm.vnics),
            str(vm.vdisks),
            f"{vm.provisioned_gb:g}",
            f"{vm.committed_gb:g}",
            str(vm.cpu_used_mhz),
            f"{vm.mem_host_mb / 1024:.1f}",
        )
    table.add_row(
        "[bold]total (powered on)[/bold]",
        "",
        f"[bold]{u.vcpu}[/bold]",
        f"[bold]{u.vmem_mb / 1024:g}[/bold]",
        "",
        "",
        f"{u.provisioned_gb:g}",
        f"{u.committed_gb:g}",
        str(u.cpu_used_mhz),
        f"{u.mem_host_mb / 1024:.1f}",
    )
    console_print(title, table)
