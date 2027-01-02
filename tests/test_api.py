"""API, engine lifecycle and dashboard tests against real backend processes and data."""
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest
from conftest import FIX

from aether.api import server
from aether.core import scheduler
from aether.core.config import Config
from aether.dashboard.client import ApiError, Client, Offline
from aether.storage.db import Database


def init(home):
    subprocess.run([sys.executable, "-m", "aether.cli.main", "--home", str(home), "init"], check=True,
                   capture_output=True)
    return Config.load(home)


def run_server(cfg):
    srv = server.make_server(cfg, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, Client(cfg.home, srv.server_address[1])


@pytest.fixture
def api(tmp_path):
    cfg = init(tmp_path / "w")
    srv, client = run_server(cfg)
    yield cfg, client
    srv.shutdown()
    srv.server_close()
    if scheduler.is_running(cfg.home):
        (cfg.home / "data" / "stop").touch()
        wait(lambda: not scheduler.is_running(cfg.home), 60)


def wait(check, seconds=30):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(0.2)
    raise AssertionError("condition not reached")


def test_empty_database(api):
    _, c = api
    o = c.call("overview")
    assert o["experiments_completed"] == 0 and o["candidates"] == [] and o["activity"] == []
    assert c.call("experiments") == [] and c.call("hypotheses") == [] and c.call("datasets") == {}
    assert c.call("status")["engine"]["state"] == "stopped"


def test_auth_and_host_checks(api):
    _, c = api
    for headers in ({}, {"Authorization": "Bearer wrong"},
                    {"Authorization": f"Bearer {c._token()}", "Host": "evil.example"}):
        with pytest.raises(urllib.error.HTTPError) as err:
            c._open(urllib.request.Request(c.base + "status", headers=headers))
        assert err.value.code in (401, 403)


def test_offline_backend_is_reported(tmp_path):
    cfg = init(tmp_path / "w")
    server.token_for(cfg.data)
    with pytest.raises(Offline):
        Client(cfg.home, 9).call("status")


def test_commands_are_not_confirmed_when_impossible(api):
    _, c = api
    for action in ("pause", "resume", "stop"):
        with pytest.raises(ApiError, match="not running"):
            c.call(f"engine/{action}", {})
    with pytest.raises(ApiError, match="required"):
        c.call("tasks", {"kind": "analyse", "event": "GW000000"})
    with pytest.raises(ApiError, match="no experiment"):
        c.call("experiments/EXP-none")


def test_duplicates_are_refused_and_reruns_are_explicit(api):
    cfg, c = api
    body = {"kind": "theory", "model": "bardeen", "values": [0.3]}
    assert c.call("tasks", body)["queued"]
    with pytest.raises(ApiError, match="already queued"):
        c.call("tasks", body)
    db = Database(cfg.db_path)
    db.run("UPDATE tasks SET state='DONE'")
    db.close()
    assert c.call("tasks", body)["needs_rerun"]
    assert c.call("tasks", {**body, "rerun": True})["queued"]


def test_preview_is_labelled_and_invalid_input_refused(api):
    _, c = api
    d = c.call("preview", model="schwarzschild", param=0, b=4)
    assert d["recorded"] is False and d["path"]["outcome"] == "captured"
    assert c.call("preview", model="schwarzschild", param=0, b=8)["path"]["outcome"] == "escaped"
    with pytest.raises(ApiError, match="validity"):
        c.call("preview", model="bardeen", param=50, b=6)


def test_lifecycle_survives_api_restart_and_client_exit(tmp_path):
    cfg = init(tmp_path / "w")
    (cfg.home / "config.toml").write_text("literature = false\nidle_seconds = 0.5\npause_seconds = 0.1\n"
                                         "max_retries = 0\n", encoding="utf-8")
    cfg = Config.load(cfg.home)
    srv, c = run_server(cfg)
    try:
        assert c.call("engine/start", {})["message"] == "Engine started"
        with pytest.raises(ApiError, match="already running"):
            c.call("engine/start", {})
        c.call("engine/pause", {})
        wait(lambda: c.call("status")["engine"]["state"] == "paused")
        c.call("engine/resume", {})
        wait(lambda: c.call("status")["engine"]["state"] == "running")
        srv.shutdown()  # the API goes away, as if it crashed
        srv.server_close()
        assert scheduler.is_running(cfg.home)
        srv, c = run_server(cfg)
        assert c.call("status")["engine"]["state"] == "running"
        wait(lambda: any(e["state"] == "SUCCESS" for e in c.call("experiments")), 90)
        c.call("engine/stop", {})
        wait(lambda: c.call("status")["engine"]["state"] == "stopped", 90)
    finally:
        (cfg.home / "data" / "stop").touch()
        srv.shutdown()
        srv.server_close()


def test_real_data_series_missing_dataset_and_report(api):
    cfg, c = api
    shutil.copytree(FIX, cfg.home / "in", ignore=shutil.ignore_patterns("*template*", "*.json", "*.md", "*1135136334*"))
    from aether.core.engine import Engine
    db = Database(cfg.db_path)
    engine = Engine(cfg, db)
    engine.import_directory(cfg.home / "in", "test fixture")
    eid = engine.analyse("GW150914")
    d = c.call(f"experiments/{eid}/series")
    assert set(d["detectors"]) == {"H1", "L1"} and max(map(abs, d["detectors"]["H1"]["model"])) > 2
    e = c.call(f"experiments/{eid}")
    assert abs(e["reference"]["offset_s"]) < 0.05
    rep = c.call(f"reports/{eid}")
    assert eid in rep["markdown"] and rep["images"]
    assert any(x["type"] == "data registered" for x in c.call("timeline"))
    path = db.one("SELECT path FROM datasets")["path"]
    db.close()
    os.chmod(path, 0o644)
    os.remove(path)
    with pytest.raises(ApiError, match="missing"):
        c.call(f"experiments/{eid}/series")


# ---- dashboard (needs a display; skipped without one) --------------------------

@pytest.fixture
def ui(api):
    pytest.importorskip("vibe")
    import tkinter as tk
    try:
        tk.Tk().destroy()
    except tk.TclError:
        pytest.skip("no display")
    from aether.dashboard.app import PAGES, Dashboard
    cfg, client = api
    d = Dashboard(client)

    def pump(seconds=1.5):
        end = time.time() + seconds
        while time.time() < end:
            d.win.root.update()
            time.sleep(0.02)

    yield d, pump, PAGES, cfg
    d.close()


def test_dashboard_renders_empty_project_and_announces_only_confirmed_success(ui):
    d, pump, pages, _ = ui
    for page in pages:
        d.show(page)
        pump(0.5)
    d.show("Overview")
    pump()
    assert d.metrics["experiments_completed"].cget("text") == "0"
    assert str(d.controls["stop"].cget("state")) == "disabled"
    d.engine("stop")  # the backend must refuse this
    pump()
    assert d.last_notice == ("error", "the engine is not running")


def test_dashboard_shows_offline_then_recovers(ui):
    d, pump, _, cfg = ui
    good = d.client.base
    d.client.base = "http://127.0.0.1:9/api/"
    pump(3)
    assert d.badge.cget("text") == "BACKEND OFFLINE"
    assert all(str(b.cget("state")) == "disabled" for b in d.controls.values())
    d.client.base = good
    pump(3)
    assert d.badge.cget("text") == "ENGINE STOPPED"


def test_closing_the_dashboard_does_not_stop_research(ui):
    d, pump, _, cfg = ui
    pump()
    d.engine("start")
    pump(8)
    assert d.last_notice == ("success", "Engine started")
    d.close()
    assert scheduler.is_running(cfg.home)


def test_plotly_export_writes_the_supplied_data(tmp_path):
    pytest.importorskip("plotly")
    from aether.dashboard import charts
    d = {"time": [0, 1], "whitened": [1.5, -1.5], "model": [0, 0]}
    charts.plotly_html({"experiment": "EXP-x", "note": "n", "detectors": {"H1": d, "L1": d}}, tmp_path / "p.html")
    assert "EXP-x" in (tmp_path / "p.html").read_text(encoding="utf-8")


def test_tabs_pages_and_clean_close(ui):
    d, pump, pages, _ = ui
    for tabs in (d.obs_tabs, d.theory_tabs, d.report_tabs):
        for name in tabs.frames:
            tabs.show(name)
            assert tabs.notebook.tab(tabs.notebook.select(), "text") == name
    for page in pages:
        d.show(page)
        pump(0.6)
        assert d.frames[page].winfo_ismapped()
    assert not getattr(d, "last_notice", None)
    d.win.root.geometry("1100x760")
    pump(0.5)
    d.close()
    d.close()  # idempotent
    assert d.closed and d.pool._shutdown


def test_queue_endpoint_and_page(ui):
    d, pump, _, cfg = ui
    d.client.call("tasks", {"kind": "theory", "model": "bardeen", "values": [0.3]})
    d.show("Queue")
    pump(2.5)
    assert "not running" in d.tasks["1"]["why"]
    d.queue_table.tree.selection_set("1")
    pump(0.5)
    d.retry_task()  # only failed tasks can be retried
    pump(1)
    assert d.last_notice == ("error", "only a FAILED task can be retried")
    db = Database(cfg.db_path)
    db.run("UPDATE tasks SET state='FAILED',error='boom'")
    db.close()
    d.retry_task()
    pump(1.5)
    assert d.last_notice[0] == "success"
