"""The settings zPodFactory knows: type, default and what reads them. Anything else
in the settings table is custom (a license, a test flag)."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Known:
    name: str
    type: str  # bool | days | int | percent | text | ssh_key | cidr | csv | level | secret
    default: str | None  # None: no default, set at install
    used_by: str


KNOWN = {
    k.name: k
    for k in (
        Known(
            "zpodfactory_host", "text", None, "zpod deploy (NTP, ISO datastore, DNS)"
        ),
        Known("zpodfactory_default_domain", "text", None, "zpod create (domain)"),
        Known(
            "zpodfactory_ssh_key", "ssh_key", None, "component deploy (authorized keys)"
        ),
        Known("zpodfactory_debug_level", "level", "INFO", "zpodengine logs"),
        Known(
            "zpodfactory_fqdn_reserved_chars",
            "int",
            "8",
            "zpod create (hostname length)",
        ),
        Known("zpodfactory_zpod_disk_max_gb", "int", "2048", "zcore disk add / grow"),
        Known(
            "zpodfactory_datastore_min_free_pct",
            "percent",
            "15",
            "zpod deploy, component add, disk add",
        ),
        Known(
            "zpodfactory_stats_exclude_prefixes",
            "csv",
            "e2e-",
            "Metrics (zPods and users left out)",
        ),
        Known(
            "zpodfactory_broadcom_download_token",
            "secret",
            "",
            "component download (Broadcom portal)",
        ),
        Known(
            "zpodfactory_zpod_old_days",
            "days",
            "0",
            "dashboard (attention: Old zPod)",
        ),
        Known(
            "zpodfactory_events_keep_days",
            "days",
            "0",
            "metrics_rollup (activity log retention)",
        ),
        Known(
            "zpodfactory_events_keep_step_days",
            "days",
            "180",
            "metrics_rollup (activity log steps)",
        ),
        Known(
            "zpodfactory_metrics_keep_5m_days",
            "days",
            "14",
            "metrics_rollup (5-minute samples)",
        ),
        Known(
            "zpodfactory_metrics_keep_1h_days",
            "days",
            "180",
            "metrics_rollup (hourly rollups)",
        ),
        Known(
            "zpodfactory_metrics_keep_1d_days",
            "days",
            "1825",
            "metrics_rollup (daily rollups)",
        ),
        Known(
            "ff_usage_collect",
            "bool",
            "true",
            "usage_collect (vCenter reads every 5 min)",
        ),
        Known(
            "ff_esxi_hostname_is_fqdn",
            "bool",
            "true",
            "esxi deploy (William Lam templates)",
        ),
        Known(
            "ff_component_wait_for_status",
            "bool",
            "false",
            "component deploy (wait for status)",
        ),
        Known(
            "ff_reuse_zpod_password",
            "bool",
            "false",
            "zpod create (same name, same password)",
        ),
        Known(
            "ff_unique_zpod_password",
            "secret",
            None,
            "zpod create (one password for every new zPod; unset: a random one each)",
        ),
        Known(
            "ff_endpoint_ova_staging",
            "bool",
            "true",
            "component deploy (OVA templates)",
        ),
        Known("ff_nsx_clean_orphan_ports", "bool", "false", "zpod destroy (NSX ports)"),
        Known(
            "ff_restrict_zpod_with_username_prefix",
            "bool",
            "false",
            "zpod create (names)",
        ),
        Known("ff_max_zpods_per_user", "int", None, "zpod create (quota)"),
        Known("ff_zpod_default_profile", "text", None, "zpod create (profile)"),
        Known("ff_default_config_scripts", "csv", "", "zpod deploy (config scripts)"),
    )
}


def registry() -> list[dict]:
    return [asdict(k) for k in KNOWN.values()]


def mask_license(value: str) -> str:
    """AAAAA-…-DDDDD: the first and last group of a key, enough to tell keys apart."""
    if not value:
        return value
    parts = value.split("-")
    if len(parts) >= 3:
        return f"{parts[0]}-…-{parts[-1]}"
    return value[:4] + "…" if len(value) > 6 else "…"
