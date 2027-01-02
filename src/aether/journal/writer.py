"""Notes and summaries. Every sentence is assembled from database rows by fixed rules (no language model).

Entries are never edited: a changed summary is appended as a new revision.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

from ..integrations import redact
from ..storage.db import Database, now


def _add(db: Database, kind: str, ref: str, body: str, record: dict) -> int | None:
    rec = json.dumps(record, sort_keys=True, default=str)
    last = db.one("SELECT revision,record FROM notes WHERE kind=? AND ref=? ORDER BY revision DESC LIMIT 1", kind, ref)
    if last and last["record"] == rec:
        return None
    rev = (last["revision"] if last else 0) + 1
    db.run("INSERT INTO notes(kind,ref,revision,created_at,body,record) VALUES(?,?,?,?,?,?)",
           kind, ref, rev, now(), redact(body), rec)
    return rev


def _lines(items: list[str], empty: str = "Nothing recorded.") -> str:
    return "\n".join(f"- {i}" for i in items) if items else empty


def findings(e: dict) -> dict[str, list[str]]:
    """Rule-based reading of one experiment record."""
    res, state = e.get("results") or {}, e["state"]
    observed, learned, surprised, failed, uncertain, nxt = [], [], [], [], [], []
    m = res.get("matched_filter")
    if m:
        observed.append(f"network statistic {m['statistic']:.2f}, time-slide FAP {m['false_alarm_probability']:.4f}")
        observed.append(f"residual correlation p = {res['residual']['p_value']:.3f}")
        if res["residual"]["p_value"] <= 0.05:
            surprised.append("template-subtracted data shows some H1-L1 correlation (p <= 0.05)")
        uncertain.append("time slides within one 32 s segment cannot establish detection significance")
    rep = res.get("reproduction")
    if rep:
        observed.append(f"published comparison: statistic {rep['measured_snr']:.2f} vs {rep['published_snr']}, "
                        f"time offset {rep['time_offset_s']:+.3f} s")
        if rep["reproduced"]:
            learned.append("the published event was reproduced within the preregistered tolerances")
        else:
            failed.append("FAILED REPRODUCTION: " + "; ".join(rep["differences"]))
            surprised.append("the result disagrees with the published reference")
            nxt.append("test whether a finer template bank explains the difference")
    if res.get("refined"):
        r = res["refined"]
        observed.append(f"refined bank statistic {r['statistic']:.2f} (before {r['before']:.2f}, published {r['published']})")
        (learned if r["supported"] else failed).append(
            "bank spacing explains the deficit" if r["supported"] else
            "a finer non-spinning bank does not close the gap; the waveform model is a plausible cause, untested")
    for name, ok in (res.get("checks") or {}).items() if isinstance(res.get("checks"), dict) else []:
        if not ok:
            failed.append(f"validation check failed: {name}")
    if isinstance(res.get("checks"), list):
        bad = [c["name"] for c in res["checks"] if not c["passed"]]
        observed.append(f"{len(res['checks']) - len(bad)} of {len(res['checks'])} reference checks passed")
        failed += [f"reference check failed: {n}" for n in bad]
    if res.get("spin"):
        r = res["spin"]
        observed.append(f"spin-aware statistic {r['statistic']:.2f} (before {r['before']:.2f}, published "
                        f"{r['published']}), chi = {r['chi']}")
        if r["supported"]:
            learned.append("waveform mismatch reduced by aligned-spin templates accounts for most of the deficit")
            uncertain.append("the test changes waveform family and was not blind")
            nxt.append("repeat with a full spinning inspiral-merger-ringdown model")
        else:
            failed.append("the aligned-spin inspiral model did not close the gap")
    for row in (res.get("parameters") or {}).get("comparison", []):
        if row["intervals_overlap"] is False:
            surprised.append(f"{row['parameter']} interval does not overlap the published interval")
    if res.get("bands"):
        observed += [f"band {b['band_hz']}: statistic {b['statistic']:.2f}" for b in res["bands"]]
        (learned if res["robust"] else uncertain).append(
            "the statistic is stable under band changes" if res["robust"] else "the statistic depends on the band")
    if res.get("windows"):
        observed += [f"window {w['window_s']} s: p = {w['p_value']:.3f}" for w in res["windows"]]
    if "converges" in res:
        observed.append(f"deflection errors by tolerance: {[format(x['error'], '.1e') for x in res['rows']]}")
        (learned if res["converges"] else surprised).append(
            "the integrator converges" if res["converges"] else "numerical anomaly: no convergence")
    if state == "FAILED":
        failed.append((e.get("errors") or "unknown error").strip().splitlines()[-1][:300])
    if state == "CANDIDATE":
        uncertain.append("candidate is not validated")
    return {"observed": observed, "learned": learned, "surprised": surprised, "did_not_work": failed,
            "uncertain": uncertain, "next": nxt}


def experiment_note(db: Database, eid: str, report_text: str) -> str:
    e = db.experiment(eid)
    f = findings(e)
    hyps = db.all("SELECT h.hypothesis_id id,h.note FROM evidence h WHERE h.experiment_id=?", eid)
    titles = (("observed", "What was observed"), ("learned", "What was learned"), ("surprised", "What was surprising"),
              ("did_not_work", "What did not work"), ("uncertain", "What remains uncertain"), ("next", "Next"))
    took = None
    if e["finished_at"]:
        took = (datetime.fromisoformat(e["finished_at"]) - datetime.fromisoformat(e["started_at"])).total_seconds()
    body = [f"# Notebook {eid}: {e['state']}", "", "## What was investigated", e["objective"], "",
            f"Execution time: {'unfinished' if took is None else f'{took:.0f} s'}. Random seed: "
            f"{e['config'].get('seed', 'none (deterministic)')}.", "",
            "## Hypotheses tested", _lines([f"{h['id']}: {h['note']}" for h in hyps], "None linked.")]
    for key, title in titles:
        body += ["", f"## {title}", _lines(f[key])]
    body += ["", "## Full record", "", report_text]
    _add(db, "experiment", eid, "\n".join(body), {"state": e["state"], **f})
    return f"{eid} {e['state']}. " + " ".join((f["learned"] + f["did_not_work"] + f["observed"])[:3])


def period_bounds(kind: str, period: str) -> tuple[str, str]:
    if kind == "daily":
        start = date.fromisoformat(period)
        return start.isoformat(), (start + timedelta(days=1)).isoformat()
    year, week = period.split("-W")
    start = date.fromisocalendar(int(year), int(week), 1)
    return start.isoformat(), (start + timedelta(days=7)).isoformat()


def summary(db: Database, kind: str, period: str, next_plan: list[str]) -> int | None:
    """Daily or weekly log. Returns the new revision, or None when nothing changed."""
    a, b = period_bounds(kind, period)
    exps = db.all("SELECT id,kind,state,conclusion FROM experiments WHERE started_at>=? AND started_at<? ORDER BY started_at,rowid", a, b)
    sections = {
        "Sessions": [f"{s['id']} {s['started_at']} to {s['ended_at'] or 'running'} ({s['end_reason'] or 'open'})" for s in
                     db.all("SELECT * FROM sessions WHERE started_at<? AND ifnull(ended_at,'9999')>=?", b, a)],
        "Experiments attempted": [f"{x['id']} {x['kind']}: {x['state']} - {x['conclusion'] or 'unfinished'}" for x in exps],
        "Datasets registered": [f"{d['event']} {d['detector']} from {d['source']}" for d in
                                db.all("SELECT * FROM datasets WHERE retrieved_at>=? AND retrieved_at<?", a, b)],
        "Hypothesis changes": [f"{h['hypothesis_id']} v{h['version']} {h['status']}: {h['reason']}" for h in
                               db.all("SELECT * FROM hypothesis_versions WHERE created_at>=? AND created_at<?", a, b)],
        "Validation outcomes": [f"{v['experiment_id']} {'PASS' if v['passed'] else 'FAIL'}: {v['name']}" for v in
                                db.all("SELECT * FROM validations WHERE created_at>=? AND created_at<?", a, b)],
        "Research decisions": [f"{d['at']} {d['kind']}: {d['reason']}" for d in
                               db.all("SELECT * FROM decisions WHERE at>=? AND at<?", a, b)],
        "Errors": [f"{r['created_at']} {r['message'][:300]}" for r in
                   db.all("SELECT * FROM logs WHERE level!='INFO' AND created_at>=? AND created_at<?", a, b)][-40:],
        "Next planned investigations": next_plan,
    }
    body = [f"# {kind.capitalize()} research summary {period}", "",
            f"{len(exps)} experiments; {sum(x['state'] == 'FAILED' for x in exps)} failed. "
            "No entry here is a claim of discovery."]
    for title, items in sections.items():
        body += ["", f"## {title}", _lines(items)]
    return _add(db, kind, period, "\n".join(body), sections)


def registers(db: Database, day: str) -> None:
    """Hypothesis progress and dataset summaries."""
    hyps = []
    for h in db.all("SELECT * FROM hypotheses ORDER BY created_at"):
        v = db.one("SELECT * FROM hypothesis_versions WHERE hypothesis_id=? ORDER BY version DESC", h["id"])
        body = json.loads(v["body"])
        ev = db.all("SELECT experiment_id,supports,note FROM evidence WHERE hypothesis_id=?", h["id"])
        hyps.append(f"{h['id']} [{v['status']}] {body['description']}\n  why: {body.get('observations')}\n  "
                    + ("\n  ".join(f"{ {1: 'for', 0: 'against', None: 'neutral'}[x['supports']]}: "
                                   f"{x['experiment_id']} {x['note']}" for x in ev) or "no evidence yet")
                    + f"\n  suggested next: {body.get('next_experiment', 'none recorded')}")
    _add(db, "hypotheses", day, f"# Hypothesis progress {day}\n\n" + _lines(hyps), {"hypotheses": hyps})
    data = [f"{d['event']} {d['detector']} sha256 {d['sha256'][:16]} "
            f"{'GWOSC' if d['verified_origin'] else 'origin unverified'}: {d['source']}"
            for d in db.all("SELECT * FROM datasets ORDER BY event,detector")]
    _add(db, "datasets", day, f"# Datasets {day}\n\n" + _lines(data), {"datasets": data})


def export(db: Database, folder: Path) -> int:
    """Write every revision to its own Markdown file; existing files are left untouched."""
    written = 0
    for n in db.all("SELECT kind,ref,revision,body FROM notes ORDER BY id"):
        path = folder / n["kind"] / f"{n['ref']}.r{n['revision']}.md"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(n["body"] + "\n", encoding="utf-8")
            written += 1
    return written
