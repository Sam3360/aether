"""Decides what to investigate next by fixed, recorded rules. It proposes; the engine executes.

Each proposal is queued at most once (task hash), so the planner runs out of work and the engine sleeps
until new data arrives. That is intended.
"""
from __future__ import annotations

import json
import time

from .. import __version__
from ..storage.db import Database, config_hash, now

THEORY_GRID = (("schwarzschild-de-sitter", [0.0001, 0.0003, 0.0005]), ("reissner-nordstrom", [0.1, 0.4, 0.7, 0.95]),
               ("bardeen", [0.1, 0.3, 0.5, 0.75]))
CONVERGENCE = (("schwarzschild", 0.0), ("reissner-nordstrom", 0.7), ("bardeen", 0.5))
EXPERIMENT_KINDS = ("analyse", "validate", "followup", "spin", "sensitivity", "residual", "theory", "convergence")


def proposals(db: Database, literature_retry_hours: float = 24) -> list[tuple[str, dict, int, str]]:
    out: list[tuple[str, dict, int, str]] = []
    done = {str(json.loads(r["config"]).get("parent")) + ":" + r["kind"] for r in
            db.all("SELECT kind,config FROM experiments WHERE kind IN ('validation','followup','residual','spin','sensitivity') "
                   "AND state!='FAILED'")}
    events: dict[str, dict] = {}
    for d in db.all("SELECT * FROM datasets ORDER BY rowid"):
        events.setdefault(d["event"], {})[d["detector"]] = d["sha256"]
    for event, dets in events.items():
        pair = [dets[k] for k in ("H1", "L1", "V1") if k in dets][:2]
        if len(pair) == 2:
            out.append(("analyse", {"event": event, "software": __version__, "data": pair}, 80,
                        f"{event} has data that has not been analysed"))
    for x in db.all("SELECT id,state,results,config FROM experiments WHERE kind='analysis' AND results IS NOT NULL "
                    "ORDER BY started_at,rowid"):
        res, event = json.loads(x["results"]), json.loads(x["config"])["event"]
        if x["state"] == "CANDIDATE" and f"{x['id']}:validation" not in done:
            out.append(("validate", {"experiment": x["id"]}, 70, f"{event} candidate awaits independent validation"))
        rep = res.get("reproduction")
        if rep and not rep["reproduced"] and f"{x['id']}:followup" not in done:
            out.append(("followup", {"experiment": x["id"]}, 60,
                        f"{event} failed to reproduce; test whether template spacing is the cause"))
        # a question that the evidence raises: spacing did not explain it, so does the waveform?
        if rep and not rep["reproduced"] and f"{x['id']}:spin" not in done:
            mass = res["matched_filter"]["m1"] + res["matched_filter"]["m2"]
            spacing = db.one("SELECT results FROM experiments WHERE kind='followup' AND state='SUCCESS' AND "
                             "json_extract(config,'$.parent')=?", x["id"])
            if spacing and not json.loads(spacing["results"])["refined"]["supported"] and mass <= 35:
                out.append(("spin", {"experiment": x["id"]}, 58,
                            f"finer spacing did not explain {event}; does an aligned-spin waveform?"))
        unvalidated = db.one("SELECT 1 FROM experiments WHERE kind='validation' AND state='CANDIDATE' AND "
                             "json_extract(config,'$.parent')=?", x["id"])
        if unvalidated and f"{x['id']}:sensitivity" not in done:
            out.append(("sensitivity", {"experiment": x["id"]}, 52,
                        f"{event} did not pass validation; how much does it depend on the analysis band?"))
        if 0.01 < res["residual"]["p_value"] <= 0.05 and f"{x['id']}:residual" not in done:
            out.append(("residual", {"experiment": x["id"]}, 55,
                        f"{event} residual test was inconclusive; test other window lengths"))
    for model, values in THEORY_GRID:
        out.append(("theory", {"model": model, "values": values, "software": __version__}, 30,
                    f"parameter values of {model} not yet explored"))
    for model, param in CONVERGENCE:
        out.append(("convergence", {"model": model, "param": param, "software": __version__}, 25,
                    f"numerical stability of {model} geodesics not yet checked"))
    known = {r["config_hash"]: r for r in db.all("SELECT config_hash,state FROM tasks")}
    return sorted((p for p in out if config_hash(p[0], p[1]) not in known), key=lambda p: -p[2])


def plan(db: Database, session: str | None, memory, literature_retry_hours: float = 24) -> str | None:
    """Queue the single most valuable next step and record why."""
    cutoff = time.time() - literature_retry_hours * 3600
    for t in db.all("SELECT id,updated_at FROM tasks WHERE kind='literature' AND state='FAILED' "
                    "AND strftime('%s',updated_at) < ?", str(int(cutoff))):
        db.run("UPDATE tasks SET state='QUEUED',attempts=0,not_before=0,updated_at=? WHERE id=?", now(), t["id"])
        db.log("INFO", "retrying a literature search that failed earlier")
    for kind, payload, priority, reason in proposals(db):
        subject = payload.get("event") or payload.get("model") or payload.get("experiment", "")
        context = memory.search(str(subject), 2) if memory else []
        if context:  # shown to the reader; it does not change what is chosen or concluded
            reason += " | remembered: " + " / ".join(c["text"][:160] for c in context)
        if db.enqueue(kind, payload, priority):
            db.run("INSERT INTO decisions(session_id,at,kind,payload,reason) VALUES(?,?,?,?,?)",
                   session, now(), kind, json.dumps(payload), reason)
            return reason
    return None


def why_idle(db: Database) -> str:
    """Plain explanation for having nothing to propose."""
    events = db.one("SELECT count(DISTINCT event) n FROM datasets")["n"]
    return (f"every experiment the planner knows how to design has been queued once for the {events} registered "
            "event(s) and the theory grid. New data (scan or import), a retry of failed tasks, or new code "
            "is needed for more work.")
