"""usage_collect's 5-minute sample of the server running the stack."""

import os
import shutil
from datetime import datetime, timedelta

from sqlmodel import select

from zpodcommon import models as M
from zpodcommon.lib import host as H

PRODUCTS = "/products"
MAX_GAP = timedelta(minutes=15)  # older than that, no CPU %: a gap, not an average
GB = 2**30


def record_host_sample(
    session, ts: datetime, proc: str = H.PROC, products: str = PRODUCTS
) -> M.HostUsageSample:
    busy, total = H.cpu(proc)
    load = H.load(proc)
    mem = H.memory(proc)
    row = M.HostUsageSample(
        resolution="5m",
        ts=ts,
        cpus=os.cpu_count() or 0,
        load1=load[0],
        load5=load[1],
        load15=load[2],
        mem_total_gb=mem["total_gb"],
        mem_used_gb=mem["used_gb"],
        mem_used_max_gb=mem["used_gb"],
        cpu_busy=busy,
        cpu_total=total,
    )
    try:
        u = shutil.disk_usage(products)
        row.products_total_gb, row.products_free_gb = (
            round(u.total / GB, 1),
            round(u.free / GB, 1),
        )
    except OSError:
        pass
    prev = session.exec(
        select(M.HostUsageSample)
        .where(
            M.HostUsageSample.resolution == "5m",
            M.HostUsageSample.ts < ts,
            M.HostUsageSample.ts >= ts - MAX_GAP,
        )
        .order_by(M.HostUsageSample.ts.desc())
    ).first()
    # a counter going back means the server restarted: no CPU % rather than a wrong one
    if prev is not None and total > prev.cpu_total and busy >= prev.cpu_busy:
        row.cpu_pct = row.cpu_max_pct = round(
            100 * (busy - prev.cpu_busy) / (total - prev.cpu_total), 1
        )
    return session.merge(row)
