"""aether command-line interface."""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path

from .. import __version__
from ..core import scheduler
from ..core.config import TEMPLATE, Config
from ..core.engine import Engine, environment
from ..data import datasets
from ..data.gwosc import ArchiveError, NetworkError
from ..integrations.console import style
from ..integrations.diagnostics import explain
from ..journal import writer as journal
from ..research import hypotheses, reports
from ..storage.db import Database, now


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
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--certfile")
    sv.add_argument("--keyfile")
    sv.add_argument("--allowed-host", action="append", default=[], help="host name clients use (remote only)")
    db_ = sub.add_parser("dashboard", help="open the desktop dashboard")
    db_.add_argument("--port", type=int, default=8765)
    db_.add_argument("--no-autostart", action="store_true", help="do not start the API server")
    db_.add_argument("--url", help="remote API, https://host:port")
    db_.add_argument("--token-file", type=Path)
    db_.add_argument("--cafile", help="certificate to trust for a self-signed server")
    for name in ("backup", "verify-live"):
        sub.add_parser(name)
    sub.add_parser("run-task", help=argparse.SUPPRESS).add_argument("id", type=int)
    j = sub.add_parser("journal", help="research journal").add_subparsers(dest="action", required=True)
    j.add_parser("list")
    j.add_parser("show").add_argument("id", type=int)
    j.add_parser("export")
    j.add_parser("summarise")
    sub.add_parser("memory", help="search research memory").add_argument("query", nargs="*")
    sub.add_parser("start").add_argument("--once", action="store_true", help="exit when no task is ready")
    im = sub.add_parser("import", help="register local GWOSC HDF5 files")
    im.add_argument("folder", type=Path)
    im.add_argument("--source", required=True, help="where the files came from")
    sub.add_parser("analyse").add_argument("event")
    th = sub.add_parser("theory")
    th.add_argument("model", choices=["schwarzschild", "reissner-nordstrom", "bardeen", "schwarzschild-de-sitter"])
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
    for module, on in (("neonprint", cfg.neonprint), ("whyfail", cfg.whyfail), ("memobox", cfg.memobox)):
        state = "disabled" if not on else "installed" if find_spec(module) else "not installed (optional)"
        print(f"optional {module}: {state}")
    try:
        engine.client._get("https://gwosc.org/api/v2/runs")
        print("GWOSC: reachable")
    except (NetworkError, ArchiveError) as exc:
        print("GWOSC: UNAVAILABLE -", exc)
        ok = False
    return 0 if ok and not bad else 1


def verify_live(engine: Engine) -> int:
    """Real end-to-end check against GWOSC: discover, download, analyse GW150914, compare."""
    event = next((e for e in engine.client.events() if e["name"] == "GW150914"), None)
    if not event:
        raise ArchiveError("GW150914 is not in the returned event list")
    engine.scan()
    engine.download("GW150914", event["version_id"])
    eid = engine.analyse("GW150914")
    e = engine.db.experiment(eid)
    print(eid, e["state"], json.dumps((e["results"] or {}).get("reproduction"), indent=2))
    ok = e["state"] != "FAILED" and all(d["detector"] for d in e["datasets"])
    return 0 if ok else 1


def status(engine: Engine) -> None:
    db = engine.db
    lock = scheduler.Lock(engine.cfg.data / "engine.lock")
    free = lock.acquire()
    lock.release()
    print("engine:", "stopped" if free else "running")
    for title, sql in (("tasks", "SELECT state k, count(*) n FROM tasks GROUP BY state"),
                       ("experiments", "SELECT state k, count(*) n FROM experiments GROUP BY state")):
        print(f"{title}:", ", ".join(style(f"{r['k']}={r['n']}", r["k"], engine.cfg.neonprint) for r in db.all(sql)) or "none")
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
        try:
            return serve(cfg, a.port, host=a.host, certfile=a.certfile, keyfile=a.keyfile,
                         allowed_hosts=tuple(a.allowed_host))
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    if a.cmd == "dashboard":
        try:
            from ..dashboard.app import launch
        except ImportError as exc:
            print(f"dashboard dependencies missing ({exc}); run: pip install \".[dashboard]\"", file=sys.stderr)
            return 1
        return launch(home, a.port, autostart=not (a.no_autostart or a.url), url=a.url,
                      token_file=a.token_file, cafile=a.cafile)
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
            (cfg.data / "stop").touch()
            print("stop requested; the engine exits after its current task")
        elif a.cmd in ("pause", "resume"):
            flag = cfg.data / "pause"
            if not scheduler.is_running(home):
                raise RuntimeError("the engine is not running")
            flag.touch() if a.cmd == "pause" else flag.unlink(missing_ok=True)
            print("pause requested; takes effect after the current task" if a.cmd == "pause" else "resumed")
        elif a.cmd == "run-task":
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            task = db.one("SELECT * FROM tasks WHERE id=? AND state='RUNNING'", a.id)
            if not task:
                raise KeyError("no such running task")
            task["payload"] = json.loads(task["payload"])
            engine.run_task(task)
        elif a.cmd == "backup":
            print(db.backup(cfg.backup_dir / f"aether-manual-{now().replace(':', '')}.db"))
        elif a.cmd == "verify-live":
            return verify_live(engine)
        elif a.cmd == "journal":
            if a.action == "list":
                for n in db.all("SELECT id,kind,ref,revision,created_at FROM notes ORDER BY id"):
                    print(n["id"], n["kind"], n["ref"], f"r{n['revision']}", n["created_at"], sep="  ")
            elif a.action == "show":
                n = db.one("SELECT body FROM notes WHERE id=?", a.id)
                if not n:
                    raise KeyError(f"no journal entry {a.id}")
                print(n["body"])
            else:
                if a.action == "summarise":
                    scheduler.write_summaries(engine, datetime.now(timezone.utc).date())
                print(f"{journal.export(db, cfg.journal_dir)} new file(s) in {cfg.journal_dir}")
        elif a.cmd == "memory":
            if not engine.memory.available:
                print(engine.memory.problem)
            for m in engine.memory.search(" ".join(a.query)):
                print(f"[{m['kind']} {m['ref']}] {m['text']}")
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
            print(f"{eid}  {style(e['state'], e['state'], cfg.neonprint)}  {e['conclusion']}")
            return 1 if e["state"] == "FAILED" else 0
        elif a.cmd == "experiment" and a.action == "list":
            for r in db.all("SELECT id,kind,state,conclusion,started_at FROM experiments ORDER BY started_at,rowid"):
                print(r["id"], r["kind"], style(r["state"], r["state"], cfg.neonprint), r["started_at"], r["conclusion"] or "", sep="  ")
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
    except BrokenPipeError:  # output piped into a command that exited early
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except Exception as exc:
        print(style(f"error: {type(exc).__name__}: {exc}", "ERROR", cfg.neonprint, sys.stderr), file=sys.stderr)
        hint = explain(exc, cfg.whyfail, cfg.whyfail_locals)
        if hint:
            print(hint, file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
