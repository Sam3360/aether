"""Explains the queue: what is waiting, why, and what can be done about it."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone

from ..storage.db import Database, now


def describe(db: Database, engine_running: bool, paused: bool = False, blocked: str | None = None) -> list[dict]:
    rows = db.all("SELECT * FROM tasks ORDER BY CASE state WHEN 'RUNNING' THEN 0 WHEN 'QUEUED' THEN 1 "
                  "WHEN 'FAILED' THEN 2 ELSE 3 END, priority DESC, id")
    for t in rows:
        t["payload"] = json.loads(t["payload"])
        if t["state"] == "RUNNING":
            why = "running" if engine_running else "left over from an interrupted run; requeued at next start"
        elif t["state"] == "DONE":
            why = "completed"
        elif t["state"] == "FAILED":
            why = f"failed: {t['error']} (use: aether retry {t['id']})"
        elif t["not_before"] > time.time():
            at = datetime.fromtimestamp(t["not_before"], timezone.utc).strftime("%H:%M:%S")
            why = f"waiting to retry at {at} UTC after: {t['error']}"
        elif not engine_running:
            why = "ready, but the engine is not running"
        elif paused:
            why = "ready, but the engine is paused"
        elif blocked and t["kind"] not in ("scan", "download", "literature"):
            why = f"held back: {blocked}"
        else:
            why = "ready"
        t["why"] = why
    return rows


def retry(db: Database, task_id: int | None = None) -> int:
    """Requeue failed work (one task, or all). Earlier failed experiments stay on record."""
    sql = "UPDATE tasks SET state='QUEUED',attempts=0,not_before=0,error=NULL,updated_at=? WHERE state='FAILED'"
    cur = db.run(sql + (" AND id=?" if task_id is not None else ""), now(), *([task_id] if task_id is not None else []))
    return cur.rowcount
