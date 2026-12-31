"""Executes research tasks. Any exception leaves a FAILED record with its diagnostics."""
from __future__ import annotations

import json
import platform
import shutil
import tempfile
import time
import traceback
from importlib import metadata, resources
from pathlib import Path
from typing import Any

import numpy as np

from .. import __version__
from ..data import datasets, literature
from ..data.gwosc import GWOSC, ArchiveError, NetworkError
from ..observation import anomaly, signal
from ..research import hypotheses, reports
from ..research.plots import analysis_plot
from ..storage.db import Database, now
from ..theory import relativity
from ..validation import validation
from .config import Config


def plain(v: Any) -> Any:
    """Convert numpy types; non-finite numbers are an error, not silently replaced."""
    if isinstance(v, dict):
        return {str(k): plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    if isinstance(v, np.generic):
        v = v.item()
    if isinstance(v, float) and not np.isfinite(v):
        raise ArithmeticError("non-finite value in results")
    return v


def environment() -> dict:
    pkgs = {p: metadata.version(p) for p in ("numpy", "scipy", "sympy", "h5py")}
    return {"aether": __version__, "python": platform.python_version(), "os": platform.platform(), "packages": pkgs}


class Engine:
    def __init__(self, cfg: Config, db: Database, client: GWOSC | None = None):
        self.cfg, self.db = cfg, db
        self.client = client or GWOSC(interval=cfg.request_interval_seconds)
        ref = json.loads(resources.files("aether.data").joinpath("reference_events.json").read_text(encoding="utf-8"))
        for name, gps in ref["events"].items():
            db.run("INSERT OR IGNORE INTO catalogue VALUES(?,?,?,?)", name, gps, ref["source"], now())

    # ---- experiment wrapper --------------------------------------------------
    def _experiment(self, kind: str, objective: str, config: dict, body, ids: tuple[str, ...] = ()) -> str:
        eid = self.db.start_experiment(kind, objective, config, environment(), ids)
        try:
            state, conclusion, results = body(eid)
            self.db.finish_experiment(eid, state, conclusion, plain(results))
        except Exception as exc:  # recorded, never converted into a success
            self.db.finish_experiment(eid, "FAILED", "Execution failed", None, traceback.format_exc())
            self.db.log("ERROR", f"{eid} failed: {exc}")
        reports.render(self.db, eid, self.cfg.report_dir)
        return eid

    # ---- observation laboratory ----------------------------------------------
    def event_datasets(self, event: str) -> dict[str, dict]:
        rows = self.db.all("SELECT * FROM datasets WHERE event=? ORDER BY rowid", event)
        return {r["detector"]: r for r in rows}

    def _load(self, rows: list[dict]) -> list[anomaly.Filtered]:
        out = [signal.load_strain(datasets.verified_path(r), self.cfg.max_samples) for r in rows]
        a, b = out
        if a.gps_start != b.gps_start or a.fs != b.fs or len(a.data) != len(b.data):
            raise signal.DataError("H1 and L1 segments are not aligned")
        return [anomaly.Filtered(s) for s in out]

    def queue_analysis(self, event: str) -> bool:
        """Keyed on the data checksums, so genuinely new data is analysed again."""
        rows = self.event_datasets(event)
        if not {"H1", "L1"} <= rows.keys():
            return False
        return self.db.enqueue("analyse", {"event": event, "software": __version__,
                                           "data": [rows["H1"]["sha256"], rows["L1"]["sha256"]]}, 80)

    def analyse(self, event: str) -> str:
        rows = self.event_datasets(event)
        if not {"H1", "L1"} <= rows.keys():
            raise signal.DataError(f"{event}: H1 and L1 datasets are both required, have {sorted(rows) or 'none'}")
        pair = [rows["H1"], rows["L1"]]
        config = {"event": event, "bank": "24 total masses 14-100 Msun x q(1,0.6,0.35)", "band_hz": [30, 1024],
                  "psd_segment_s": 4, "slide_step_s": 0.1, "coincidence_window_s": anomaly.LAG_S,
                  "alpha": self.cfg.alpha, "sha256": [r["sha256"] for r in pair]}
        hid = hypotheses.propose(self.db, "observation", f"residual:{pair[0]['sha256'][:12]}:{pair[1]['sha256'][:12]}", {
            "description": f"{event}: strain left after removing the best compact-binary template contains "
                           "structure common to H1 and L1",
            "formulation": "max |corr(r_H(t), r_L(t+tau))| in 0.2 s at the trigger, |tau| <= 15 ms",
            "observations": "none yet; registered before the residual is computed",
            "explanations": ["detector noise", "template mismatch (spin, precession, higher modes, eccentricity)",
                             "subtraction error or calibration", "instrumental or environmental correlation"],
            "prediction": "on-source correlation exceeds off-source windows with p <= 0.01",
            "falsification": "p > 0.05 counts against the hypothesis",
            "validation_plan": "compare with off-source windows of the same data",
            "counterarguments": "a non-spinning template is expected to leave some residual",
            "confidence": "no prior evidence",
        })

        def body(eid: str):
            h, l = self._load(pair)
            c = anomaly.matched_filter_search(h, l, anomaly.template_bank())
            ep = anomaly.excess_power_search(h, l)
            res = anomaly.residual_coherence(h, l, c)
            plot = self.cfg.report_dir / f"{eid}.png"
            analysis_plot(h, l, c.merger_time, plot)
            gps = h.s.gps_start + c.merger_time
            results = {
                "matched_filter": c.to_dict(), "excess_power": ep, "residual": res, "trigger_gps": gps,
                "data_quality": {x.s.detector: {"dq_pass": x.s.dq_ok, "hardware_injection": x.s.hw_injection,
                                                "warnings": x.s.warnings} for x in (h, l)},
                "noise": {x.s.detector: signal.noise_statistics(x.white, x.fs) for x in (h, l)},
                "plots": [plot.name],
            }
            modelled = c.false_alarm_probability <= self.cfg.alpha
            unmodelled = ep["false_alarm_probability"] <= self.cfg.alpha
            if not (h.s.dq_ok and l.s.dq_ok):
                state, concl = "INCONCLUSIVE", "Inconclusive result"
            elif modelled or unmodelled:
                state, concl = "CANDIDATE", "Interesting but unvalidated observation"
            else:
                state, concl = "NO_ANOMALY", "No significant anomaly identified"
            p = res["p_value"]
            status = "REQUIRES_REVIEW" if p <= 0.01 else "NOT_SUPPORTED" if p > 0.05 else "INCONCLUSIVE"
            hypotheses.revise(self.db, hid, status, f"residual correlation p = {p:.3f} in {eid}")
            hypotheses.add_evidence(self.db, hid, eid, p <= 0.01, f"residual p-value {p:.3f}")
            self.db.run("INSERT INTO findings(experiment_id,summary,state,data,created_at) VALUES(?,?,?,?,?)", eid,
                        f"{event}: coincident statistic {c.statistic:.2f}", state, json.dumps(plain(c.to_dict())), now())
            return state, concl, results

        eid = self._experiment("analysis", f"Search {event} H1/L1 strain for coincident transients and residual "
                               "structure.", config, body, tuple(r["id"] for r in pair))
        if self.db.experiment(eid)["state"] == "CANDIDATE":
            self.db.enqueue("validate", {"experiment": eid}, 70)
        if self.cfg.literature:
            self.db.enqueue("literature", {"hypothesis": hid, "query": f"{event} residual test"}, 20)
        return eid

    def validate(self, parent_id: str) -> str:
        parent = self.db.experiment(parent_id)
        if not parent or parent["kind"] != "analysis":
            raise ValueError(f"{parent_id} is not an analysis experiment")
        if parent["state"] != "CANDIDATE":
            raise ValueError(f"only CANDIDATE experiments can be validated; {parent_id} is {parent['state']}")
        rows = {d["detector"]: d for d in parent["datasets"]}
        config = {"parent": parent_id, "alpha": self.cfg.alpha, "injections": self.cfg.injections,
                  "noise_trials": self.cfg.noise_trials, "seed": self.cfg.seed}

        def body(eid: str):
            h, l = self._load([rows["H1"], rows["L1"]])
            c = anomaly.Coincidence(**parent["results"]["matched_filter"])
            checks = validation.validate_candidate(h, l, c, self.cfg.alpha, self.cfg.injections,
                                                   self.cfg.noise_trials, self.cfg.seed)
            # multiple testing: the latest result for every distinct segment analysed
            seen: dict[str, float] = {}
            for x in self.db.all("SELECT config,results FROM experiments WHERE kind='analysis' AND state!='FAILED' "
                                 "AND results IS NOT NULL ORDER BY started_at,rowid"):
                seen["".join(json.loads(x["config"])["sha256"])] = json.loads(x["results"])["matched_filter"]["false_alarm_probability"]
            keys = list(seen)
            ok = validation.benjamini_hochberg([seen[k] for k in keys], 0.05)
            me = "".join(parent["config"]["sha256"])
            checks.append({"name": "Benjamini-Hochberg across analysed segments (q=0.05)",
                           "passed": ok[keys.index(me)], "detail": {"segments_tested": len(keys), "p": seen[me]}})
            for ck in checks:
                self.db.run("INSERT INTO validations(experiment_id,name,passed,detail,created_at) VALUES(?,?,?,?,?)",
                            eid, ck["name"], int(ck["passed"]), json.dumps(plain(ck["detail"])), now())
            gps = parent["results"]["trigger_gps"]
            known = self.db.one("SELECT name,gps,source FROM catalogue WHERE abs(gps-?)<1.0 ORDER BY abs(gps-?)", gps, gps)
            results = {"parent": parent_id, "checks": {c["name"]: bool(c["passed"]) for c in checks},
                       "details": {c["name"]: c["detail"] for c in checks}, "known_event": known,
                       "reference_search": f"matches {known['name']}" if known else
                       "no matching reference found in the sources searched"}
            if not all(ck["passed"] for ck in checks):
                return "CANDIDATE", "Interesting but unvalidated observation", results
            if known:
                return "VALIDATED_CANDIDATE", "Known behaviour reproduced", results
            return "REQUIRES_REVIEW", "Candidate anomaly requiring further investigation", results

        return self._experiment("validation", f"Independent checks of candidate {parent_id}.", config, body,
                                tuple(d["id"] for d in rows.values()))

    # ---- theory laboratory -----------------------------------------------------
    def theory(self, model: str, values: list[float]) -> str:
        m = relativity.REGISTRY[model]
        config = {"model": model, "f(r)": str(m.f), "parameter": m.parameter, "values": values, "mass": 1,
                  "assumptions": m.assumptions, "equations": m.equations, "validity": m.validity,
                  "reference": m.reference, "limitations": m.limitations, "integrator": "DOP853 rtol=1e-11"}
        hid = None
        if m.parameter != "none":
            hid = hypotheses.propose(self.db, "theory", f"shadow:{model}", {
                "description": f"In the {model} metric the shadow impact parameter is smaller than Schwarzschild's "
                               f"and decreases with {m.parameter}",
                "formulation": "b_c = min_r r / sqrt(f(r))", "observations": "none; mathematical prediction",
                "explanations": [m.reference, "known property of the metric, not new physics"],
                "prediction": "a smaller black-hole shadow at fixed mass",
                "falsification": "b_c does not decrease monotonically, or an independent mass measurement with a "
                                 "shadow size excludes the change",
                "validation_plan": "numerical parameter study; observational comparison is not implemented",
                "counterarguments": m.limitations, "confidence": "untested against observations",
            })

        def body(eid: str):
            checks = relativity.validate_model(model)
            for ck in checks:
                self.db.run("INSERT INTO validations(experiment_id,name,passed,detail,created_at) VALUES(?,?,?,?,?)",
                            eid, ck["name"], int(ck["passed"]), json.dumps(ck), now())
            results = {"checks": checks, "study": relativity.parameter_study(model, values)}
            if not all(ck["passed"] for ck in checks):
                return "FAILED", "Execution failed", results
            if hid:
                b = [row["shadow_b"] for row in sorted(results["study"], key=lambda x: x["parameter"])]
                holds = all(y < x for x, y in zip(b, b[1:]))
                status = "INCONCLUSIVE" if holds else "REJECTED"
                hypotheses.revise(self.db, hid, status, f"mathematical prediction {'held' if holds else 'failed'}; "
                                  "no observational test performed")
                hypotheses.add_evidence(self.db, hid, eid, holds, "parameter study")
                if not holds:
                    return "SUCCESS", "Hypothesis rejected", results
            return "SUCCESS", "Known behaviour reproduced", results

        return self._experiment("theory", f"Validate the {model} model and compare its predictions.", config, body)

    # ---- tasks -----------------------------------------------------------------
    def scan(self) -> dict:
        events = self.client.events()
        queued = 0
        for e in events:
            if e["gps"] is not None:
                self.db.run("INSERT OR REPLACE INTO catalogue VALUES(?,?,?,?)", e["name"], e["gps"], "GWOSC API v2", now())
        for e in events:
            if queued >= self.cfg.new_events_per_scan:
                break
            if not self.event_datasets(e["name"]):
                queued += self.db.enqueue("download", {"event": e["name"], "version": e["version_id"]}, 85)
        return {"events": len(events), "queued": queued}

    def download(self, event: str, version: str) -> None:
        files = self.client.strain_files(version)
        if set(files) != {"H1", "L1"}:
            raise ArchiveError(f"{version}: no 32 s 4 kHz HDF5 pair for H1 and L1 (found {sorted(files)})")
        room = self.cfg.max_disk_mb * 1024 * 1024 - datasets.used_bytes(self.cfg.raw_dir)
        if room <= 0:
            raise ArchiveError("configured disk limit reached")
        with tempfile.TemporaryDirectory() as tmp:
            got = [(u, self.client.download(u, Path(tmp) / u.rsplit("/", 1)[-1], room)) for u in files.values()]
            for url, path in got:
                datasets.register(self.db, self.cfg.raw_dir, path, event, url, True)
        self.queue_analysis(event)

    def import_directory(self, folder: Path, source: str) -> list[str]:
        """Register local strain files. Their origin is recorded as unverified."""
        found = sorted(set(folder.glob("H-H1_*.hdf5")) | set(folder.glob("L-L1_*.hdf5")))
        if not found:
            raise signal.DataError(f"no H1/L1 HDF5 strain files in {folder}")
        events = set()
        for path in found:
            start = signal.load_strain(path, self.cfg.max_samples).gps_start
            known = self.db.one("SELECT name FROM catalogue WHERE gps>=? AND gps<? ORDER BY name", start, start + 32)
            event = known["name"] if known else f"segment-{int(start)}"
            datasets.register(self.db, self.cfg.raw_dir, path, event, source, False)
            events.add(event)
        for ev in sorted(events):
            self.queue_analysis(ev)
        return sorted(events)

    def run_task(self, task: dict) -> None:
        kind, p = task["kind"], task["payload"]
        try:
            if kind == "scan":
                self.db.log("INFO", f"scan: {self.scan()}")
            elif kind == "download":
                self.download(p["event"], p["version"])
            elif kind == "analyse":
                self._require_success(self.analyse(p["event"]))
            elif kind == "validate":
                self._require_success(self.validate(p["experiment"]))
            elif kind == "theory":
                self._require_success(self.theory(p["model"], p["values"]))
            elif kind == "literature":
                found = literature.search(p["query"])
                if not found["searched"]:
                    raise NetworkError("; ".join(found["failures"]))
                literature.store(self.db, p["hypothesis"], found)
                self.db.log("INFO", f"literature: {found['summary']} {found['failures']}")
            else:
                raise ValueError(f"unknown task kind {kind}")
        except NetworkError as exc:
            if task["attempts"] <= self.cfg.max_retries:
                delay = self.cfg.retry_base_seconds * 2 ** (task["attempts"] - 1)
                self.db.settle(task["id"], "QUEUED", str(exc), delay)
            else:
                self.db.settle(task["id"], "FAILED", f"gave up after {task['attempts']} attempts: {exc}")
            self.db.log("WARNING", f"{kind}: {exc}")
        except Exception as exc:
            self.db.settle(task["id"], "FAILED", f"{type(exc).__name__}: {exc}")
            self.db.log("ERROR", f"{kind}: {type(exc).__name__}: {exc}")
        else:
            self.db.settle(task["id"], "DONE")

    def _require_success(self, eid: str) -> None:
        if self.db.experiment(eid)["state"] == "FAILED":
            raise RuntimeError(f"experiment {eid} FAILED")
