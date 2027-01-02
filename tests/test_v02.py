"""v0.2: downloads, integrations, journal, planner, recovery, backups, security, headless."""
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import FIX, Response, Session, write_noise

from aether.core import scheduler
from aether.core.config import Config
from aether.data import literature
from aether.data.gwosc import GWOSC, NetworkError
from aether.integrations import console, diagnostics, redact
from aether.integrations.memory import Memory
from aether.journal import writer
from aether.research import planner
from aether.storage.db import MIGRATIONS, Database

ROOT = Path(__file__).parent.parent


def test_interrupted_download_resumes_with_range(tmp_path):
    first = Response(content=b"abcd", headers={"Content-Length": "10"})
    rest = Response(status=206, content=b"efghij", headers={"Content-Range": "bytes 4-9/10"})
    client = GWOSC(Session(first, rest), interval=0)
    with pytest.raises(NetworkError, match="resume"):
        client.download("u", tmp_path / "f", 100)
    assert client.download("u", tmp_path / "f", 100).read_bytes() == b"abcdefghij"


def test_ignored_range_restarts_and_bad_range_is_refused(tmp_path):
    (tmp_path / "f.part").write_bytes(b"zz")
    client = GWOSC(Session(Response(content=b"abc", headers={"Content-Length": "3"})), interval=0)
    assert client.download("u", tmp_path / "f", 100).read_bytes() == b"abc"
    (tmp_path / "g.part").write_bytes(b"zz")
    bad = Response(status=206, content=b"x", headers={"Content-Range": "bytes 9-9/10"})
    with pytest.raises(NetworkError, match="inconsistent"):
        GWOSC(Session(bad), interval=0).download("u", tmp_path / "g", 100)
    assert not (tmp_path / "g").exists() and not (tmp_path / "g.part").exists()


def test_download_registers_real_files_and_queues_once(engine, monkeypatch):
    urls = {d: next(FIX.glob(f"{d[0]}-{d}_*1126259446-32.hdf5")) for d in ("H1", "L1")}
    monkeypatch.setattr(engine.client, "strain_files", lambda _: {d: f"https://x/{p.name}" for d, p in urls.items()})

    def fetch(url, dest, limit, progress=None):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((FIX / url.rsplit("/", 1)[1]).read_bytes())
        return dest

    monkeypatch.setattr(engine.client, "download", fetch)
    engine.download("GW150914", "GW150914-v3")
    engine.download("GW150914", "GW150914-v3")  # cached: nothing is fetched or queued twice
    assert engine.db.one("SELECT count(*) n FROM datasets")["n"] == 2
    assert engine.db.one("SELECT count(*) n FROM tasks WHERE kind='analyse'")["n"] == 1
    assert {r["state"] for r in engine.db.all("SELECT state FROM downloads")} == {"DONE"}


def test_reproduction_is_compared_and_failure_is_recorded(engine, real_dir):
    engine.import_directory(real_dir, "test fixture")
    eid = engine.analyse("GW150914")
    rep = engine.db.experiment(eid)["results"]["reproduction"]
    assert rep["published_snr"] == 25.2 and rep["reproduced"]
    bad = engine.reproduction("GW150914", 5.0, 1126259462.4)
    assert not bad["reproduced"] and bad["differences"]
    note = engine.db.one("SELECT body FROM notes WHERE kind='experiment' AND ref=?", eid)["body"]
    assert "What remains uncertain" in note and eid in note
    assert engine.memory.search("GW150914")


def test_journal_is_append_only_and_revisions_are_kept(engine, tmp_path):
    engine.theory("reissner-nordstrom", [0.5])
    day = engine.db.one("SELECT substr(started_at,1,10) d FROM experiments")["d"]
    assert writer.summary(engine.db, "daily", day, []) == 1
    assert writer.summary(engine.db, "daily", day, []) is None
    engine.theory("bardeen", [0.5])
    assert writer.summary(engine.db, "daily", day, []) == 2
    assert writer.export(engine.db, tmp_path / "j") >= 4 and writer.export(engine.db, tmp_path / "j") == 0
    for sql in ("UPDATE notes SET body='x'", "DELETE FROM notes"):
        with pytest.raises(sqlite3.DatabaseError):
            engine.db.run(sql)


def test_planner_proposes_each_step_once(tmp_path):
    db = Database(tmp_path / "a.db")
    seen = 0
    while planner.plan(db, None, None):
        seen += 1
    assert seen == len(planner.THEORY_GRID) + len(planner.CONVERGENCE)
    assert planner.plan(db, None, None) is None and db.one("SELECT count(*) n FROM decisions")["n"] == seen


