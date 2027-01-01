import json
import sqlite3

import pytest
from conftest import FIX, Response, Session, write_noise

from aether.core import scheduler
from aether.data import datasets, literature
from aether.data.gwosc import GWOSC, ArchiveError, NetworkError
from aether.observation.signal import DataError
from aether.research import hypotheses, reports
from aether.storage.db import Database

BODY = {k: "x" for k in hypotheses.REQUIRED}


def test_import_is_checksummed_and_deduplicated(engine, noise_dir):
    engine.import_directory(noise_dir, "simulated")
    engine.import_directory(noise_dir, "simulated")
    rows = engine.db.all("SELECT * FROM datasets")
    assert len(rows) == 2 and not any(r["verified_origin"] for r in rows)
    assert engine.db.one("SELECT count(*) n FROM tasks")["n"] == 1
    path = datasets.verified_path(rows[0])
    path.chmod(0o644)
    path.write_bytes(path.read_bytes() + b"tamper")
    with pytest.raises(DataError):
        datasets.verified_path(rows[0])


def test_gwosc_parses_recorded_response_and_requires_usable_files():
    body = json.loads((FIX / "gwosc_strain_files_GW170817.json").read_text())
    assert GWOSC(Session(Response(body=body)), interval=0).strain_files("GW170817-v1") == {}  # only 4096 s files
    listing = {"next": None, "results": [{"shortName": "GW1-v1", "gps": 5}, {"shortName": "GW1-v2", "gps": 5}]}
    assert GWOSC(Session(Response(body=listing)), interval=0).events()[0]["version_id"] == "GW1-v2"
    with pytest.raises(ArchiveError):
        GWOSC(Session(Response(body={"oops": 1})), interval=0).events()


def test_truncated_download_leaves_no_file(tmp_path):
    client = GWOSC(Session(Response(content=b"abc", headers={"Content-Length": "10"})), interval=0)
    with pytest.raises(NetworkError):
        client.download("u", tmp_path / "f.hdf5", 100)
    # v0.2 keeps the partial bytes for resuming; what must never exist is the finished file
    assert [p.name for p in tmp_path.iterdir()] == ["f.hdf5.part"]


def test_network_failure_retries_then_fails_permanently(engine):
    engine.db.enqueue("scan", {"slot": 1}, 100)
    engine.run_task(engine.db.claim())
    assert engine.db.one("SELECT state FROM tasks")["state"] == "QUEUED"
    engine.run_task(engine.db.claim())
    assert engine.db.one("SELECT state FROM tasks")["state"] == "FAILED"
    assert engine.db.one("SELECT count(*) n FROM datasets")["n"] == 0


def test_crash_recovery(tmp_path):
    db = Database(tmp_path / "a.db")
    assert db.enqueue("theory", {"a": 1}, 1) and not db.enqueue("theory", {"a": 1}, 1)
    db.claim()
    eid = db.start_experiment("theory", "o", {}, {})
    db.close()
    db = Database(tmp_path / "a.db")
    assert db.recover() == 1
    assert db.experiment(eid)["state"] == "FAILED" and db.claim()["attempts"] == 2


def test_single_instance_lock(tmp_path):
    a, b = scheduler.Lock(tmp_path / "l"), scheduler.Lock(tmp_path / "l")
    assert a.acquire() and not b.acquire()
    a.release()
    assert b.acquire()
    b.release()


def test_scheduler_runs_and_records(engine, monkeypatch):
    monkeypatch.setattr(scheduler, "THEORY_PLAN", (("reissner-nordstrom", [0.5]),))
    engine.cfg.pause_seconds = 0
    scheduler.run(engine, once=True)
    assert engine.db.one("SELECT state FROM experiments")["state"] == "SUCCESS"


