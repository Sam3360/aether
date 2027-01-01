"""aether command-line interface."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .. import __version__
from ..core import scheduler
from ..core.config import TEMPLATE, Config
from ..core.engine import Engine, environment
from ..data import datasets
from ..data.gwosc import ArchiveError, NetworkError
from ..research import hypotheses, reports
from ..storage.db import Database


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aether", description="Autonomous Exploration of Theoretical and Empirical Relativity")
    p.add_argument("--home", type=Path, default=Path(os.environ.get("AETHER_HOME", ".")), help="project directory")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("init", "status", "stop", "scan", "doctor"):
        sub.add_parser(name)
    for name in ("pause", "resume"):
        sub.add_parser(name)
    sv = sub.add_parser("serve", help="local API for the dashboard")
    sv.add_argument("--port", type=int, default=8765)
    db_ = sub.add_parser("dashboard", help="open the desktop dashboard")
    db_.add_argument("--port", type=int, default=8765)
    db_.add_argument("--no-autostart", action="store_true", help="do not start the API server")
    sub.add_parser("start").add_argument("--once", action="store_true", help="exit when no task is ready")
    im = sub.add_parser("import", help="register local GWOSC HDF5 files")
    im.add_argument("folder", type=Path)
    im.add_argument("--source", required=True, help="where the files came from")
    sub.add_parser("analyse").add_argument("event")
    th = sub.add_parser("theory")
    th.add_argument("model", choices=["schwarzschild", "reissner-nordstrom", "bardeen"])
    th.add_argument("values", nargs="*", type=float)
    for name in ("experiment", "hypothesis"):
        s = sub.add_parser(name).add_subparsers(dest="action", required=True)
        s.add_parser("list")
        s.add_parser("show").add_argument("id")
    sub.add_parser("validate").add_argument("id")
    sub.add_parser("report").add_argument("id")
    return p


def doctor(engine: Engine) -> int:
    cfg, db, ok = engine.cfg, engine.db, True
    print("environment:", json.dumps(environment()))
    integrity = db.one("PRAGMA integrity_check")["integrity_check"]
    print("database:", integrity)
    ok &= integrity == "ok"
    bad = 0
    for row in db.all("SELECT * FROM datasets"):
        try:
            datasets.verified_path(row)
        except Exception as exc:
            print("dataset:", exc)
            bad += 1
    print(f"datasets: {bad} with problems")
    try:
        engine.client._get("https://gwosc.org/api/v2/runs")
        print("GWOSC: reachable")
    except (NetworkError, ArchiveError) as exc:
        print("GWOSC: UNAVAILABLE -", exc)
        ok = False
    return 0 if ok and not bad else 1


def status(engine: Engine) -> None:
    db = engine.db
    lock = scheduler.Lock(engine.cfg.home / "data" / "engine.lock")
    free = lock.acquire()
    lock.release()
    print("engine:", "stopped" if free else "running")
    for title, sql in (("tasks", "SELECT state k, count(*) n FROM tasks GROUP BY state"),
                       ("experiments", "SELECT state k, count(*) n FROM experiments GROUP BY state")):
        print(f"{title}:", {r["k"]: r["n"] for r in db.all(sql)} or "none")
    print("datasets:", db.one("SELECT count(*) n FROM datasets")["n"])
    for r in db.all("SELECT kind,state,attempts,error FROM tasks WHERE error IS NOT NULL ORDER BY id DESC LIMIT 5"):
        print(f"  problem: {r['kind']} {r['state']} (attempt {r['attempts']}): {r['error'][:160]}")


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    home = a.home.resolve()
    if a.cmd == "init":
        home.mkdir(parents=True, exist_ok=True)
        cfg_file = home / "config.toml"
        if not cfg_file.exists():
            cfg_file.write_text(TEMPLATE, encoding="utf-8")
    cfg = Config.load(home)
    if a.cmd != "init" and not cfg.db_path.exists():
        print(f"not initialised: run 'aether --home {home} init'", file=sys.stderr)
        return 2
    if a.cmd == "serve":
        from ..api.server import serve
        return serve(cfg, a.port)
    if a.cmd == "dashboard":
        try:
            from ..dashboard.app import launch
        except ImportError as exc:
            print(f"dashboard dependencies missing ({exc}); run: pip install \".[dashboard]\"", file=sys.stderr)
            return 1
        return launch(home, a.port, autostart=not a.no_autostart)
    db = Database(cfg.db_path)
    engine = Engine(cfg, db)
    try:
        if a.cmd == "init":
            print("initialised", home)
        elif a.cmd == "status":
            status(engine)
        elif a.cmd == "start":
            print(f"processed {scheduler.run(engine, a.once)} task(s)")
        elif a.cmd == "stop":
            (home / "data" / "stop").touch()
            print("stop requested; the engine exits after its current task")
        elif a.cmd in ("pause", "resume"):
            flag = home / "data" / "pause"
            if not scheduler.is_running(home):
                raise RuntimeError("the engine is not running")
            flag.touch() if a.cmd == "pause" else flag.unlink(missing_ok=True)
            print("pause requested; takes effect after the current task" if a.cmd == "pause" else "resumed")
        elif a.cmd == "scan":
            print(engine.scan())
        elif a.cmd == "import":
            print("imported and queued:", engine.import_directory(a.folder, a.source))
        elif a.cmd in ("analyse", "validate", "theory"):
            if a.cmd == "analyse":
                eid = engine.analyse(a.event)
            elif a.cmd == "validate":
                eid = engine.validate(a.id)
            else:
                eid = engine.theory(a.model, a.values or [0.0 if a.model == "schwarzschild" else 0.5])
            e = db.experiment(eid)
            print(f"{eid}  {e['state']}  {e['conclusion']}")
            return 1 if e["state"] == "FAILED" else 0
        elif a.cmd == "experiment" and a.action == "list":
            for r in db.all("SELECT id,kind,state,conclusion,started_at FROM experiments ORDER BY started_at,rowid"):
                print(r["id"], r["kind"], r["state"], r["started_at"], r["conclusion"] or "", sep="  ")
        elif a.cmd == "experiment":
            e = db.experiment(a.id)
            if not e:
                raise KeyError(f"no experiment {a.id}")
            print(json.dumps(e, indent=2))
        elif a.cmd == "hypothesis" and a.action == "list":
            for r in db.all("SELECT id,programme FROM hypotheses"):
                v = hypotheses.latest(db, r["id"])
                print(r["id"], r["programme"], f"v{v['version']}", v["status"], v["body"]["description"], sep="  ")
        elif a.cmd == "hypothesis":
            print(json.dumps(hypotheses.history(db, a.id), indent=2))
        elif a.cmd == "report":
            print(reports.render(db, a.id, cfg.report_dir))
        elif a.cmd == "doctor":
            return doctor(engine)
        return 0
    except Exception as exc:
        print(f"error: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
