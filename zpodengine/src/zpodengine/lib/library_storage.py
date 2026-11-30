"""The space the component library takes on the filesystem holding /products."""

import os
from pathlib import Path

from sqlmodel import select

from zpodcommon import models as M

PRODUCTS_PATH = Path("/products")


def dir_bytes(path: Path) -> int:
    """Bytes allocated by the files under ``path`` (a missing path is 0)."""
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                st = os.lstat(os.path.join(root, f))
            except OSError:
                continue
            total += st.st_blocks * 512 if hasattr(st, "st_blocks") else st.st_size
    return total


def record_library_storage(session, ts, products: Path = PRODUCTS_PATH) -> dict | None:
    """Measure each component's directory and the filesystem; write the sample.
    None when /products isn't there (the worker doesn't mount it)."""
    if not products.is_dir():
        return None
    st = os.statvfs(products)
    total, free = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
    components_bytes = 0
    for component in session.exec(select(M.Component)).all():
        path = products / component.component_name / component.component_version
        size = dir_bytes(path) if path.is_dir() else None
        if size == 0:
            size = None
        if size != component.file_size_bytes:
            component.file_size_bytes = size
            session.add(component)
        components_bytes += size or 0
    session.merge(
        M.LibraryStorageSample(
            ts=ts,
            total_bytes=total,
            used_bytes=total - free,
            free_bytes=free,
            components_bytes=components_bytes,
        )
    )
    return {
        "free_gb": round(free / 2**30),
        "components_gb": round(components_bytes / 2**30),
    }
