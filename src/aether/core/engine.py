"""Executes research tasks. Any exception leaves a FAILED record with its diagnostics."""
from __future__ import annotations

import json
import platform
import time
import traceback
from importlib import metadata, resources
from pathlib import Path
from typing import Any

import numpy as np

from .. import __version__
from ..data import datasets, literature
from ..data.gwosc import GWOSC, ArchiveError, NetworkError
from ..integrations import diagnostics
from ..integrations.memory import Memory
from ..journal import writer as journal
from ..observation import anomaly, parameters, signal
from ..research import hypotheses, reports
from ..research.plots import analysis_plot
from ..storage.db import Database, config_hash, now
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
        self.client = client or GWOSC(interval=cfg.request_interval_seconds, timeout=cfg.read_timeout_seconds,
                                      connect_timeout=cfg.connect_timeout_seconds, retries=cfg.request_retries,
                                      page_size=cfg.catalogue_page_size)
        ref = json.loads(resources.files("aether.data").joinpath("reference_events.json").read_text(encoding="utf-8"))
        for name, gps in ref["events"].items():
            db.run("INSERT OR IGNORE INTO catalogue(name,gps,source,retrieved_at) VALUES(?,?,?,?)",
                   name, gps["gps"], ref["source"], now())
            db.run("UPDATE catalogue SET params=? WHERE name=? AND params IS NULL", json.dumps(gps), name)
        self.memory = Memory(cfg.data / "memory.json", cfg.memobox)

    # ---- experiment wrapper --------------------------------------------------
    def _experiment(self, kind: str, objective: str, config: dict, body, ids: tuple[str, ...] = ()) -> str:
        eid = self.db.start_experiment(kind, objective, config, environment(), ids)
        try:
            state, conclusion, results = body(eid)
            self.db.finish_experiment(eid, state, conclusion, plain(results))
        except Exception as exc:  # recorded, never converted into a success
            self.db.finish_experiment(eid, "FAILED", "Execution failed", None, traceback.format_exc())
            self.db.log("ERROR", f"{eid} failed: {exc}")
            self._diagnose(eid, exc)
        self.record(eid)
        return eid

    def _diagnose(self, ref: str, exc: BaseException) -> None:
        text = diagnostics.explain(exc, self.cfg.whyfail, self.cfg.whyfail_locals)
        if text:
            self.db.run("INSERT INTO diagnostics(ref,at,text) VALUES(?,?,?)", ref, now(), text)

    def record(self, eid: str) -> None:
        """Report, journal notebook and memory. A problem here is logged and never alters the experiment."""
        try:
            path = reports.render(self.db, eid, self.cfg.report_dir)
            lesson = journal.experiment_note(self.db, eid, path.read_text(encoding="utf-8"))
            e = self.db.experiment(eid)
            subject = e["config"].get("event") or e["config"].get("model") or e["config"].get("parent", "")
            self.memory.remember("experiment", eid, f"{subject}: {lesson}")
        except Exception as exc:
            self.db.log("ERROR", f"could not record {eid} in the journal: {exc}")

    # ---- observation laboratory ----------------------------------------------
    def event_datasets(self, event: str) -> dict[str, dict]:
        rows = self.db.all("SELECT * FROM datasets WHERE event=? ORDER BY rowid", event)
        return {r["detector"]: r for r in rows}

    def pair(self, event: str) -> list[dict]:
        """The two detectors to analyse, preferring the LIGO pair."""
        rows = self.event_datasets(event)
        return [rows[k] for k in ("H1", "L1", "V1") if k in rows][:2]

    def _load(self, rows: list[dict]) -> list[anomaly.Filtered]:
        out = [signal.load_strain(datasets.verified_path(r), self.cfg.max_samples) for r in rows]
        a, b = out
        if a.gps_start != b.gps_start or a.fs != b.fs or len(a.data) != len(b.data):
            raise signal.DataError("detector segments are not aligned")
        return [anomaly.Filtered(s) for s in out]

    def queue_analysis(self, event: str, rerun: bool = False) -> str:
        """'queued', 'pending', 'done', 'failed' or 'incomplete'. Never claims to queue when it did not."""
        """Keyed on the data checksums, so genuinely new data is analysed again."""
        pair = self.pair(event)
        if len(pair) < 2:
            return "incomplete"
        payload = {"event": event, "software": __version__, "data": [r["sha256"] for r in pair]}
        outcome = self.db.request("analyse", payload, 80, rerun)
        if outcome == "done":
            row = self.db.one("SELECT state FROM tasks WHERE config_hash=?", config_hash("analyse", payload))
            return "failed" if row["state"] == "FAILED" else "done"
        return "pending" if outcome == "duplicate" else outcome

    def analyse(self, event: str) -> str:
        pair = self.pair(event)
        if len(pair) < 2:
            raise signal.DataError(f"{event}: datasets from two of H1, L1, V1 are required, have "
                                   f"{sorted(self.event_datasets(event)) or 'none'}")
        names = [r["detector"] for r in pair]
        config = {"event": event, "bank": "24 total masses 14-100 Msun x q(1,0.6,0.35)", "band_hz": [30, 1024],
                  "psd_segment_s": 4, "slide_step_s": 0.1, "coincidence_window_s": anomaly.LAG_S,
                  "alpha": self.cfg.alpha, "sha256": [r["sha256"] for r in pair]}
        hid = hypotheses.propose(self.db, "observation", f"residual:{pair[0]['sha256'][:12]}:{pair[1]['sha256'][:12]}", {
            "description": f"{event}: strain left after removing the best compact-binary template contains "
                           f"structure common to {names[0]} and {names[1]}",
            "formulation": "max |corr(r_H(t), r_L(t+tau))| in 0.2 s at the trigger, |tau| <= 15 ms",
            "observations": "none yet; registered before the residual is computed",
            "explanations": ["detector noise", "template mismatch (spin, precession, higher modes, eccentricity)",
                             "subtraction error or calibration", "instrumental or environmental correlation"],
            "prediction": "on-source correlation exceeds off-source windows with p <= 0.01",
            "falsification": "p > 0.05 counts against the hypothesis",
            "validation_plan": "compare with off-source windows of the same data",
            "counterarguments": "a non-spinning template is expected to leave some residual",
            "confidence": "no prior evidence",
            "next_experiment": "repeat the residual test at other window lengths if the result is inconclusive",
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
                "plots": [plot.name], "detectors": names,
            }
            rep = self.reproduction(event, c.statistic, gps)
            if rep:
                results["reproduction"] = rep
                results["parameters"] = self.parameter_comparison(event, h, l, c, anomaly.template_bank())
            third = self.third_detector(event, names, c, h)
            if third:
                results["third_detector"] = third
            modelled = c.false_alarm_probability <= self.cfg.alpha
            unmodelled = ep["false_alarm_probability"] <= self.cfg.alpha
            if not (h.s.dq_ok and l.s.dq_ok):
                state, concl = "INCONCLUSIVE", "Inconclusive result"
            elif modelled or unmodelled:
                state, concl = "CANDIDATE", "Interesting but unvalidated observation"
            else:
                state, concl = "NO_ANOMALY", "No significant anomaly identified"
            p = res["p_value"]
            status = "REQUIRES_REVIEW" if p <= 0.01 else "CONTRADICTED" if p > 0.05 else "INCONCLUSIVE"
            hypotheses.revise(self.db, hid, status, f"residual correlation p = {p:.3f} in {eid}")
            hypotheses.add_evidence(self.db, hid, eid, p <= 0.01, f"residual p-value {p:.3f}")
            self.db.run("INSERT INTO findings(experiment_id,summary,state,data,created_at) VALUES(?,?,?,?,?)", eid,
                        f"{event}: coincident statistic {c.statistic:.2f}", state, json.dumps(plain(c.to_dict())), now())
            return state, concl, results

        eid = self._experiment("analysis", f"Search {event} {names[0]}/{names[1]} strain for coincident transients and residual "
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
        pair = [rows[k] for k in ("H1", "L1", "V1") if k in rows][:2]
        config = {"parent": parent_id, "alpha": self.cfg.alpha, "injections": self.cfg.injections,
                  "noise_trials": self.cfg.noise_trials, "seed": self.cfg.seed}

        def body(eid: str):
            h, l = self._load(pair)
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

    def reproduction(self, event: str, statistic: float, gps: float) -> dict | None:
        """Compare with published values AFTER analysing. Tolerances are fixed: 0.1 s and 20% in SNR."""
        row = self.db.one("SELECT * FROM catalogue WHERE name=?", event)
        published = json.loads(row["params"]) if row and row["params"] else {}
        snr = published.get("network_matched_filter_snr")
        if snr is None:
            return None
        offset, deficit = gps - row["gps"], statistic / snr - 1
        differences = []
        if abs(offset) > 0.1:
            differences.append(f"trigger time differs by {offset:+.3f} s")
        if abs(deficit) > 0.2:
            differences.append(f"statistic {statistic:.2f} differs from published SNR {snr} by {100 * deficit:+.0f}%")
        return {"event": event, "published_snr": snr, "measured_snr": statistic, "published_gps": row["gps"],
                "time_offset_s": offset, "snr_difference_percent": 100 * deficit, "differences": differences,
                "reproduced": not differences, "reference": row["source"],
                "caveat": "published SNRs use spinning templates and longer data; this is a screening comparison"}

    def parameter_comparison(self, event: str, h, l, c, bank: list) -> dict:
        row = self.db.one("SELECT params FROM catalogue WHERE name=?", event)
        summary = parameters.grid_summary(h, l, c, bank)
        return {**summary, "comparison": parameters.compare(summary, json.loads(row["params"]) if row and row["params"] else {})}

    def third_detector(self, event: str, used: list[str], c, first) -> dict | None:
        """SNR in a detector not used for the search. Missing data is reported as missing, not as silence."""
        rows = self.event_datasets(event)
        spare = [d for d in ("H1", "L1", "V1") if d not in used]
        have = [d for d in spare if d in rows]
        if not have:
            return {"status": "no data registered for " + ", ".join(spare) + "; this is not a non-detection"}
        try:
            x = anomaly.Filtered(signal.load_strain(datasets.verified_path(rows[have[0]]), self.cfg.max_samples))
            if x.s.gps_start != first.s.gps_start:
                raise signal.DataError("segment is not aligned with the searched detectors")
            i, w = int(c.merger_time * x.fs), int(0.04 * x.fs)
            z = abs(x.snr(x.template(*c.params))[i - w: i + w])
            return {"status": "examined", "detector": have[0], "peak_snr_within_40ms": float(z.max()),
                    "note": "not used in the significance; noise alone often reaches 3"}
        except signal.DataError as exc:
            return {"status": f"{have[0]} data unusable: {exc}"}

    def spin_followup(self, parent_id: str) -> str:
        """Does an aligned-spin waveform explain a deficit that template spacing did not?"""
        parent = self.db.experiment(parent_id)
        rep = ((parent or {}).get("results") or {}).get("reproduction")
        if not rep or rep["reproduced"]:
            raise ValueError(f"{parent_id} has no failed reproduction to follow up")
        before = parent["results"]["matched_filter"]
        if before["m1"] + before["m2"] > 35:
            raise ValueError("the spin-aware inspiral model is not applicable above 35 solar masses")
        config = {"parent": parent_id, "event": parent["config"]["event"], "sha256": parent["config"]["sha256"],
                  "model": "TaylorF2 3.5PN + 1.5PN spin-orbit, equal aligned spins, ends at ISCO",
                  "bank": "total 14-35 Msun (16), q (1, 0.5, 0.3), chi (-0.3, 0, 0.2, 0.4, 0.6)",
                  "criterion": "statistic higher than before AND within 20% of published SNR"}
        hid = hypotheses.propose(self.db, "observation", f"spin:{parent_id}", {
            "description": f"{config['event']}: the low statistic is caused by waveform mismatch that aligned-spin "
                           "templates reduce",
            "formulation": "spin-bank statistic > non-spinning and >= 0.8 x published SNR",
            "observations": f"failed reproduction in {parent_id}; finer spacing is tested separately",
            "explanations": ["spin", "post-Newtonian phasing versus the phenomenological model", "short data segment"],
            "prediction": config["criterion"], "falsification": "either condition fails",
            "validation_plan": "same data, independent waveform family, time-slide background",
            "counterarguments": "changes the waveform family as well as adding spin; not a blind test",
            "confidence": "untested", "next_experiment": "a full inspiral-merger-ringdown spinning model",
        })

        def body(eid: str):
            rows = {d["detector"]: d for d in parent["datasets"]}
            h, l = self._load([rows[k] for k in parent["results"].get("detectors", ["H1", "L1"])])
            bank = anomaly.spin_bank()
            c = anomaly.matched_filter_search(h, l, bank)
            offset = h.s.gps_start + c.merger_time - rep["published_gps"]
            supported = (c.statistic > before["statistic"] and abs(c.statistic / rep["published_snr"] - 1) <= 0.2
                         and abs(offset) <= 0.1)
            hypotheses.revise(self.db, hid, "SUPPORTED" if supported else "CONTRADICTED",
                              f"spin-bank statistic {c.statistic:.2f} in {eid}")
            hypotheses.add_evidence(self.db, hid, eid, supported, f"spin-bank statistic {c.statistic:.2f}")
            results = {"spin": {"statistic": c.statistic, "before": before["statistic"],
                                "published": rep["published_snr"], "time_offset_s": offset, "chi": c.chi,
                                "supported": supported, "templates": len(bank), "chisq": [c.chisq_h, c.chisq_l],
                                "fap": c.false_alarm_probability},
                       "matched_filter": c.to_dict(), "detectors": parent["results"].get("detectors", ["H1", "L1"]),
                       "parameters": self.parameter_comparison(config["event"], h, l, c, bank),
                       "note": "the original failed reproduction stands; this is a separate, non-blind diagnostic"}
            return "SUCCESS", "Known behaviour reproduced" if supported else "Hypothesis rejected", results

        return self._experiment("spin", f"Test an aligned-spin waveform on the failed reproduction {parent_id}.",
                                config, body, tuple(d["id"] for d in parent["datasets"]))

    def sensitivity(self, parent_id: str) -> str:
        """How much does an unvalidated candidate depend on the analysis band?"""
        parent = self.db.experiment(parent_id)
        if not parent or parent["kind"] != "analysis" or not parent["results"]:
            raise ValueError(f"{parent_id} is not a finished analysis")
        config = {"parent": parent_id, "event": parent["config"]["event"],
                  "bands_hz": [[30, 1024], [20, 1024], [40, 1024], [30, 512]],
                  "criterion": "robust if every statistic is within 15% of the 30-1024 Hz value"}

        def body(eid: str):
            rows = {d["detector"]: d for d in parent["datasets"]}
            pair = [rows[k] for k in parent["results"].get("detectors", ["H1", "L1"])]
            strains = [signal.load_strain(datasets.verified_path(r), self.cfg.max_samples) for r in pair]
            c = anomaly.Coincidence(**parent["results"]["matched_filter"])
            out = []
            for lo, hi in config["bands_hz"]:
                r = anomaly.matched_filter_search(*[anomaly.Filtered(s, lo, hi) for s in strains], [c.params])
                out.append({"band_hz": [lo, hi], "statistic": r.statistic, "fap": r.false_alarm_probability})
            robust = all(abs(x["statistic"] / out[0]["statistic"] - 1) <= 0.15 for x in out)
            return ("SUCCESS" if robust else "INCONCLUSIVE",
                    "No significant anomaly identified" if robust else "Inconclusive result",
                    {"bands": out, "robust": robust, "note": "robustness to band choice is not evidence of origin"})

        return self._experiment("sensitivity", f"Band sensitivity of the candidate in {parent_id}.", config, body,
                                tuple(d["id"] for d in parent["datasets"]))

    def followup(self, parent_id: str) -> str:
        """After a failed reproduction: does a finer template bank recover the published strength?"""
        parent = self.db.experiment(parent_id)
        rep = ((parent or {}).get("results") or {}).get("reproduction")
        if not rep or rep["reproduced"]:
            raise ValueError(f"{parent_id} has no failed reproduction to follow up")
        before = parent["results"]["matched_filter"]
        M = before["m1"] + before["m2"]
        config = {"parent": parent_id, "event": parent["config"]["event"], "mass_range": [0.6 * M, 1.8 * M],
                  "n_masses": 30, "mass_ratios": [1, .8, .6, .45, .35, .25], "sha256": parent["config"]["sha256"]}
        hid = hypotheses.propose(self.db, "observation", f"spacing:{parent_id}", {
            "description": f"{config['event']}: the low statistic is caused by coarse template spacing",
            "formulation": "refined-bank statistic within 20% of the published SNR",
            "observations": f"failed reproduction in {parent_id}",
            "explanations": ["template spacing", "missing spin or higher-order waveform terms", "short data segment"],
            "prediction": "a denser bank raises the statistic to within 20% of published",
            "falsification": "it stays more than 20% below", "validation_plan": "same data, denser bank",
            "counterarguments": "a denser bank also adds trials", "confidence": "untested",
            "next_experiment": "spin-aligned waveforms (not implemented) if this is contradicted",
        })

        def body(eid: str):
            rows = {d["detector"]: d for d in parent["datasets"]}
            h, l = self._load([rows[k] for k in parent["results"].get("detectors", ["H1", "L1"])])
            bank = anomaly.template_bank((0.6 * M, 1.8 * M), 30, tuple(config["mass_ratios"]))
            c = anomaly.matched_filter_search(h, l, bank)
            supported = abs(c.statistic / rep["published_snr"] - 1) <= 0.2
            hypotheses.revise(self.db, hid, "SUPPORTED" if supported else "CONTRADICTED",
                              f"refined statistic {c.statistic:.2f} in {eid}")
            hypotheses.add_evidence(self.db, hid, eid, supported, f"refined-bank statistic {c.statistic:.2f}")
            results = {"refined": {"statistic": c.statistic, "before": before["statistic"],
                                   "published": rep["published_snr"], "supported": supported,
                                   "templates": len(bank), "fap": c.false_alarm_probability},
                       "note": "the original failed reproduction stands; this is a separate diagnostic"}
            return "SUCCESS", "Known behaviour reproduced" if supported else "Hypothesis rejected", results

        return self._experiment("followup", f"Diagnose the failed reproduction in {parent_id}.", config, body,
                                tuple(d["id"] for d in parent["datasets"]))

    def residual_followup(self, parent_id: str) -> str:
        parent = self.db.experiment(parent_id)
        if not parent or parent["kind"] != "analysis" or not parent["results"]:
            raise ValueError(f"{parent_id} is not a finished analysis")
        config = {"parent": parent_id, "event": parent["config"]["event"], "windows_s": [0.1, 0.4],
                  "criterion": "p <= 0.025 (Bonferroni over two windows)"}

        def body(eid: str):
            rows = {d["detector"]: d for d in parent["datasets"]}
            h, l = self._load([rows[k] for k in parent["results"].get("detectors", ["H1", "L1"])])
            c = anomaly.Coincidence(**parent["results"]["matched_filter"])
            out = [{"window_s": w, **anomaly.residual_coherence(h, l, c, w)} for w in config["windows_s"]]
            if min(x["p_value"] for x in out) <= 0.025:
                return "REQUIRES_REVIEW", "Candidate anomaly requiring further investigation", {"windows": out}
            return "NO_ANOMALY", "No significant anomaly identified", {"windows": out}

        return self._experiment("residual", f"Repeat the inconclusive residual test of {parent_id}.", config, body,
                                tuple(d["id"] for d in parent["datasets"]))

    def convergence(self, model: str, param: float) -> str:
        config = {"model": model, "param": param, "reference_rtol": 1e-13}

        def body(eid: str):
            res = relativity.convergence_study(model, param)
            if not res["converges"]:
                return "REQUIRES_REVIEW", "Inconclusive result", res
            return "SUCCESS", "Known behaviour reproduced", res

        return self._experiment("convergence", f"Numerical stability of light deflection in {model}.", config, body)

    # ---- theory laboratory -----------------------------------------------------
    def theory(self, model: str, values: list[float]) -> str:
        m = relativity.REGISTRY[model]
        config = {"model": model, "f(r)": str(m.f), "parameter": m.parameter, "values": values, "mass": 1,
                  "assumptions": m.assumptions, "equations": m.equations, "validity": m.validity,
                  "reference": m.reference, "limitations": m.limitations, "integrator": "DOP853 rtol=1e-11"}
        hid = None
        if m.parameter != "none":
            trend = "increases" if model == "schwarzschild-de-sitter" else "decreases"
            hid = hypotheses.propose(self.db, "theory", f"shadow:{model}", {
                "description": f"In the {model} metric the shadow impact parameter {trend} "
                               f"with {m.parameter}",
                "formulation": "b_c = min_r r / sqrt(f(r))", "observations": "none; mathematical prediction",
                "explanations": [m.reference, "known property of the metric, not new physics"],
                "prediction": f"the black-hole shadow {trend} at fixed mass",
                "falsification": "b_c does not follow that trend monotonically, or an independent mass measurement with a "
                                 "shadow size excludes the change",
                "validation_plan": "numerical parameter study; observational comparison is not implemented",
                "counterarguments": m.limitations, "confidence": "untested against observations",
            })

        config.update({"metric": "ds^2 = -f dt^2 + dr^2/f + r^2 dOmega^2",
                       "geodesic_equation": "u'' = -u f(1/u) + f'(1/u)/2, u = 1/r, equatorial null rays",
                       "initial_conditions": "u = 1e-12, du/dphi = 1/b (ray from infinity), b = 20 M",
                       "boundary_conditions": "integration stops when the ray returns to u = 0",
                       "error_estimate": "difference between rtol 1e-11 and 1e-8 solutions"})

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
                holds = all((y > x) if model == "schwarzschild-de-sitter" else (y < x) for x, y in zip(b, b[1:]))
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
                self.db.run("INSERT OR REPLACE INTO catalogue(name,gps,source,retrieved_at,params) VALUES(?,?,?,?,?)",
                            e["name"], e["gps"], "GWOSC API v2", now(),
                            json.dumps({**e.get("params", {}), "gps": e["gps"]}))
        for e in events:
            if queued >= self.cfg.new_events_per_scan:
                break
            if not self.event_datasets(e["name"]):
                queued += self.db.enqueue("download", {"event": e["name"], "version": e["version_id"]}, 85)
        return {"events": len(events), "queued": queued}

    def download(self, event: str, version: str) -> None:
        used, files = self.client.usable_strain_files(event, version)
        if used != version:
            self.db.log("INFO", f"{event}: {version} has no 32 s files; using strain released with {used}")
        room = self.cfg.max_disk_mb * 1024 * 1024 - datasets.used_bytes(self.cfg.raw_dir)
        if room <= 0:
            raise ArchiveError("configured disk limit reached")
        staging = self.cfg.data / "partial" / version  # survives restarts so downloads can resume
        for url in files.values():
            if self.db.one("SELECT 1 FROM datasets WHERE source=?", url):
                continue  # already cached
            last = [0.0]

            def progress(done: int, total: int | None, url: str = url) -> None:
                if time.monotonic() - last[0] > 0.5 or done == total:
                    last[0] = time.monotonic()
                    self._download_state(url, event, "DOWNLOADING", done, total)

            try:
                path = self.client.download(url, staging / url.rsplit("/", 1)[-1], room, progress)
                datasets.register(self.db, self.cfg.raw_dir, path, event, url, True)
            except Exception as exc:
                part = staging / (url.rsplit("/", 1)[-1] + ".part")
                self._download_state(url, event, "INTERRUPTED" if part.exists() else "FAILED",
                                     part.stat().st_size if part.exists() else 0, None, str(exc))
                if isinstance(exc, signal.DataError):  # a complete but unusable file: fetch afresh next time
                    (staging / url.rsplit("/", 1)[-1]).unlink(missing_ok=True)
                raise
            self._download_state(url, event, "DONE", path.stat().st_size, path.stat().st_size)
            path.unlink()
        self.queue_analysis(event)

    def _download_state(self, url: str, event: str, state: str, done: int, total: int | None,
                        error: str | None = None) -> None:
        self.db.run("INSERT OR REPLACE INTO downloads VALUES(?,?,?,?,?,?,?)", url, event, state, done, total,
                    error, now())

    def import_directory(self, folder: Path, source: str, rerun: bool = False) -> dict[str, str]:
        """Register local strain files. Their origin is recorded as unverified."""
        found = sorted(set(folder.glob("H-H1_*.hdf5")) | set(folder.glob("L-L1_*.hdf5")) | set(folder.glob("V-V1_*.hdf5")))
        if not found:
            raise signal.DataError(f"no H1/L1/V1 HDF5 strain files in {folder}")
        events = set()
        for path in found:
            start = signal.load_strain(path, self.cfg.max_samples).gps_start
            known = self.db.one("SELECT name FROM catalogue WHERE gps>=? AND gps<? ORDER BY name", start, start + 32)
            event = known["name"] if known else f"segment-{int(start)}"
            datasets.register(self.db, self.cfg.raw_dir, path, event, source, False)
            events.add(event)
        return {ev: self.queue_analysis(ev, rerun) for ev in sorted(events)}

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
            elif kind == "followup":
                self._require_success(self.followup(p["experiment"]))
            elif kind == "spin":
                self._require_success(self.spin_followup(p["experiment"]))
            elif kind == "sensitivity":
                self._require_success(self.sensitivity(p["experiment"]))
            elif kind == "residual":
                self._require_success(self.residual_followup(p["experiment"]))
            elif kind == "convergence":
                self._require_success(self.convergence(p["model"], p["param"]))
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
            self.db.log("WARNING", f"{kind}: {type(exc).__name__}: {exc}")
            self._diagnose(f"task-{task['id']}", exc)
        except Exception as exc:
            self.db.settle(task["id"], "FAILED", f"{type(exc).__name__}: {exc}")
            self.db.log("ERROR", f"{kind}: {type(exc).__name__}: {exc}")
            self._diagnose(f"task-{task['id']}", exc)
        else:
            self.db.settle(task["id"], "DONE")

    def _require_success(self, eid: str) -> None:
        if self.db.experiment(eid)["state"] == "FAILED":
            raise RuntimeError(f"experiment {eid} FAILED")