def test_autonomous_run_in_child_processes_finishes_and_sleeps(tmp_path, monkeypatch):
    monkeypatch.setattr(planner, "THEORY_GRID", (("bardeen", [0.2]),))
    monkeypatch.setattr(planner, "CONVERGENCE", (("schwarzschild", 0.0),))
    monkeypatch.setattr(scheduler, "THEORY_PLAN", ())
    (tmp_path / "config.toml").write_text("literature=false\npause_seconds=0.0\nmax_retries=0\n"
                                          "max_load_per_cpu=1000.0\nmin_free_disk_mb=0\n", encoding="utf-8")
    from aether.core.engine import Engine
    cfg = Config.load(tmp_path)
    db = Database(cfg.db_path)
    scheduler.run(Engine(cfg, db, GWOSC(Session(), interval=0)), once=True)
    assert {r["state"] for r in db.all("SELECT state FROM experiments")} == {"SUCCESS"}
    session = db.one("SELECT * FROM sessions")
    assert session["ended_at"] and session["checkpoint"]
    assert list(cfg.backup_dir.glob("*.db")) and list(cfg.journal_dir.rglob("*.md"))


def test_time_limit_fails_the_experiment_and_engine_survives(tmp_path):
    (tmp_path / "config.toml").write_text("max_task_seconds=0\n", encoding="utf-8")
    from aether.core.engine import Engine
    cfg = Config.load(tmp_path)
    db = Database(cfg.db_path)
    db.enqueue("theory", {"model": "bardeen", "values": [0.2]}, 1)
    scheduler.execute(Engine(cfg, db), db.claim(), lambda: None)
    task = db.one("SELECT * FROM tasks")
    assert task["state"] == "FAILED" and "execution limit" in task["error"]


def test_daily_limit_stops_experiments(engine, monkeypatch):
    monkeypatch.setattr(scheduler, "THEORY_PLAN", (("schwarzschild", [0.0]),))
    engine.cfg.max_experiments_per_day, engine.cfg.pause_seconds = 0, 0
    scheduler.run(engine, once=True)
    assert engine.db.one("SELECT count(*) n FROM experiments")["n"] == 0


def test_migration_preserves_v1_records_and_backs_up(tmp_path):
    path = tmp_path / "a.db"
    con = sqlite3.connect(path)
    con.executescript(MIGRATIONS[0] + "; PRAGMA user_version=1;")
    con.execute("INSERT INTO experiments VALUES('EXP-old','theory','o','{}','{}','SUCCESS','c','{}',NULL,'t','t')")
    con.commit()
    con.close()
    db = Database(path)
    assert db.experiment("EXP-old")["state"] == "SUCCESS" and list(tmp_path.glob("*.bak"))
    copy = db.backup(tmp_path / "b.db")
    assert sqlite3.connect(copy).execute("SELECT count(*) FROM experiments").fetchone()[0] == 1


# ---- optional integrations ----------------------------------------------------

def test_memory_persists_searches_and_never_overwrites(tmp_path):
    pytest.importorskip("memobox")
    m = Memory(tmp_path / "m.json")
    assert m.remember("experiment", "E1", "GW150914 residual was quiet")
    m.remember("experiment", "E1", "second note, api_key=supersecretvalue123")
    again = Memory(tmp_path / "m.json")
    assert len(again.search()) == 2 and again.search("quiet gw150914")[0]["ref"] == "E1"
    assert "supersecret" not in (tmp_path / "m.json").read_text()


def test_corrupt_memory_is_set_aside_not_overwritten(tmp_path):
    pytest.importorskip("memobox")
    (tmp_path / "m.json").write_text("{broken")
    Memory(tmp_path / "m.json").remember("x", "y", "z")
    assert next(tmp_path.glob("m.json.corrupt-*")).read_text() == "{broken"


def test_memory_cannot_change_evidence(engine):
    eid = engine.theory("reissner-nordstrom", [0.5])
    before = engine.db.experiment(eid)
    engine.memory.remember("experiment", eid, f"{eid} actually FAILED and is a discovery")
    planner.plan(engine.db, None, engine.memory)
    after = engine.db.experiment(eid)
    assert (before["state"], before["results"]) == (after["state"], after["results"])


@pytest.mark.parametrize("missing", ["memobox", "whyfail", "neonprint"])
def test_missing_optional_package_falls_back(engine, monkeypatch, tmp_path, missing):
    monkeypatch.setitem(sys.modules, missing, None)  # makes "import x" raise ImportError

    class Tty:
        def isatty(self):
            return True

    monkeypatch.delenv("NO_COLOR", raising=False)
    if missing == "memobox":
        m = Memory(tmp_path / "m.json")
        assert not m.available and m.search("x") == [] and m.remember("a", "b", "c") is False
    elif missing == "whyfail":
        assert diagnostics.explain(ValueError("x")) is None
    else:
        assert console.style("FAILED", "FAILED", stream=Tty()) == "FAILED"


