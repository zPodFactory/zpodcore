"""observability, activity log, sizing, user quotas: the whole release in one step

Revision ID: 5b7e3c9a1d24
Revises: 7c3f9a2e5b1d
Create Date: 2026-11-29 10:00:00.000000

Replaces the 17 revisions of the development branch (5e8b2d7a1c4f … 5b7e3c9a1d24),
with their final state; the revision id is the branch's last, so a database already
there needs nothing.

- zpods.deletion_date: when a destroy finished (set by set_zpod_status). Backfill:
  a DELETED zPod's last write was the destroy finalizing it.
- zpod_events: the activity log of a zPod (user actions, operations, engine steps).
- zpod_components records the sizing its VM got; components its default sizing,
  its library directory's size and a download in flight.
- users.max_zpods: a user's own zPod quota, moved from the ff_max_zpods_<username>
  settings (an invalid value reads as 0, no limit, as before).
- ff_endpoint_ova_staging is now on by default: an install from main seeded it
  "false", so "false" becomes "true" (set it back to opt out). The downgrade leaves
  it as is: a deliberate "true" can't be told from this one.
- The metrics schema (written only by zpodengine, read only by zpodapi, no foreign
  key into public): engine_daily, endpoint/zpod/host/library usage, current VMs and
  hosts, endpoint health. A figure a vCenter read could not get is NULL.
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "5b7e3c9a1d24"
down_revision = "7c3f9a2e5b1d"
branch_labels = None
depends_on = None

INT, FLT, STR = sa.Integer, sa.Float, sa.String

ZPOD_COMPONENT_SIZING = [
    ("vcpu", sa.Integer()),
    ("vmem", sa.Integer()),
    ("vnics", sa.Integer()),
    ("vdisks", sa.JSON()),
    ("vm_moref", sa.String()),
]
COMPONENT_COLUMNS = [
    ("default_sizing", sa.JSON()),
    ("file_size_bytes", sa.BigInteger()),
    ("download_bytes", sa.BigInteger()),
    ("download_expected_bytes", sa.BigInteger()),
    ("download_started_at", sa.DateTime()),
    ("download_updated_at", sa.DateTime()),
]
QUOTA_PREFIX = "ff_max_zpods_"
QUOTA_GLOBAL = "ff_max_zpods_per_user"
RECLAIM = ("mem_balloon_mb", "mem_swapped_mb", "mem_compressed_mb")
METRICS_TABLES = (
    "endpoint_health",
    "endpoint_host_usage",
    "endpoint_host_current",
    "host_usage",
    "library_storage",
    "zpod_vm_current",
    "zpod_usage",
    "endpoint_usage",
    "engine_daily",
)


def cols(spec, nullable):
    return [sa.Column(name, kind(), nullable=nullable) for name, kind in spec]


def reclaim():
    return [
        sa.Column(c, sa.Integer(), nullable=False, server_default="0") for c in RECLAIM
    ]


def host_columns():
    """endpoint_host_current's and endpoint_host_usage's figures, in table order
    up to updated_at / the end (cpu_demand_mhz comes last, see the callers)."""
    return [
        sa.Column("name", STR(), nullable=False),
        sa.Column("connection", STR(), nullable=False),
        sa.Column("maintenance", sa.Boolean(), nullable=False),
        *cols(
            [
                ("cpu_capacity_mhz", INT),
                ("cpu_used_mhz", INT),
                ("mem_capacity_mb", INT),
                ("mem_consumed_mb", INT),
            ],
            False,
        ),
        *cols([("vms_on", INT), ("vcpu_alloc", INT), ("vram_alloc_mb", INT)], True),
        *cols([(c, INT) for c in ("mem_tps_saved_mb", *RECLAIM)], True),
        *cols(
            [
                (c, FLT)
                for c in (
                    "cpu_ready_pct",
                    "cpu_latency_pct",
                    "mem_latency_pct",
                    "disk_latency_max_ms",
                )
            ],
            True,
        ),
    ]


def host_cpu_demand():
    return sa.Column("cpu_demand_mhz", sa.Integer(), nullable=True, server_default="0")


# ── steps, in the order the branch's revisions ran ──


def _zpods_deletion_date():
    op.add_column("zpods", sa.Column("deletion_date", sa.DateTime(), nullable=True))
    op.execute(
        "UPDATE zpods SET deletion_date = last_modified_date WHERE status = 'DELETED'"
    )


def _zpods_deletion_date_down():
    op.drop_column("zpods", "deletion_date")


def _zpod_events():
    op.create_table(
        "zpod_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("zpod_id", sa.Integer(), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("severity", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("actor_name", sa.String(), nullable=True),
        sa.Column("target_kind", sa.String(), nullable=True),
        sa.Column("target_name", sa.String(), nullable=True),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("flow_run_id", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(["zpod_id"], ["zpods.id"]),
        sa.ForeignKeyConstraint(["parent_id"], ["zpod_events.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("zpod_events_zpod_id_id_idx", "zpod_events", ["zpod_id", "id"])
    op.create_index("zpod_events_flow_run_id_idx", "zpod_events", ["flow_run_id"])
    op.create_index(
        "zpod_events_duration_idx",
        "zpod_events",
        ["action", "started_at"],
        postgresql_where=sa.text("kind <> 'action'"),
        sqlite_where=sa.text("kind <> 'action'"),
    )
    op.create_index(
        "zpod_events_running_idx",
        "zpod_events",
        ["started_at"],
        postgresql_where=sa.text("ended_at IS NULL"),
        sqlite_where=sa.text("ended_at IS NULL"),
    )


def _zpod_events_down():
    op.drop_table("zpod_events")


def _component_sizing():
    for name, kind in ZPOD_COMPONENT_SIZING:
        op.add_column("zpod_components", sa.Column(name, kind, nullable=True))
    for name, kind in COMPONENT_COLUMNS:
        op.add_column("components", sa.Column(name, kind, nullable=True))


def _component_sizing_down():
    for name, _ in reversed(COMPONENT_COLUMNS):
        op.drop_column("components", name)
    for name, _ in reversed(ZPOD_COMPONENT_SIZING):
        op.drop_column("zpod_components", name)


def _metrics():
    op.execute("CREATE SCHEMA IF NOT EXISTS metrics")
    op.create_table(
        "engine_daily",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("flow", sa.String(), nullable=False),
        sa.Column("completed", sa.Integer(), nullable=False),
        sa.Column("failed", sa.Integer(), nullable=False),
        sa.Column("crashed", sa.Integer(), nullable=False),
        sa.Column("cancelled", sa.Integer(), nullable=False),
        sa.Column("p50_seconds", sa.Float(), nullable=True),
        sa.Column("p90_seconds", sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint("day", "flow"),
        schema="metrics",
    )
    op.create_table(
        "endpoint_usage",
        sa.Column("endpoint_id", sa.Integer(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=False),
        sa.Column("ts", sa.DateTime(), nullable=False),
        *cols(
            [
                ("hosts", INT),
                ("cores", INT),
                ("threads", INT),
                ("cpu_capacity_mhz", INT),
            ],
            False,
        ),
        *cols([("cpu_used_mhz", INT)], True),
        *cols(
            [
                ("cpu_demand_mhz", INT),
                ("cpu_demand_max_mhz", INT),
                ("mem_capacity_mb", INT),
            ],
            False,
        ),
        *cols([("mem_consumed_mb", INT), ("mem_consumed_max_mb", INT)], True),
        *cols([("mem_demand_mb", INT)], False),
        *cols(
            [
                ("vcpu_alloc", INT),
                ("vram_alloc_mb", INT),
                ("vcpu_alloc_zpods", INT),
                ("vram_alloc_zpods_mb", INT),
                ("ds_capacity_gb", FLT),
                ("ds_used_gb", FLT),
                ("ds_provisioned_gb", FLT),
                ("vms", INT),
                ("zpod_vms", INT),
                ("zpods", INT),
                ("mem_tps_saved_mb", INT),
                *[(c, INT) for c in RECLAIM],
                ("cpu_ready_pct", FLT),
                ("cpu_ready_max_pct", FLT),
                ("cpu_latency_pct", FLT),
                ("mem_latency_pct", FLT),
                ("disk_latency_max_ms", FLT),
                ("drs_enabled", sa.Boolean),
                ("drs_behavior", STR),
            ],
            True,
        ),
        sa.PrimaryKeyConstraint("endpoint_id", "resolution", "ts"),
        schema="metrics",
    )
    op.create_table(
        "zpod_usage",
        sa.Column("zpod_id", sa.Integer(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=False),
        sa.Column("ts", sa.DateTime(), nullable=False),
        sa.Column("endpoint_id", sa.Integer(), nullable=True),
        sa.Column("zpod_name", sa.String(), nullable=True),
        sa.Column("profile", sa.String(), nullable=True),
        *cols(
            [
                ("vms_on", INT),
                ("vcpu", INT),
                ("vmem_mb", INT),
                ("vnics", INT),
                ("disk_provisioned_gb", FLT),
                ("disk_committed_gb", FLT),
                ("cpu_used_mhz", INT),
                ("cpu_demand_mhz", INT),
                ("cpu_demand_max_mhz", INT),
                ("mem_host_mb", INT),
                ("mem_guest_mb", INT),
            ],
            False,
        ),
        *reclaim(),
        sa.PrimaryKeyConstraint("zpod_id", "resolution", "ts"),
        schema="metrics",
    )
    op.create_index(
        "zpod_usage_endpoint_idx",
        "zpod_usage",
        ["endpoint_id", "resolution", "ts"],
        schema="metrics",
    )
    op.create_table(
        "zpod_vm_current",
        sa.Column("zpod_id", sa.Integer(), nullable=False),
        sa.Column("vm_moref", sa.String(), nullable=False),
        *cols(
            [
                ("name", STR),
                ("power_state", STR),
                ("vcpu", INT),
                ("vmem_mb", INT),
                ("vnics", INT),
                ("vdisks", INT),
                ("provisioned_gb", FLT),
                ("committed_gb", FLT),
                ("cpu_used_mhz", INT),
                ("mem_host_mb", INT),
                ("mem_guest_mb", INT),
            ],
            False,
        ),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        *reclaim(),
        *cols([("cpu_demand_mhz", INT), ("cpu_max_mhz", INT)], True),
        sa.PrimaryKeyConstraint("zpod_id", "vm_moref"),
        schema="metrics",
    )
    _zpod_vm_current_fillfactor()
    op.create_table(
        "library_storage",
        sa.Column("ts", sa.DateTime(), nullable=False),
        sa.Column("total_bytes", sa.BigInteger(), nullable=False),
        sa.Column("used_bytes", sa.BigInteger(), nullable=False),
        sa.Column("free_bytes", sa.BigInteger(), nullable=False),
        sa.Column("components_bytes", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("ts"),
        schema="metrics",
    )
    floats = ["load1", "load5", "load15", "mem_total_gb", "mem_used_gb"]
    op.create_table(
        "host_usage",
        sa.Column("resolution", sa.String(), nullable=False),
        sa.Column("ts", sa.DateTime(), nullable=False),
        sa.Column("cpus", sa.Integer(), nullable=False),
        *[
            sa.Column(c, sa.Float(), nullable=False)
            for c in (*floats, "mem_used_max_gb")
        ],
        *[
            sa.Column(c, sa.Float(), nullable=True)
            for c in ("cpu_pct", "cpu_max_pct", "products_total_gb", "products_free_gb")
        ],
        *[
            sa.Column(c, sa.BigInteger(), nullable=False)
            for c in ("cpu_busy", "cpu_total")
        ],
        sa.PrimaryKeyConstraint("resolution", "ts"),
        schema="metrics",
    )
    op.create_table(
        "endpoint_host_current",
        sa.Column("endpoint_id", INT(), nullable=False),
        sa.Column("host_moref", STR(), nullable=False),
        *host_columns(),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        host_cpu_demand(),
        sa.PrimaryKeyConstraint("endpoint_id", "host_moref"),
        schema="metrics",
    )
    op.create_table(
        "endpoint_host_usage",
        sa.Column("endpoint_id", INT(), nullable=False),
        sa.Column("host_moref", STR(), nullable=False),
        sa.Column("resolution", STR(), nullable=False),
        sa.Column("ts", sa.DateTime(), nullable=False),
        *host_columns(),
        host_cpu_demand(),
        sa.PrimaryKeyConstraint("endpoint_id", "host_moref", "resolution", "ts"),
        schema="metrics",
    )
    op.create_index(
        "endpoint_host_usage_series_idx",
        "endpoint_host_usage",
        ["endpoint_id", "resolution", "ts"],
        schema="metrics",
    )
    op.create_table(
        "endpoint_health",
        sa.Column("endpoint_id", sa.Integer(), nullable=False),
        *[
            c
            for side in ("vcenter", "nsx")
            for c in (
                sa.Column(f"{side}_ok", sa.Boolean(), nullable=True),
                sa.Column(f"{side}_version", sa.String(), nullable=True),
                sa.Column(f"{side}_error", sa.String(), nullable=True),
                sa.Column(f"{side}_checked_at", sa.DateTime(), nullable=True),
            )
        ],
        sa.Column("vcenter_partial", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("endpoint_id"),
        schema="metrics",
    )


def _zpod_vm_current_fillfactor():
    if op.get_bind().dialect.name == "postgresql":
        # replaced every 5 minutes: room on each page for in-place (HOT) updates
        op.execute("ALTER TABLE metrics.zpod_vm_current SET (fillfactor = 80)")


def _metrics_down():
    for t in METRICS_TABLES:
        op.drop_table(t, schema="metrics")
    op.execute("DROP SCHEMA IF EXISTS metrics")


def _int(value):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return 0
    return n if n > 0 else 0


def _users_max_zpods():
    op.add_column("users", sa.Column("max_zpods", sa.Integer(), nullable=True))
    conn = op.get_bind()
    users = dict(conn.execute(sa.text("select username, id from users")).all())
    rows = conn.execute(
        sa.text(
            "select id, name, value from settings where name like :p and name != :g"
        ),
        {"p": QUOTA_PREFIX + "%", "g": QUOTA_GLOBAL},
    ).all()
    for sid, name, value in rows:
        uid = users.get(name[len(QUOTA_PREFIX) :])
        if uid is None:
            continue
        conn.execute(
            sa.text("update users set max_zpods = :n where id = :id"),
            {"n": _int(value), "id": uid},
        )
        conn.execute(sa.text("delete from settings where id = :id"), {"id": sid})


def _users_max_zpods_down():
    conn = op.get_bind()
    for username, n in conn.execute(
        sa.text("select username, max_zpods from users where max_zpods is not null")
    ).all():
        conn.execute(
            sa.text(
                "insert into settings (name, description, value) values (:name, :d, :v)"
            ),
            {
                "name": QUOTA_PREFIX + username,
                "d": f"max zpods for {username}",
                "v": str(n),
            },
        )
    op.drop_column("users", "max_zpods")


def _ova_staging_default():
    op.execute(
        "UPDATE settings SET value = 'true' "
        "WHERE name = 'ff_endpoint_ova_staging' AND value = 'false'"
    )


def upgrade():
    _zpods_deletion_date()
    _zpod_events()
    _metrics()
    _component_sizing()
    _users_max_zpods()
    _ova_staging_default()


def downgrade():
    # _ova_staging_default is not undone (see the docstring)
    _users_max_zpods_down()
    _component_sizing_down()
    _metrics_down()
    _zpod_events_down()
    _zpods_deletion_date_down()
