"""SQLite research record: versioned schema, append-only evidence, persistent task queue."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from ..integrations import redact

MIGRATIONS = [
    """
    CREATE TABLE datasets(id TEXT PRIMARY KEY, event TEXT, detector TEXT, path TEXT NOT NULL,
      sha256 TEXT NOT NULL UNIQUE, source TEXT NOT NULL, verified_origin INTEGER NOT NULL,
      retrieved_at TEXT NOT NULL, bytes INTEGER NOT NULL, meta TEXT NOT NULL);
    CREATE TABLE catalogue(name TEXT PRIMARY KEY, gps REAL, source TEXT NOT NULL, retrieved_at TEXT NOT NULL);
    CREATE TABLE experiments(id TEXT PRIMARY KEY, kind TEXT NOT NULL, objective TEXT NOT NULL,
      config TEXT NOT NULL, environment TEXT NOT NULL, state TEXT NOT NULL, conclusion TEXT,
      results TEXT, errors TEXT, started_at TEXT NOT NULL, finished_at TEXT);
    CREATE TABLE experiment_datasets(experiment_id TEXT REFERENCES experiments(id),
      dataset_id TEXT REFERENCES datasets(id), PRIMARY KEY(experiment_id, dataset_id));
    CREATE TABLE findings(id INTEGER PRIMARY KEY, experiment_id TEXT NOT NULL REFERENCES experiments(id),
      summary TEXT NOT NULL, state TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE validations(id INTEGER PRIMARY KEY, experiment_id TEXT NOT NULL REFERENCES experiments(id),
      name TEXT NOT NULL, passed INTEGER NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE hypotheses(id TEXT PRIMARY KEY, programme TEXT NOT NULL, subject TEXT NOT NULL UNIQUE,
      created_at TEXT NOT NULL);
    CREATE TABLE hypothesis_versions(hypothesis_id TEXT REFERENCES hypotheses(id), version INTEGER,
      status TEXT NOT NULL, body TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL,
      PRIMARY KEY(hypothesis_id, version));
    CREATE TABLE evidence(id INTEGER PRIMARY KEY, hypothesis_id TEXT REFERENCES hypotheses(id),
      experiment_id TEXT REFERENCES experiments(id), version INTEGER, supports INTEGER, note TEXT NOT NULL);
    CREATE TABLE literature(id INTEGER PRIMARY KEY, identifier TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
      authors TEXT, published TEXT, abstract TEXT, source TEXT NOT NULL, retrieved_at TEXT NOT NULL);
    CREATE TABLE hypothesis_literature(hypothesis_id TEXT REFERENCES hypotheses(id),
      literature_id INTEGER REFERENCES literature(id), relation TEXT NOT NULL,
      PRIMARY KEY(hypothesis_id, literature_id));
    CREATE TABLE tasks(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
      config_hash TEXT NOT NULL UNIQUE, priority INTEGER NOT NULL, state TEXT NOT NULL,
      attempts INTEGER NOT NULL DEFAULT 0, not_before REAL NOT NULL DEFAULT 0, error TEXT,
      updated_at TEXT NOT NULL);
    CREATE TABLE reports(experiment_id TEXT PRIMARY KEY REFERENCES experiments(id), path TEXT NOT NULL,
      created_at TEXT NOT NULL);
    CREATE TABLE logs(id INTEGER PRIMARY KEY, level TEXT, message TEXT, created_at TEXT);
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
    CREATE TRIGGER hv_no_update BEFORE UPDATE ON hypothesis_versions
      BEGIN SELECT RAISE(ABORT, 'hypothesis versions are immutable'); END;
    CREATE TRIGGER hv_no_delete BEFORE DELETE ON hypothesis_versions
      BEGIN SELECT RAISE(ABORT, 'hypothesis versions are immutable'); END;
    CREATE TRIGGER exp_frozen BEFORE UPDATE ON experiments WHEN OLD.finished_at IS NOT NULL
      AND (NEW.results IS NOT OLD.results OR NEW.errors IS NOT OLD.errors OR NEW.config IS NOT OLD.config)
      BEGIN SELECT RAISE(ABORT, 'finished experiment evidence is immutable'); END;
    CREATE TRIGGER exp_failed BEFORE UPDATE OF state ON experiments WHEN OLD.state = 'FAILED'
      BEGIN SELECT RAISE(ABORT, 'a failed experiment stays failed'); END;
    """,
    """
    ALTER TABLE catalogue ADD COLUMN params TEXT;
    ALTER TABLE literature ADD COLUMN url TEXT;
    CREATE TABLE sessions(id TEXT PRIMARY KEY, started_at TEXT NOT NULL, ended_at TEXT, end_reason TEXT,
      version TEXT NOT NULL, heartbeat TEXT, checkpoint TEXT);
    CREATE TABLE decisions(id INTEGER PRIMARY KEY, session_id TEXT, at TEXT NOT NULL, kind TEXT NOT NULL,
      payload TEXT NOT NULL, reason TEXT NOT NULL);
    CREATE TABLE notes(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, ref TEXT NOT NULL, revision INTEGER NOT NULL,
      created_at TEXT NOT NULL, body TEXT NOT NULL, record TEXT NOT NULL, UNIQUE(kind, ref, revision));
    CREATE TABLE downloads(url TEXT PRIMARY KEY, event TEXT NOT NULL, state TEXT NOT NULL, bytes INTEGER NOT NULL,
      total INTEGER, error TEXT, updated_at TEXT NOT NULL);
    CREATE TABLE diagnostics(id INTEGER PRIMARY KEY, ref TEXT NOT NULL, at TEXT NOT NULL, text TEXT NOT NULL);
    CREATE TRIGGER notes_no_update BEFORE UPDATE ON notes
      BEGIN SELECT RAISE(ABORT, 'journal entries are append-only'); END;
    CREATE TRIGGER notes_no_delete BEFORE DELETE ON notes
      BEGIN SELECT RAISE(ABORT, 'journal entries are append-only'); END;
    """,
]

STATES = ("RUNNING", "SUCCESS", "FAILED", "INCONCLUSIVE", "NO_ANOMALY", "CANDIDATE",
          "VALIDATED_CANDIDATE", "REQUIRES_REVIEW")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"


def config_hash(kind: str, payload: dict) -> str:
    return hashlib.sha256(json.dumps([kind, payload], sort_keys=True).encode()).hexdigest()


class Database:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.con = sqlite3.connect(path, timeout=30, isolation_level=None)
        self.con.row_factory = sqlite3.Row
        self.con.execute("PRAGMA foreign_keys=ON")
        self.con.execute("PRAGMA journal_mode=WAL")
        version = self.con.execute("PRAGMA user_version").fetchone()[0]
        if 0 < version < len(MIGRATIONS):  # keep a copy of existing research before changing the schema
            self.backup(path.with_name(f"{path.stem}.pre-v{len(MIGRATIONS)}.bak"))
        for i, script in enumerate(MIGRATIONS[version:], start=version + 1):
            self.con.executescript(f"BEGIN; {script}; PRAGMA user_version={i}; COMMIT;")

    def backup(self, dest: Path) -> Path:
        """Consistent online copy via SQLite's backup API, verified before it replaces anything."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".tmp")
        tmp.unlink(missing_ok=True)
        target = sqlite3.connect(tmp)
        try:
            self.con.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("backup failed its integrity check")
        finally:
            target.close()
        tmp.replace(dest)
        return dest

    def close(self) -> None:
        self.con.close()

    def run(self, sql: str, *args: Any) -> sqlite3.Cursor:
        return self.con.execute(sql, args)

    def all(self, sql: str, *args: Any) -> list[dict]:
        return [dict(r) for r in self.con.execute(sql, args)]

    def one(self, sql: str, *args: Any) -> dict | None:
        rows = self.all(sql, *args)
        return rows[0] if rows else None

    @contextmanager
    def transaction(self) -> Iterator[None]:
        self.con.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.con.execute("ROLLBACK")
            raise
        self.con.execute("COMMIT")

    def log(self, level: str, message: str) -> None:
        self.run("INSERT INTO logs(level,message,created_at) VALUES(?,?,?)", level, redact(message), now())

    # ---- experiments -------------------------------------------------------
    def start_experiment(self, kind: str, objective: str, config: dict, env: dict, datasets: tuple[str, ...] = ()) -> str:
        eid = new_id("EXP")
        with self.transaction():
            self.run("INSERT INTO experiments(id,kind,objective,config,environment,state,started_at) "
                     "VALUES(?,?,?,?,?,'RUNNING',?)", eid, kind, objective, json.dumps(config), json.dumps(env), now())
            for d in datasets:
                self.run("INSERT INTO experiment_datasets VALUES(?,?)", eid, d)
        return eid

    def finish_experiment(self, eid: str, state: str, conclusion: str, results: dict | None, errors: str | None = None) -> None:
        if state not in STATES[1:]:
            raise ValueError(f"invalid final state {state}")
        if state != "FAILED" and results is None:
            raise ValueError("an experiment without results can only be FAILED")
        cur = self.run("UPDATE experiments SET state=?,conclusion=?,results=?,errors=?,finished_at=? "
                       "WHERE id=? AND finished_at IS NULL", state, conclusion,
                       None if results is None else json.dumps(results, allow_nan=False), errors, now(), eid)
        if cur.rowcount != 1:
            raise ValueError(f"experiment {eid} is unknown or already finished")

    def experiment(self, eid: str) -> dict | None:
        row = self.one("SELECT * FROM experiments WHERE id=?", eid)
        if row:
            for k in ("config", "environment", "results"):
                row[k] = json.loads(row[k]) if row[k] else None
            row["validations"] = self.all("SELECT name,passed,detail FROM validations WHERE experiment_id=? ORDER BY id", eid)
            row["datasets"] = self.all("SELECT d.* FROM datasets d JOIN experiment_datasets e ON d.id=e.dataset_id "
                                       "WHERE e.experiment_id=?", eid)
        return row

    # ---- task queue --------------------------------------------------------
    def enqueue(self, kind: str, payload: dict, priority: int) -> bool:
        """Queue work once: an identical kind+payload is never queued twice."""
        cur = self.run("INSERT OR IGNORE INTO tasks(kind,payload,config_hash,priority,state,updated_at) "
                       "VALUES(?,?,?,?,'QUEUED',?)", kind, json.dumps(payload, sort_keys=True),
                       config_hash(kind, payload), priority, now())
        return cur.rowcount == 1

    def request(self, kind: str, payload: dict, priority: int, rerun: bool = False) -> str:
        """Manual request: 'queued', 'duplicate' (pending) or 'done' (needs rerun=True)."""
        with self.transaction():
            row = self.one("SELECT id,state FROM tasks WHERE config_hash=?", config_hash(kind, payload))
            if row is None:
                self.enqueue(kind, payload, priority)
            elif row["state"] in ("QUEUED", "RUNNING"):
                return "duplicate"
            elif not rerun:
                return "done"
            else:
                self.run("UPDATE tasks SET state='QUEUED',attempts=0,not_before=0,error=NULL,updated_at=? WHERE id=?",
                         now(), row["id"])
        return "queued"

    def claim(self, exclude: tuple[str, ...] = ()) -> dict | None:
        marks = ",".join("?" * len(exclude)) or "''"
        with self.transaction():
            t = self.one(f"SELECT * FROM tasks WHERE state='QUEUED' AND not_before<=? AND kind NOT IN ({marks}) "
                         "ORDER BY priority DESC,id LIMIT 1", time.time(), *exclude)
            if t:
                self.run("UPDATE tasks SET state='RUNNING',attempts=attempts+1,updated_at=? WHERE id=?", now(), t["id"])
                t["attempts"] += 1
                t["payload"] = json.loads(t["payload"])
        return t

    def settle(self, task_id: int, state: str, error: str | None = None, delay: float = 0) -> None:
        self.run("UPDATE tasks SET state=?,error=?,not_before=?,updated_at=? WHERE id=?",
                 state, error, time.time() + delay if delay else 0, now(), task_id)

    def recover(self) -> int:
        """Call only while holding the engine lock: requeue work cut off by a crash."""
        with self.transaction():
            n = self.run("UPDATE tasks SET state='QUEUED' WHERE state='RUNNING'").rowcount
            self.run("UPDATE experiments SET state='FAILED',errors='interrupted before completion',"
                     "conclusion='Execution interrupted',finished_at=? WHERE state='RUNNING'", now())
        return n
