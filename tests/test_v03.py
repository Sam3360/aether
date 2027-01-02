"""v0.3: the reported Windows symptoms, network failure types, spin model and new experiments."""
import json
import time

import numpy as np
import pytest
import requests
from conftest import FIX, Response, Session

from aether.core import queue, scheduler
from aether.data import netcheck
from aether.data.gwosc import (GWOSC, ConnectTimeout, HTTPStatusError, InvalidResponse, ReadTimeout, ServerError,
                               Unreachable)
from aether.observation import parameters
from aether.observation.waveforms import taylorf2_aligned
from aether.research import planner


def test_import_does_not_claim_to_queue_completed_work(engine, real_dir, monkeypatch):
    monkeypatch.setattr(scheduler, "THEORY_PLAN", ())
    engine.cfg.pause_seconds = 0
    assert engine.import_directory(real_dir, "fx") == {"GW150914": "queued"}
    assert engine.import_directory(real_dir, "fx") == {"GW150914": "pending"}
    first = scheduler.run(engine, once=True)
    assert first.processed >= 2 and first.succeeded >= 2
    assert engine.import_directory(real_dir, "fx") == {"GW150914": "done"}
    second = scheduler.run(engine, once=True)
    assert second.processed == 0 and "queue history" in str(second) and "waiting to retry" in str(second)
    assert engine.import_directory(real_dir, "fx", rerun=True) == {"GW150914": "queued"}


def test_failed_and_retrying_tasks_are_explained_and_retryable(engine):
    engine.db.enqueue("theory", {"model": "nope", "values": [1]}, 1)
    engine.run_task(engine.db.claim())
    engine.db.enqueue("scan", {"slot": 1}, 100)
    task = engine.db.claim()
    engine.cfg.retry_base_seconds = 600
    engine.run_task(task)
    why = {t["kind"]: t["why"] for t in queue.describe(engine.db, engine_running=True)}
    assert "aether retry" in why["theory"] and "waiting to retry" in why["scan"]
    assert queue.retry(engine.db) == 1


def test_second_engine_is_refused_with_the_holder(engine):
    engine.cfg.data.mkdir(parents=True, exist_ok=True)
    (engine.cfg.data / "engine.json").write_text(json.dumps({"pid": 4242, "started": "t"}))
    lock = scheduler.Lock(engine.cfg.data / "engine.lock")
    assert lock.acquire()
    try:
        with pytest.raises(RuntimeError, match="PID 4242"):
            scheduler.run(engine, once=True)
    finally:
        lock.release()


def test_stale_engine_file_does_not_block_start(engine, monkeypatch):
    monkeypatch.setattr(scheduler, "THEORY_PLAN", ())
    (engine.cfg.data / "engine.json").write_text("{not json")
    engine.client.session = Session(Response(body={"next": None, "results": []}))
    assert scheduler.run(engine, once=True).failed == 0


@pytest.mark.parametrize("raised,expected", [
    (requests.exceptions.ConnectTimeout, ConnectTimeout), (requests.exceptions.ReadTimeout, ReadTimeout),
    (requests.exceptions.ConnectionError, Unreachable)])
def test_network_failures_are_distinguished(raised, expected):
    class Fails:
        def get(self, *a, **k):
            raise raised("x")

    with pytest.raises(expected):
        GWOSC(Fails(), interval=0).events()


def test_retries_back_off_and_honour_retry_after():
    waits = []
    good = Response(body={"next": None, "results": [{"shortName": "GW1-v1", "gps": 1}]})
    session = Session(Response(status=429, headers={"Retry-After": "7"}), Response(status=503), good)
    client = GWOSC(session, interval=0, retries=3, backoff=2, sleep=waits.append)
    assert client.events()[0]["name"] == "GW1"
    backoffs = [w for w in waits if w > 0]
    assert backoffs[0] == 7 and 2 <= backoffs[1] <= 6


def test_client_errors_are_not_retried_and_bad_json_is_named():
    session = Session(Response(status=404), Response(status=200))
    with pytest.raises(HTTPStatusError):
        GWOSC(session, interval=0, retries=3, sleep=lambda _: None).events()
    assert len(session.responses) == 1
    with pytest.raises(InvalidResponse):
        GWOSC(Session(Response()), interval=0).events()
    with pytest.raises(ServerError):
        GWOSC(Session(Response(status=500)), interval=0).events()


def test_pagination_and_find_keep_uncertainties():
    q = [{"name": "chi_eff", "best": 0.1, "upper_error": 0.2, "lower_error": -0.1}]
    pages = Session(Response(body={"next": "p2", "results": []}),
                    Response(body={"next": None, "results": [{"shortName": "GW150914-v3", "name": "GW150914",
                                                              "gps": 1, "default_parameters": q}]}))
    found = GWOSC(pages, interval=0).find("GW150914")
    assert found["params"]["chi_eff"] == {"best": 0.1, "upper": 0.2, "lower": -0.1}


def test_netcheck_names_the_failing_stage():
    def no_dns(*_):
        raise OSError("no such host")

    assert {r["stage"] for r in netcheck.check(resolve=no_dns)} == {"dns"}
    rows = netcheck.check(session=Session(Response()), resolve=lambda *_: None)
    assert rows[0]["ok"] and "Unreachable" in rows[1]["detail"]


