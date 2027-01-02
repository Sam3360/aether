"""Plain-text rendering of API records. Missing values are shown as unavailable."""
from __future__ import annotations

import json

NA = "unavailable"


def val(x: object, fmt: str = "{}") -> str:
    return NA if x is None or x == "" else fmt.format(x)


def experiment(e: dict) -> str:
    out = [f"{e['id']}   {e['kind']}   {e['state']}", f"Conclusion: {val(e['conclusion'])}",
           f"Started: {val(e['started_at'])}     Finished: {val(e['finished_at'])}", "", "Objective", f"  {e['objective']}"]
    checks = e.get("validations") or []
    children = e.get("children") or []
    out += ["", "Validation"]
    out += [f"  {'PASS' if c['passed'] else 'FAIL'}  {c['name']}" for c in checks]
    out += [f"  {c['id']}: {c['state']}" for c in children]
    if not checks and not children:
        out.append("  none recorded")
    if e.get("errors"):
        out += ["", "Error", e["errors"]]
    if e.get("diagnostics"):
        out += ["", "Likely cause (WhyFail; an aid, not a scientific check)", *e["diagnostics"]]
    out += ["", "Datasets"]
    out += [f"  {d['event']} {d['detector']}  sha256 {d['sha256'][:16]}…  "
            f"{'from GWOSC' if d['verified_origin'] else 'origin NOT verified'}: {d['source']}"
            for d in e.get("datasets", [])] or ["  none"]
    out += ["", "Parameters", json.dumps(e["config"], indent=2), "", "Results",
            json.dumps(e["results"], indent=2) if e["results"] else "  none recorded"]
    return "\n".join(out)


def candidate(e: dict) -> str:
    res = e.get("results") or {}
    m = res.get("matched_filter")
    if not m:
        return "No signal results recorded for this experiment."
    ref = e.get("reference")
    out = [f"{e['id']}: {e['state']}", "",
           f"Network statistic {m['statistic']:.2f}   {m.get('detectors', 'H1,L1')}: {m['snr_h']:.2f}, {m['snr_l']:.2f}",
           f"Time-slide false-alarm probability {m['false_alarm_probability']:.4f} "
           f"({m['louder_slides']} of {m['slides']} slides louder)",
           f"Best template masses {m['m1']:.1f} + {m['m2']:.1f} solar (detector frame)"
           + (f", chi {m['chi']:+.2f} (inspiral-only aligned-spin model)" if m.get("chi") is not None else "")]
    if res.get("excess_power"):
        out.append(f"Template-free excess power FAP {res['excess_power']['false_alarm_probability']:.4f}")
        out.append(f"Residual correlation p-value {res['residual']['p_value']:.3f}")
    if res.get("trigger_gps"):
        out += [f"Trigger GPS time {res['trigger_gps']:.3f}", "", "Reference comparison",
                (f"  {ref['name']} at GPS {ref['gps']:.2f}; offset {ref['offset_s']:+.3f} s\n  source: {ref['source']}")
                if ref else "  no matching reference found in the sources searched"]
    params = res.get("parameters")
    if params and params.get("comparison"):
        out += ["", "Parameters: AETHER grid estimate (indicative) vs published"]
        for row in params["comparison"]:
            ours = row["aether_90"]
            mine = (f"{ours['median']:.2f} [{ours['low_90']:.2f}, {ours['high_90']:.2f}]" if ours else NA)
            theirs = f"{row['published']:.2f}" + (f" [{row['published_low']:.2f}, {row['published_high']:.2f}]"
                                                   if row["published_low"] is not None else "")
            out.append(f"  {row['parameter']}: {mine}  |  published {theirs}")
    if res.get("third_detector"):
        out += ["", "Third detector: " + ", ".join(f"{k} = {v}" for k, v in res["third_detector"].items())]
    if res.get("data_quality"):
        out += ["", "Detector quality"]
        for det, q in res["data_quality"].items():
            out.append(f"  {det}: quality flags pass = {val(q['dq_pass'])}, hardware injection = "
                       f"{val(q['hardware_injection'])}")
        out += ["", "Noise statistics"]
        for det, n in res["noise"].items():
            out.append(f"  {det}: excess kurtosis {n['excess_kurtosis']:.3f}, RMS variation {n['rms_variation']:.3f}")
    out.append("\nA statistical candidate is not proof of an astrophysical or new physical effect.")
    return "\n".join(out)


def hypothesis(h: dict) -> str:
    latest = h["versions"][-1]
    b = latest["body"]
    out = [f"{h['id']}   {h['programme']}   version {latest['version']}   {latest['status']}", "", b["description"], "",
           f"Formulation: {val(b.get('formulation'))}", f"Prediction: {val(b.get('prediction'))}",
           f"Would count against it: {val(b.get('falsification'))}",
           f"Validation plan: {val(b.get('validation_plan'))}",
           "Alternative explanations: " + "; ".join(b.get("explanations", [])),
           f"Counterarguments: {val(b.get('counterarguments'))}", f"Confidence note: {val(b.get('confidence'))}", ""]
    for title, flag in (("Supporting evidence", 1), ("Evidence against or not supporting", 0), ("Neutral evidence", None)):
        out.append(title)
        out += [f"  {e['experiment_id']} (v{e['version']}): {e['note']}"
                for e in h["evidence"] if e["supports"] == flag] or ["  none"]
    out += ["", "History"] + [f"  v{v['version']} {v['status']} ({v['created_at']}): {v['reason']}" for v in h["versions"]]
    out += ["", "Related literature (keyword matches, not assessed)"]
    out += [f"  {x['title']}  [{x['source']}] {x['identifier']}" for x in h["literature"]] or ["  none stored"]
    return "\n".join(out)
