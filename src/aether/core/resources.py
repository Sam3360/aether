"""Resource checks made before starting an experiment."""
from __future__ import annotations

import os
import shutil

from .config import Config


def snapshot(cfg: Config) -> dict:
    disk = shutil.disk_usage(cfg.data)
    used = sum(p.stat().st_size for p in cfg.data.rglob("*") if p.is_file())
    load = os.getloadavg()[0] / (os.cpu_count() or 1) if hasattr(os, "getloadavg") else None
    return {"free_disk_mb": disk.free // 2**20, "data_mb": round(used / 2**20, 1), "max_data_mb": cfg.max_disk_mb,
            "load_per_cpu": None if load is None else round(load, 2)}


def blocked(cfg: Config) -> str | None:
    """Reason not to start work now, or None."""
    if shutil.disk_usage(cfg.data).free // 2**20 < cfg.min_free_disk_mb:
        return f"free disk below {cfg.min_free_disk_mb} MB"
    if hasattr(os, "getloadavg") and os.getloadavg()[0] / (os.cpu_count() or 1) > cfg.max_load_per_cpu:
        return "system load is above the configured limit"
    return None