def test_spin_changes_phase_and_stops_at_isco():
    f = np.linspace(30, 500, 2000)
    a, b = taylorf2_aligned(f, 14, 8, 0.0), taylorf2_aligned(f, 14, 8, 0.4)
    assert not np.allclose(a, b) and np.all(b[f > 4397 / 22 + 1] == 0)
    with pytest.raises(ValueError):
        taylorf2_aligned(f, 14, 8, 1.5)


def test_parameter_comparison_converts_frames_and_says_what_is_not_modelled():
    interval = {"median": 9.7, "low_90": 9.6, "high_90": 9.8}
    summary = {"best": {"chirp_mass": 9.7, "mass_ratio": 0.5, "chi_eff": None}, "chirp_mass_detector": interval,
               "mass_ratio": interval}
    rows = parameters.compare(summary, {"redshift": 0.09, "chirp_mass_source": {"best": 8.9, "upper": .3, "lower": -.3},
                                        "chi_eff": {"best": .18, "upper": .2, "lower": -.12}})
    assert rows[0]["published"] == pytest.approx(8.9 * 1.09) and rows[0]["intervals_overlap"]
    assert rows[1]["intervals_overlap"] is None and "not modelled" in rows[1]["note"]


GW151226 = FIX / "H-H1_LOSC_4_V2-1135136334-32.hdf5"


def test_gw151226_chain_spacing_contradicted_then_spin_supported(engine):
    engine.import_directory(FIX, "test fixture")
    parent = engine.analyse("GW151226")
    rep = engine.db.experiment(parent)["results"]["reproduction"]
    assert not rep["reproduced"]
    assert not [p for p in planner.proposals(engine.db) if p[0] == "spin"]  # not before spacing is ruled out
    engine.followup(parent)
    assert [p for p in planner.proposals(engine.db) if p[0] == "spin"]
    spin = engine.db.experiment(engine.spin_followup(parent))
    result = spin["results"]["spin"]
    assert result["supported"] and result["statistic"] > rep["measured_snr"] * 1.3
    assert not engine.db.experiment(parent)["results"]["reproduction"]["reproduced"]  # original failure stands


def test_sensitivity_experiment_records_every_band(engine, real_dir):
    engine.import_directory(real_dir, "fx")
    parent = engine.analyse("GW150914")
    e = engine.db.experiment(engine.sensitivity(parent))
    assert e["state"] in ("SUCCESS", "INCONCLUSIVE") and len(e["results"]["bands"]) == 4


def test_grid_intervals_never_claim_zero_uncertainty(engine, real_dir):
    engine.import_directory(real_dir, "fx")
    p = engine.db.experiment(engine.analyse("GW150914"))["results"]["parameters"]
    for key in ("chirp_mass_detector", "mass_ratio"):
        assert p[key]["high_90"] > p[key]["low_90"]


def _page(results):
    return Response(body={"next": None, "results": results})


def test_strain_files_come_from_an_earlier_version_when_the_newest_has_none():
    real = json.loads((FIX / "gwosc_strain_files_GW150914_v2.json").read_text())["results"]
    listing = [{"name": "GW150914", "shortName": f"GW150914-v{n}"} for n in (1, 2, 4)]
    session = Session(_page([]), _page(listing), Response(status=404), _page(real))  # v4 empty, v3 missing here
    used, files = GWOSC(session, interval=0).usable_strain_files("GW150914", "GW150914-v4")
    assert used == "GW150914-v2" and set(files) == {"H1", "L1"}
    assert all(u.endswith("_4_V2-1126259446-32.hdf5") for u in files.values())


def test_no_usable_version_is_a_clear_error():
    session = Session(_page([]), _page([]))
    with pytest.raises(Exception, match="tried GW9-v1"):
        GWOSC(session, interval=0).usable_strain_files("GW9", "GW9-v1")


def test_download_falls_back_and_registers_the_files(engine, monkeypatch):
    monkeypatch.setattr(engine.client, "strain_files", lambda vid: {} if vid.endswith("v4") else {
        d: f"https://x/{d[0]}-{d}_LOSC_4_V2-1126259446-32.hdf5" for d in ("H1", "L1")})
    monkeypatch.setattr(engine.client, "_pages", lambda *a, **k: [])

    def fetch(url, dest, limit, progress=None):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((FIX / url.rsplit("/", 1)[1]).read_bytes())
        return dest

    monkeypatch.setattr(engine.client, "download", fetch)
    engine.download("GW150914", "GW150914-v4")
    assert engine.db.one("SELECT count(*) n FROM datasets")["n"] == 2
    assert "GW150914-v3" in engine.db.one("SELECT message FROM logs WHERE message LIKE '%no 32 s files%'")["message"]


def test_ctrl_c_exits_without_a_traceback(tmp_path, monkeypatch, capsys):
    from aether.cli.main import main
    from aether.data import netcheck as module
    assert main(["--home", str(tmp_path), "init"]) == 0

    def interrupted(*a, **k):
        raise KeyboardInterrupt

    monkeypatch.setattr(module, "check", interrupted)
    assert main(["--home", str(tmp_path), "netcheck"]) == 130
    assert "interrupted" in capsys.readouterr().err
