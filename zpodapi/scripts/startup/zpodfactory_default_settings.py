"""Single source of truth for zpodfactory's default Settings rows.

Both `zpodfactory_load_initial_data.py` (fresh install: creates the initial
superuser and seeds every default setting) and
`zpodfactory_load_default_settings.py` (every startup: backfills any setting
a newer code version introduced) read from this list. Neither script ever
overwrites a setting that already exists, so an admin's customized value is
never touched -- this list only describes what SHOULD exist, not what the
value must be going forward.

`value` may be a plain string or a zero-arg callable, evaluated at the point
of creation (not at import time) for values that depend on runtime config.
"""

from zpodapi import settings


def _default_host() -> str:
    # TODO: We are in a docker container here, this will not work.
    return settings.HOST


DEFAULT_SETTINGS = [
    {
        "name": "zpodfactory_host",
        "description": "zpodfactory host address (NTP, ISO Datastore, etc)",
        "value": _default_host,
    },
    {
        "name": "zpodfactory_debug_level",
        "description": "Set debug verbosity level on zPodfactory",
        "value": "INFO",
    },
    {
        "name": "zpodfactory_default_domain",
        "description": "Default domain for all zPods",
        "value": "zpodfactory.io",
    },
    {
        "name": "zpodfactory_broadcom_download_token",
        "description": "Broadcom Support Portal Generated Download Token",
        "value": "",
    },
    {
        "name": "zpodfactory_ssh_key",
        "description": "Public SSH Key to be pushed on zPod components",
        "value": "",
    },
    {
        "name": "zpodfactory_fqdn_reserved_chars",
        "description": (
            "Characters reserved from the 64-char Linux kernel hostname "
            "limit when validating zPod component FQDN length at creation"
        ),
        "value": "8",
    },
    {
        "name": "ff_esxi_hostname_is_fqdn",
        "description": "William Lam VMware ESXi OVA Templates support",
        "value": "true",
    },
    {
        "name": "ff_endpoint_ova_staging",
        "description": (
            "Stage L1 OVAs as templates and clone per deployment - "
            "Faster & optimized flow when deploying many zPods"
        ),
        "value": "true",
    },
    {
        "name": "ff_reuse_zpod_password",
        "description": (
            "Preserve password on same-name zPod redeploy so browsers and "
            "password-managers entries don't need updating. Great for "
            "testing/QA/validations use cases"
        ),
        "value": "false",
    },
    {
        "name": "ff_nsx_clean_orphan_ports",
        "description": (
            "On zPod destroy, delete NSX segment ports whose VM no longer "
            "exists in vCenter when the segment fails to drain (stale NSX "
            "inventory, e.g. after a dead host). When false the orphan ports "
            "are only reported in the task log"
        ),
        "value": "false",
    },
    {
        "name": "zpodfactory_zpod_disk_max_gb",
        "description": (
            "Largest disk, in GiB, a zPod owner may add to zcore or grow a "
            "disk of zcore to (superadmin may exceed it)"
        ),
        "value": "2048",
    },
    {
        "name": "zpodfactory_datastore_min_free_pct",
        "description": (
            "Free space, in percent of the datastore, that a zcore disk add "
            "or grow must leave on the zcore VM's datastore; hard limit for "
            "everyone"
        ),
        "value": "15",
    },
    {
        "name": "zpodfactory_events_keep_days",
        "description": (
            "Days to keep a zPod's activity log actions and operations "
            "(0 keeps them forever)"
        ),
        "value": "0",
    },
    {
        "name": "zpodfactory_events_keep_step_days",
        "description": (
            "Days to keep the per-step rows of a zPod's activity log; "
            "duration statistics are rolled up first (0 keeps them forever)"
        ),
        "value": "180",
    },
    {
        "name": "zpodfactory_zpod_old_days",
        "description": (
            "Raise an 'Old zPod' notice on the dashboard for a zPod live longer "
            "than this many days (0: never)"
        ),
        "value": "0",
    },
    {
        "name": "zpodfactory_stats_exclude_prefixes",
        "description": (
            "Comma-separated zPod and user name prefixes left out of the "
            "instance statistics; e2e- (the default) leaves out the e2e "
            "suite's test zPods (empty: count all)"
        ),
        "value": "e2e-",
    },
    {
        "name": "ff_usage_collect",
        "description": (
            "Collect vSphere usage of every endpoint and zPod every 5 minutes "
            "(usage_collect flow); the usage views stay empty while false"
        ),
        "value": "true",
    },
    {
        "name": "zpodfactory_metrics_keep_5m_days",
        "description": "Days to keep the 5-minute usage samples (0 keeps them forever)",
        "value": "14",
    },
    {
        "name": "zpodfactory_metrics_keep_1h_days",
        "description": "Days to keep the hourly usage rollups (0 keeps them forever)",
        "value": "180",
    },
    {
        "name": "zpodfactory_metrics_keep_1d_days",
        "description": "Days to keep the daily usage rollups (0 keeps them forever)",
        "value": "1825",
    },
]
