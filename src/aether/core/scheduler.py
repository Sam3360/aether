"""Continuous loop with a single-instance lock, stop file and crash recovery (Windows and POSIX)."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import IO

from .. import __version__
from ..integrations.console import show
from ..journal import writer as journal
from ..research import planner
from ..storage.db import Database, new_id, now
from . import queue, resources
from .config import Config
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
    lock = Lock(Config.load(home).data / "engine.lock")
    free = lock.acquire()
    lock.release()
    return not free


THEORY_PLAN = (("schwarzschild", [0.0]), ("reissner-nordstrom", [0.2, 0.5, 0.8]), ("bardeen", [0.2, 0.4, 0.7]))


def write_summaries(engine: Engine, day: date) -> None:
    db = engine.db
    plan = [p[3] for p in planner.proposals(db)[:5]]
    year, week, _ = day.isocalendar()
    journal.summary(db, "daily", day.isoformat(), plan)
    journal.summary(db, "weekly", f"{year}-W{week:02d}", plan)
    journal.registers(db, day.isoformat())
    journal.export(db, engine.cfg.journal_dir)


def daily_backup(engine: Engine) -> None:
    cfg = engine.cfg
    files = sorted(cfg.backup_dir.glob("aether-*.db"))
    if files and time.time() - files[-1].stat().st_mtime < cfg.backup_hours * 3600:
        return
    engine.db.backup(cfg.backup_dir / f"aether-{datetime.now(timezone.utc):%Y%m%dT%H%M%S}.db")
    for old in sorted(cfg.backup_dir.glob("aether-*.db"))[:-cfg.backup_keep]:
        old.unlink()


def execute(engine: Engine, task: dict, beat) -> None:
    """Run one task. Experiments go to a child process so a hang or crash cannot take the engine down."""
    cfg, db = engine.cfg, engine.db
    if not (cfg.isolate_tasks and task["kind"] in planner.EXPERIMENT_KINDS):
        engine.run_task(task)
        return
    started = now()
    # own group: Ctrl+C or a group-wide SIGTERM reaches the engine, which lets the experiment finish
    flags = {"creationflags": 0x00000200} if sys.platform == "win32" else {"start_new_session": True}
    child = subprocess.Popen([sys.executable, "-m", "aether.cli.main", "--home", str(cfg.home), "run-task",
                              str(task["id"])], stdin=subprocess.DEVNULL, **flags)
    deadline = time.monotonic() + cfg.max_task_seconds
    while child.poll() is None and time.monotonic() < deadline:
        beat()
        time.sleep(0.25)
    reason = None
    if child.poll() is None:
        child.kill()
        child.wait()
        reason = f"exceeded the {cfg.max_task_seconds} s execution limit"
    elif db.one("SELECT state FROM tasks WHERE id=?", task["id"])["state"] == "RUNNING":
        reason = f"experiment process exited with code {child.returncode}"
    if reason:
        orphans = db.all("SELECT id FROM experiments WHERE state='RUNNING' AND started_at>=?", started)
        for x in orphans:
            db.finish_experiment(x["id"], "FAILED", "Execution interrupted", None, reason)
            engine.record(x["id"])
        killed = child.returncode < 0 and "limit" not in reason  # interrupted from outside: worth retrying
        again = killed and task["attempts"] <= cfg.max_retries
        db.settle(task["id"], "QUEUED" if again else "FAILED", reason)
        db.log("ERROR", f"{task['kind']}: {reason}")


@dataclass
class RunReport:
    """What a scheduler run actually did. `str()` is what the CLI prints."""

    processed: int = 0
    succeeded: int = 0
    failed: int = 0
    retrying: int = 0
    notes: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        head = (f"processed {self.processed} task(s): {self.succeeded} succeeded, {self.failed} failed, "
                f"{self.retrying} waiting to retry")
        return "\n".join([head, *(f"  {n}" for n in self.notes)])


def leftovers(db: Database) -> list[str]:
    """Why work remains, or why there was none."""
    counts = {r["state"]: r["n"] for r in db.all("SELECT state,count(*) n FROM tasks GROUP BY state")}
    notes = [f"queue history: {counts.get('DONE', 0)} done, {counts.get('FAILED', 0)} failed, "
             f"{counts.get('QUEUED', 0)} queued"]
    for t in queue.describe(db, engine_running=True):
        if t["state"] == "QUEUED":
            notes.append(f"task {t['id']} {t['kind']}: {t['why']}")
        elif t["state"] == "FAILED":
            notes.append(f"task {t['id']} {t['kind']} {t['why']}")
    return notes[:12]


def holder(cfg: Config) -> str:
    try:
        info = json.loads((cfg.data / "engine.json").read_text(encoding="utf-8"))
        return f"PID {info['pid']}, started {info['started']}"
    except (OSError, ValueError, KeyError):
        return "details unavailable"


def run(engine: Engine, once: bool = False) -> RunReport:
    """Research loop: do queued work, else plan one step, else sleep. once=True exits instead of sleeping."""
    cfg, db = engine.cfg, engine.db
    lock, stop, pause = Lock(cfg.data / "engine.lock"), cfg.data / "stop", cfg.data / "pause"
    for _ in range(20):  # a status probe may hold the lock for an instant
        if lock.acquire():
            break
        time.sleep(0.1)
    else:
        raise RuntimeError(f"the research engine is already running for this home ({holder(cfg)}). It may have "
                           "been started from the dashboard. Use 'aether stop' to end it.")
    stopping: list[bool] = []
    old = {s: signal.signal(s, lambda *_: stopping.append(True)) for s in (signal.SIGINT, signal.SIGTERM)}
    colour, session, reason_blocked = cfg.neonprint, new_id("SES"), None
    report, idle_said = RunReport(), False
    last_beat, today = [0.0], datetime.now(timezone.utc).date()

    def beat() -> None:
        if time.monotonic() - last_beat[0] > 5:
            last_beat[0] = time.monotonic()
            db.run("UPDATE sessions SET heartbeat=? WHERE id=?", now(), session)

    try:
        stop.unlink(missing_ok=True)
        pause.unlink(missing_ok=True)
        db.run("UPDATE sessions SET ended_at=ifnull(heartbeat,started_at),end_reason='did not shut down cleanly' "
               "WHERE ended_at IS NULL")
        db.run("INSERT INTO sessions(id,started_at,version) VALUES(?,?,?)", session, now(), __version__)
        db.log("INFO", f"engine started (session {session})")
        if n := db.recover():
            db.log("WARNING", f"recovered {n} interrupted task(s)")
        for x in db.all("SELECT e.id FROM experiments e LEFT JOIN notes n ON n.kind='experiment' AND n.ref=e.id "
                        "WHERE n.id IS NULL AND e.finished_at IS NOT NULL"):
            engine.record(x["id"])  # interrupted or pre-journal experiments get their notebook
        for model, values in THEORY_PLAN:
            db.enqueue("theory", {"model": model, "values": values, "software": __version__}, 40)
        (cfg.data / "engine.json").write_text(json.dumps({"pid": os.getpid(), "started": now()}), encoding="utf-8")
        db.run("INSERT OR REPLACE INTO meta VALUES('pid',?)", str(os.getpid()))
        queued = db.one("SELECT count(*) n FROM tasks WHERE state='QUEUED'")["n"]
        show(f"engine started (session {session}); {queued} task(s) queued. Ctrl+C or 'aether stop' ends it.",
             "INFO", colour)
        while not stopping and not stop.exists():
            beat()
            if pause.exists():  # takes effect between tasks
                time.sleep(0.3)
                continue
            if datetime.now(timezone.utc).date() != today:
                write_summaries(engine, today)
                today = datetime.now(timezone.utc).date()
            try:
                daily_backup(engine)
            except Exception as exc:
                db.log("ERROR", f"backup failed: {exc}")
            slot = int(time.time() // (cfg.archive_check_hours * 3600))
            db.enqueue("scan", {"slot": slot}, 100)
            midnight = today.isoformat()
            count = db.one("SELECT count(*) n FROM experiments WHERE started_at>=?", midnight)["n"]
            problem = resources.blocked(cfg) or (
                f"daily limit of {cfg.max_experiments_per_day} experiments reached"
                if count >= cfg.max_experiments_per_day else None)
            if problem != reason_blocked:
                db.log("WARNING" if problem else "INFO", problem or "resources available again")
                reason_blocked = problem
            exclude = planner.EXPERIMENT_KINDS if problem else ()
            task = db.claim(exclude)
            if not task and cfg.autonomous and not problem:
                if planner.plan(db, session, engine.memory, cfg.literature_retry_hours):
                    task = db.claim()
            if task:
                idle_said = False
                show(f"running {task['kind']} {task['payload']}", "INFO", colour)
                db.log("INFO", f"task started: {task['kind']} {task['payload']}")
                execute(engine, task, beat)
                state = db.one("SELECT state FROM tasks WHERE id=?", task["id"])["state"]
                word = "will be retried" if state == "QUEUED" else state.lower()
                db.log("INFO", f"task {word}: {task['kind']} {task['payload']}")
                show(f"  {word}", {"done": "PASS", "failed": "FAIL"}.get(word, "WARNING"), colour)
                db.run("UPDATE sessions SET checkpoint=? WHERE id=?", now(), session)
                report.processed += 1
                report.succeeded += state == "DONE"
                report.failed += state == "FAILED"
                report.retrying += state == "QUEUED"
            elif once:
                break
            elif not idle_said:  # say why nothing is happening, once
                idle_said = True
                why = problem or planner.why_idle(db)
                show("idle: " + why, "WARNING", colour)
                for line in leftovers(db):
                    show("  " + line, "", colour)
                db.log("INFO", "idle: " + why)
            wait = cfg.pause_seconds if task else cfg.idle_seconds
            end = time.monotonic() + wait
            while time.monotonic() < end and not stopping and not stop.exists() and not pause.exists():
                beat()
                time.sleep(min(0.5, wait))
    finally:
        reason = "stop requested" if stop.exists() or stopping else "queue exhausted" if once else "error"
        stop.unlink(missing_ok=True)
        db.run("UPDATE sessions SET ended_at=?,end_reason=? WHERE id=?", now(), reason, session)
        db.log("INFO", "engine stopped")
        try:
            write_summaries(engine, today)
        except Exception as exc:
            db.log("ERROR", f"could not write summaries: {exc}")
        for s, h in old.items():
            signal.signal(s, h)
        (cfg.data / "engine.json").unlink(missing_ok=True)
        lock.release()
    if reason_blocked:
        report.notes.append(f"experiments held back: {reason_blocked}")
    elif not report.processed:
        report.notes.append(planner.why_idle(db) if cfg.autonomous else "autonomous planning is off")
    report.notes += leftovers(db)
    return report
