"""Continuous loop with a single-instance lock, stop file and crash recovery (Windows and POSIX)."""
from __future__ import annotations

import os
import signal
import sys
import time
from pathlib import Path
from typing import IO

from .. import __version__
from .engine import Engine


class Lock:
    """OS file lock: released automatically if the process dies, so no stale locks."""

    def __init__(self, path: Path):
        self.path, self.fh = path, None  # type: Path, IO | None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+")
        try:
            if sys.platform == "win32":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self.fh = fh
        return True

    def release(self) -> None:
        if self.fh:
            self.fh.close()
            self.fh = None


def is_running(home: Path) -> bool:
    lock = Lock(home / "data" / "engine.lock")
    free = lock.acquire()
    lock.release()
    return not free


THEORY_PLAN = (("schwarzschild", [0.0]), ("reissner-nordstrom", [0.2, 0.5, 0.8]), ("bardeen", [0.2, 0.4, 0.7]))


def run(engine: Engine, once: bool = False) -> int:
    """Process tasks until stopped. With once=True, exit when nothing is ready."""
    cfg, db = engine.cfg, engine.db
    lock, stop = Lock(cfg.home / "data" / "engine.lock"), cfg.home / "data" / "stop"
    for _ in range(20):  # a status probe may hold the lock for an instant
        if lock.acquire():
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("the research engine is already running")
    stopping = []
    old = {s: signal.signal(s, lambda *_: stopping.append(True)) for s in (signal.SIGINT, signal.SIGTERM)}
    done = 0
    try:
        stop.unlink(missing_ok=True)
        pause = cfg.home / "data" / "pause"
        pause.unlink(missing_ok=True)
        db.log("INFO", "engine started")
        if n := db.recover():
            db.log("WARNING", f"recovered {n} interrupted task(s)")
        for model, values in THEORY_PLAN:
            db.enqueue("theory", {"model": model, "values": values, "software": __version__}, 40)
        db.run("INSERT OR REPLACE INTO meta VALUES('pid',?)", str(os.getpid()))
        while not stopping and not stop.exists():
            if pause.exists():  # takes effect between tasks
                time.sleep(0.3)
                continue
            slot = int(time.time() // (cfg.archive_check_hours * 3600))
            db.enqueue("scan", {"slot": slot}, 100)
            task = db.claim()
            if task:
                print(f"running {task['kind']} {task['payload']}", flush=True)
                db.log("INFO", f"task started: {task['kind']} {task['payload']}")
                engine.run_task(task)
                state = db.one("SELECT state FROM tasks WHERE id=?", task["id"])["state"]
                word = "will be retried" if state == "QUEUED" else state.lower()
                db.log("INFO", f"task {word}: {task['kind']} {task['payload']}")
                done += 1
            elif once:
                break
            wait = cfg.pause_seconds if task else cfg.idle_seconds
            end = time.monotonic() + wait
            while time.monotonic() < end and not stopping and not stop.exists() and not pause.exists():
                time.sleep(min(0.5, wait))
    finally:
        stop.unlink(missing_ok=True)
        db.log("INFO", "engine stopped")
        for s, h in old.items():
            signal.signal(s, h)
        lock.release()
    return done
