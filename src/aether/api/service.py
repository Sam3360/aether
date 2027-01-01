"""Read models and commands. Every value comes from the database or the engine's files."""
from __future__ import annotations

import base64
import json
import subprocess
import sys
import time
from pathlib import Path

from .. import __version__
from ..core import scheduler
from ..core.config import Config
from ..research import hypotheses, reports
from ..storage.db import Database
from ..theory import relativity
from . import series


class Conflict(Exception):
    """The request is valid but cannot be carried out in the current state."""


class NotFound(Exception):
    pass


def engine_state(cfg: Config, db: Database) -> dict:
    running = scheduler.is_running(cfg.home)
    current = db.all("SELECT id,kind,payload FROM tasks WHERE state='RUNNING'") if running else []
    state = "stopped"
    if running:
        flags = cfg.home / "data"
        if (flags / "stop").exists():
            state = "stopping"
        elif (flags / "pause").exists():
            state = "pausing" if current else "paused"
        else:
            state = "running"
    return {"state": state, "current": current}


def status(cfg: Config, db: Database) -> dict:
    rev = db.one("SELECT (SELECT ifnull(max(id),0) FROM logs) l,(SELECT count(*) FROM experiments) e,"
                 "(SELECT count(*) FROM experiments WHERE finished_at IS NOT NULL) f,"
                 "(SELECT count(*) FROM tasks WHERE state='QUEUED') q,(SELECT count(*) FROM datasets) d,"
                 "(SELECT count(*) FROM hypothesis_versions) h")
    return {"version": __version__, "home": str(cfg.home), "engine": engine_state(cfg, db),
            "queued": rev["q"], "revision": "-".join(str(v) for v in rev.values())}


def experiments(db: Database) -> list[dict]:
    rows = db.all("SELECT id,kind,state,conclusion,config,started_at,finished_at,errors FROM experiments "
                  "ORDER BY started_at DESC,rowid DESC")
    by_id, child = {r["id"]: r for r in rows}, {}
    for r in rows:
        r["config"] = json.loads(r["config"])
        if r["kind"] == "validation":
            child.setdefault(r["config"]["parent"], r["state"])  # newest first
    for r in rows:
        cfg = r["config"]
        src = by_id.get(cfg.get("parent"), r)["config"]
        r["subject"] = src.get("event") or src.get("model") or "unavailable"
        r["validation"] = child.get(r["id"])
    return rows


def experiment(db: Database, eid: str) -> dict:
    e = db.experiment(eid)
    if not e:
        raise NotFound(f"no experiment {eid}")
    e["children"] = [x for x in experiments(db) if x["config"].get("parent") == eid]
    res = e["results"] or {}
    if "trigger_gps" in res:
        gps = res["trigger_gps"]
        ref = db.one("SELECT name,gps,source FROM catalogue WHERE abs(gps-?)<1 ORDER BY abs(gps-?)", gps, gps)
        e["reference"] = {**ref, "offset_s": gps - ref["gps"]} if ref else None
    return e


def hypothesis_list(db: Database) -> list[dict]:
    out = []
    for h in db.all("SELECT * FROM hypotheses ORDER BY created_at DESC,rowid DESC"):
        v = hypotheses.latest(db, h["id"])
        out.append({**h, "status": v["status"], "version": v["version"], "description": v["body"]["description"]})
    return out


def overview(cfg: Config, db: Database) -> dict:
    exps, hyps = experiments(db), hypothesis_list(db)
    count = lambda rows, key, *vals: sum(r[key] in vals for r in rows)  # noqa: E731
    return {
        "experiments_completed": sum(e["finished_at"] is not None and e["state"] != "FAILED" for e in exps),
        "experiments_running": count(exps, "state", "RUNNING"),
        "experiments_failed": count(exps, "state", "FAILED"),
        "hypotheses": len(hyps),
        "hypotheses_awaiting_test": count(hyps, "status", "PROPOSED", "UNDER_TEST"),
        "hypotheses_rejected": count(hyps, "status", "REJECTED", "NOT_SUPPORTED"),
        "hypotheses_inconclusive": count(hyps, "status", "INCONCLUSIVE"),
        "hypotheses_review": count(hyps, "status", "REQUIRES_REVIEW"),
        "candidates": [e for e in exps if e["kind"] == "analysis"
                       and e["state"] in ("CANDIDATE", "REQUIRES_REVIEW", "VALIDATED_CANDIDATE")],
        "activity": timeline(db, 15),
    }


def timeline(db: Database, limit: int = 300) -> list[dict]:
    sql = """
    SELECT started_at at,'experiment started' type,id ref,kind||' started' text FROM experiments
    UNION ALL SELECT finished_at,CASE state WHEN 'FAILED' THEN 'error' ELSE 'experiment completed' END,id,
      kind||': '||state||' - '||ifnull(conclusion,'') FROM experiments WHERE finished_at IS NOT NULL
    UNION ALL SELECT retrieved_at,'data registered',id,event||' '||detector||' from '||source FROM datasets
    UNION ALL SELECT created_at,'hypothesis',hypothesis_id,'v'||version||' '||status||': '||reason FROM hypothesis_versions
    UNION ALL SELECT created_at,'validation',experiment_id,CASE passed WHEN 1 THEN 'passed: ' ELSE 'failed: ' END||name FROM validations
    UNION ALL SELECT created_at,'report',experiment_id,'report generated' FROM reports
    UNION ALL SELECT created_at,CASE level WHEN 'INFO' THEN 'engine' ELSE 'error' END,'',message FROM logs
    """
    return db.all(f"SELECT * FROM ({sql}) ORDER BY at DESC LIMIT ?", limit)


