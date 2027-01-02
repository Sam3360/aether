"""Reports are rendered only from the stored experiment record."""
from __future__ import annotations

import json
from pathlib import Path

from ..storage.db import Database, now

CONCLUSIONS = ("Known behaviour reproduced", "No significant anomaly identified",
               "Interesting but unvalidated observation", "Candidate anomaly requiring further investigation",
               "Hypothesis rejected", "Inconclusive result", "Execution failed", "Execution interrupted")

LIMITS = {
    "analysis": "Non-spinning IMRPhenomA-style bank, 14-100 Msun; H1 and L1 only; 32 s segments. Time slides within one "
                "segment cannot resolve false-alarm probabilities below about 1/240, so this is screening, not a "
                "detection significance. PSD assumed stationary within the segment; calibration uncertainty ignored. "
                "A statistically unusual result is not by itself astrophysically meaningful.",
    "validation": "All checks reuse the same two detectors and whitening. Excess power is template-free but not an "
                  "independent observation. Noise controls are simulated Gaussian noise and do not contain glitches.",
    "spin": "TaylorF2 inspiral with equal aligned spins and leading spin-orbit term; no merger or ringdown, no "
            "precession; total mass up to 35 Msun. Run after seeing the failed reproduction, so not blind.",
    "sensitivity": "Same data and template; only the frequency band changes.",
    "followup": "Diagnostic run made after seeing the first result; it does not replace the failed reproduction.",
    "residual": "Same data as the parent analysis, so not an independent observation.",
    "convergence": "Numerical accuracy only; says nothing about whether a model describes nature.",
    "theory": "Static, spherically symmetric test-field calculations; results do not test any model against data.",
}


def _block(value: object) -> str:
    return "```json\n" + json.dumps(value, indent=2) + "\n```"


def render(db: Database, eid: str, out_dir: Path) -> Path:
    e = db.experiment(eid)
    if not e:
        raise KeyError(f"no experiment {eid}")
    res = e["results"]
    lines = [f"# Experiment {eid}", "",
             f"**State:** {e['state']}  ", f"**Conclusion:** {e['conclusion'] or 'not finished'}", "",
             "## Experiment information", "",
             f"- Programme: {e['kind']}", f"- Started: {e['started_at']}", f"- Finished: {e['finished_at']}"]
    for d in e["datasets"]:
        origin = "downloaded from GWOSC" if d["verified_origin"] else "NOT verified against GWOSC"
        lines.append(f"- Dataset {d['id']} {d['event']} {d['detector']}: `{Path(d['path']).name}`, "
                     f"SHA-256 `{d['sha256']}`, source: {d['source']} ({origin}), retrieved {d['retrieved_at']}")
    lines += ["", "## Methodology", "", e["objective"], "", "Configuration:", "", _block(e["config"]), "",
              "Environment:", "", _block(e["environment"]), "", f"Assumptions and limitations: {LIMITS.get(e['kind'], '')}",
              "", "## Results", ""]
    if res is None:
        lines.append(f"No results were produced.\n\nError:\n\n```\n{e['errors']}\n```")
    else:
        lines.append(_block({k: v for k, v in res.items() if k not in ("plots",)}))
        lines += [f"\n![{Path(p).stem}]({p})" for p in res.get("plots", [])]
    lines += ["", "## Validation", ""]
    if e["validations"]:
        for v in e["validations"]:
            lines.append(f"- {'PASS' if v['passed'] else 'FAIL'}: {v['name']}")
    else:
        lines.append("No validation was run within this experiment.")
    lines += ["", "## Remaining uncertainties", "", LIMITS.get(e["kind"], ""), ""]
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{eid}.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    db.run("INSERT OR REPLACE INTO reports VALUES(?,?,?)", eid, str(path), now())
    return path