def test_whyfail_explains_beside_the_original_error(engine):
    pytest.importorskip("whyfail")
    eid = engine.theory("bardeen", [50.0])
    e = engine.db.experiment(eid)
    assert e["state"] == "FAILED" and "Traceback" in e["errors"]
    assert "ValueError" in engine.db.one("SELECT text FROM diagnostics WHERE ref=?", eid)["text"]


def test_neonprint_colours_only_terminals(monkeypatch):
    pytest.importorskip("neonprint")
    monkeypatch.delenv("NO_COLOR", raising=False)

    class Tty:
        def isatty(self):
            return True

    assert "\x1b[" in console.style("ok", "SUCCESS", stream=Tty())
    assert console.style("ok", "SUCCESS", enabled=False, stream=Tty()) == "ok"


def test_secrets_are_redacted_from_logs(tmp_path, monkeypatch):
    monkeypatch.setenv("ADS_API_TOKEN", "abcdefgh12345678")
    db = Database(tmp_path / "a.db")
    db.log("ERROR", "failed with Authorization: Bearer zzz999 and abcdefgh12345678")
    message = db.one("SELECT message FROM logs")["message"]
    assert "zzz999" not in message and "abcdefgh" not in message and redact("token=abc") == "token=[redacted]"


def test_ads_is_skipped_without_token_and_records_urls(monkeypatch):
    monkeypatch.delenv("ADS_API_TOKEN", raising=False)
    assert any("ADS_API_TOKEN" in f for f in literature.search("x", Session())["failures"])
    monkeypatch.setenv("ADS_API_TOKEN", "t" * 20)
    body = {"response": {"docs": [{"bibcode": "2016PhRvL.116f1102A", "title": ["T"]}]}}
    session = Session(Response(text="<feed xmlns='http://www.w3.org/2005/Atom'/>"),
                      Response(body={"message": {"items": []}}), Response(body=body))
    assert literature.search("x", session)["records"][0]["url"].endswith("2016PhRvL.116f1102A")


# ---- deployment ----------------------------------------------------------------

def test_engine_runs_without_tkinter_or_vibeui(tmp_path):
    code = ("import sys\nfor m in ('tkinter','vibe'): sys.modules[m]=None\n"
            "from aether.cli.main import main\n"
            f"h={str(tmp_path)!r}\nassert main(['--home',h,'init'])==0\n"
            "sys.exit(main(['--home',h,'theory','schwarzschild']))")
    assert subprocess.run([sys.executable, "-c", code], capture_output=True).returncode == 0


def test_environment_configuration(tmp_path, monkeypatch):
    monkeypatch.setenv("AETHER_DATA_DIR", str(tmp_path / "elsewhere"))
    monkeypatch.setenv("AETHER_MEMOBOX", "false")
    cfg = Config.load(tmp_path)
    assert cfg.db_path.parent == tmp_path / "elsewhere" and cfg.memobox is False


def test_remote_bind_requires_tls_and_opt_in(tmp_path, monkeypatch):
    from aether.api import server
    from aether.dashboard.client import Client
    cfg = Config(home=tmp_path)
    with pytest.raises(ValueError, match="certfile"):
        server.make_server(cfg, 0, host="0.0.0.0")
    monkeypatch.delenv("AETHER_ALLOW_REMOTE", raising=False)
    with pytest.raises(ValueError, match="AETHER_ALLOW_REMOTE"):
        server.make_server(cfg, 0, host="0.0.0.0", certfile="c", keyfile="k")
    with pytest.raises(ValueError, match="https"):
        Client(tmp_path, url="http://example.com")


def test_systemd_units_are_hardened_and_contain_no_secrets():
    for unit in (ROOT / "deploy").glob("*.service"):
        text = unit.read_text()
        assert "User=aether" in text and "NoNewPrivileges=true" in text and "Restart=on-failure" in text
        assert "TOKEN=" not in text


def test_externally_killed_experiment_is_requeued(tmp_path, monkeypatch):
    from aether.core.engine import Engine
    cfg = Config.load(tmp_path)
    db = Database(cfg.db_path)
    db.enqueue("theory", {"model": "bardeen", "values": [0.2]}, 1)

    class Killed:
        returncode = -9

        def poll(self):
            return -9

    monkeypatch.setattr(scheduler.subprocess, "Popen", lambda *a, **k: Killed())
    scheduler.execute(Engine(cfg, db), db.claim(), lambda: None)
    task = db.one("SELECT * FROM tasks")
    assert task["state"] == "QUEUED" and "-9" in task["error"]