def report(cfg: Config, db: Database, eid: str) -> dict:
    e = experiment(db, eid)
    row = db.one("SELECT path FROM reports WHERE experiment_id=?", eid)
    path = cfg.report_dir / f"{eid}.md"
    if not row or not path.exists():
        if e["state"] == "RUNNING":
            raise Conflict("the experiment is still running")
        path = reports.render(db, eid, cfg.report_dir)
    images = {}
    for name in (e["results"] or {}).get("plots", []):
        p = cfg.report_dir / Path(name).name
        if p.exists():
            images[p.name] = base64.b64encode(p.read_bytes()).decode()
    return {"id": eid, "markdown": path.read_text(encoding="utf-8"), "images": images}


def datasets_by_event(db: Database) -> dict:
    out: dict[str, list] = {}
    for d in db.all("SELECT event,detector,source,verified_origin,sha256,retrieved_at FROM datasets ORDER BY event"):
        out.setdefault(d["event"], []).append(d)
    return out


def models() -> list[dict]:
    return [{"name": m.name, "parameter": m.parameter, "validity": m.validity} for m in relativity.REGISTRY.values()]


def command(cfg: Config, db: Database, action: str) -> dict:
    """Engine lifecycle. Confirms only what has actually been observed."""
    flags = cfg.home / "data"
    running = scheduler.is_running(cfg.home)
    if action == "start":
        if running:
            raise Conflict("the engine is already running")
        kw: dict = {"creationflags": 0x00000208} if sys.platform == "win32" else {"start_new_session": True}
        with open(flags / "engine.log", "ab") as log:
            proc = subprocess.Popen([sys.executable, "-m", "aether.cli.main", "--home", str(cfg.home), "start"],
                                    stdin=subprocess.DEVNULL, stdout=log, stderr=log, **kw)
        for _ in range(150):
            if proc.poll() is not None:
                raise Conflict(f"the engine exited immediately; see {flags / 'engine.log'}")
            # the log line is written after the lock is held and start-up flags are cleared
            if db.one("SELECT value FROM meta WHERE key='pid' AND value=?", str(proc.pid)) \
                    or (sys.platform == "win32" and scheduler.is_running(cfg.home)):
                return {"message": "Engine started"}
            time.sleep(0.1)
        raise Conflict("start was not confirmed within 15 s")
    if action not in ("pause", "resume", "stop"):
        raise NotFound(f"unknown action {action}")
    if not running:
        raise Conflict("the engine is not running")
    if action == "pause":
        (flags / "pause").touch()
        return {"message": "Pause requested. The current task finishes first."}
    if action == "resume":
        if not (flags / "pause").exists():
            raise Conflict("the engine is not paused")
        (flags / "pause").unlink()
        return {"message": "Engine resumed"}
    (flags / "stop").touch()
    return {"message": "Stop requested. The current task finishes first."}


def submit(cfg: Config, db: Database, req: dict) -> dict:
    """Queue an experiment. The engine, never the API, executes it."""
    kind, rerun = req.get("kind"), bool(req.get("rerun"))
    if kind == "analyse":
        rows = {r["detector"]: r for r in db.all("SELECT * FROM datasets WHERE event=? ORDER BY rowid", req.get("event"))}
        if not {"H1", "L1"} <= rows.keys():
            raise Conflict("H1 and L1 datasets are both required for this event")
        payload, prio = {"event": req["event"], "software": __version__,
                         "data": [rows["H1"]["sha256"], rows["L1"]["sha256"]]}, 80
    elif kind == "validate":
        parent = experiment(db, str(req.get("experiment")))
        if parent["kind"] != "analysis" or parent["state"] != "CANDIDATE":
            raise Conflict("only CANDIDATE analysis experiments can be validated")
        payload, prio = {"experiment": parent["id"]}, 70
    elif kind == "theory":
        if req.get("model") not in relativity.REGISTRY:
            raise Conflict("unknown model")
        values = [float(v) for v in req.get("values", [])]
        if not values or len(values) > 20:
            raise Conflict("give between 1 and 20 parameter values")
        payload, prio = {"model": req["model"], "values": values, "software": __version__}, 40
    elif kind == "scan":
        payload, prio = {"slot": int(time.time() // (cfg.archive_check_hours * 3600))}, 100
    else:
        raise Conflict("unknown experiment kind")
    outcome = db.request(kind, payload, prio, rerun)
    if outcome == "duplicate":
        raise Conflict("this exact experiment is already queued or running")
    if outcome == "done":
        return {"queued": False, "needs_rerun": True, "message": "This exact experiment has already run."}
    note = "" if scheduler.is_running(cfg.home) else " It will run when the engine is started."
    return {"queued": True, "message": "Queued." + note}


def config_view(cfg: Config) -> dict:
    return {k: str(v) if isinstance(v, Path) else v for k, v in vars(cfg).items()}


__all__ = ["series"]