def test_hypothesis_versions_are_immutable(tmp_path):
    db = Database(tmp_path / "a.db")
    hid = hypotheses.propose(db, "theory", "s", BODY)
    assert hypotheses.propose(db, "theory", "s", BODY) == hid
    hypotheses.revise(db, hid, "REJECTED", "contradicted")
    assert [v["status"] for v in hypotheses.history(db, hid)["versions"]] == ["PROPOSED", "REJECTED"]
    for sql in ("UPDATE hypothesis_versions SET status='PROPOSED'", "DELETE FROM hypothesis_versions"):
        with pytest.raises(sqlite3.DatabaseError):
            db.run(sql)


# ---- anti-fabrication ------------------------------------------------------

def test_failed_calculation_stays_failed(engine):
    eid = engine.theory("bardeen", [50.0])  # no horizon: outside validity range
    e = engine.db.experiment(eid)
    assert e["state"] == "FAILED" and e["results"] is None and "validity" in e["errors"]
    with pytest.raises(sqlite3.DatabaseError):
        engine.db.run("UPDATE experiments SET state='SUCCESS' WHERE id=?", eid)
    text = reports.render(engine.db, eid, engine.cfg.report_dir).read_text(encoding="utf-8")
    assert "No results were produced" in text and "shadow_b" not in text


def test_no_substitution_for_non_finite_values(engine):
    eid = engine._experiment("theory", "o", {}, lambda _: ("SUCCESS", "x", {"v": float("nan")}))
    assert engine.db.experiment(eid)["state"] == "FAILED"


def test_missing_data_produces_nothing(engine):
    with pytest.raises(DataError):
        engine.analyse("GW999999")
    assert engine.db.one("SELECT count(*) n FROM experiments")["n"] == 0


def test_noise_is_reported_as_no_anomaly_and_cannot_be_validated(engine, noise_dir):
    engine.import_directory(noise_dir, "simulated")
    event = engine.db.one("SELECT event FROM datasets")["event"]
    eid = engine.analyse(event)
    assert engine.db.experiment(eid)["state"] == "NO_ANOMALY"
    with pytest.raises(ValueError):
        engine.validate(eid)


def test_failed_validation_never_validates_and_passed_known_event_is_a_reproduction(engine, real_dir, monkeypatch):
    engine.import_directory(real_dir, "test fixture")
    parent = engine.analyse("GW150914")
    assert engine.db.experiment(parent)["state"] == "CANDIDATE"
    from aether.validation import validation
    monkeypatch.setattr(validation, "validate_candidate", lambda *a: [{"name": "forced", "passed": False, "detail": {}}])
    assert engine.db.experiment(engine.validate(parent))["state"] == "CANDIDATE"
    monkeypatch.undo()
    done = engine.db.experiment(engine.validate(parent))
    assert done["state"] == "VALIDATED_CANDIDATE" and done["conclusion"] == "Known behaviour reproduced"


def test_inconclusive_requires_results_and_is_preserved(engine):
    eid = engine._experiment("theory", "o", {}, lambda _: ("INCONCLUSIVE", "Inconclusive result", {}))
    assert engine.db.experiment(eid)["state"] == "INCONCLUSIVE"


def test_literature_is_never_invented(tmp_path):
    down = literature.search("x", Session())
    assert down["records"] == [] and "unavailable" in down["summary"]
    empty = literature.search("x", Session(Response(text='<feed xmlns="http://www.w3.org/2005/Atom"/>'),
                                           Response(body={"message": {"items": []}})))
    assert empty["records"] == [] and "no matching reference found in the sources searched" in empty["summary"]


def test_missing_quality_flags_are_inconclusive(engine, tmp_path):
    d = tmp_path / "noflags"
    d.mkdir()
    write_noise(d / "H-H1_SIM-32.hdf5", "H1", 3, flags=False)
    write_noise(d / "L-L1_SIM-32.hdf5", "L1", 4, flags=False)
    engine.import_directory(d, "simulated")
    eid = engine.analyse("segment-1000000000")
    assert engine.db.experiment(eid)["state"] == "INCONCLUSIVE"
