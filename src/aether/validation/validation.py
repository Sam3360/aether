"""Validation procedures, separate from the search that produced a candidate."""
from __future__ import annotations

import copy

import numpy as np
from scipy.stats import binomtest

from ..observation.anomaly import (Coincidence, Filtered, excess_power_search, lag_for, matched_filter_search,
                                   reweighted, template_bank)
from ..observation.signal import Strain


def benjamini_hochberg(pvalues: list[float], q: float) -> list[bool]:
    """False-discovery-rate control across all tested segments."""
    n = len(pvalues)
    order = np.argsort(pvalues)
    passed = [i for i, k in enumerate(order) if pvalues[k] <= q * (i + 1) / n]
    keep = set(order[: max(passed) + 1].tolist()) if passed else set()
    return [i in keep for i in range(n)]


def _with_data(s: Strain, data: np.ndarray) -> Strain:
    out = copy.copy(s)
    out.data = data
    return out


def noise_control(h: Filtered, l: Filtered, alpha: float, trials: int, seed: int) -> dict:
    """Full search on synthetic Gaussian noise with the measured PSD. Labelled simulated."""
    rng = np.random.default_rng(seed)
    bank = template_bank(n=10)
    stats, alarms = [], 0
    for _ in range(trials):
        dets = []
        for x in (h, l):
            white = np.fft.rfft(rng.standard_normal(x.n))
            data = np.fft.irfft(white * np.sqrt(x.S * x.fs / 2), x.n)
            dets.append(Filtered(_with_data(x.s, data), x.fmin, x.fmax))
        c = matched_filter_search(*dets, bank)
        stats.append(c.statistic)
        alarms += c.false_alarm_probability <= alpha
    return {"simulated": True, "trials": trials, "false_alarms": int(alarms), "statistics": stats}


def injection_recovery(h: Filtered, l: Filtered, target: float, threshold: float, n: int, seed: int,
                       avoid_s: float) -> dict:
    """Add known signals at random off-source times and ask whether the bank recovers them."""
    rng = np.random.default_rng(seed)
    bank = template_bank()
    found, trials = 0, []
    lo, hi = h.valid.start / h.fs + 2, h.valid.stop / h.fs - 1
    for _ in range(n):
        while abs((t0 := rng.uniform(lo, hi)) - avoid_s) < 2:
            pass
        M, q = rng.uniform(25, 85), rng.uniform(0.4, 1.0)  # off the template grid
        dets = []
        for x in (h, l):
            tmpl = x.template(M / (1 + q), M * q / (1 + q))
            shift = t0 - x.merger_offset(tmpl)
            sig = tmpl * np.exp(1j * (rng.uniform(0, 2 * np.pi) - 2 * np.pi * x.f * shift))
            sig *= target / np.sqrt(2) / x.sigma(tmpl)
            dets.append(Filtered(_with_data(x.s, x.s.data + np.fft.irfft(sig, x.n) * x.fs), x.fmin, x.fmax))
        a, b = dets
        best = 0.0
        for m1, m2 in bank:
            peaks = []
            for x in (a, b):
                tmpl = x.template(m1, m2)
                ref = int((t0 - x.merger_offset(tmpl)) * x.fs)
                z = np.abs(x.snr(tmpl))
                w = int((lag_for(h, l) + 0.01) * x.fs)
                i = ref - w + int(np.argmax(z[ref - w: ref + w]))
                rho = float(z[i])
                if rho > 5.5:
                    rho = float(reweighted(rho, x.reduced_chisq(tmpl, i)))
                peaks.append(rho)
            best = max(best, float(np.hypot(*peaks)))
        ok = best > threshold
        found += ok
        trials.append({"time": float(t0), "total_mass": float(M), "recovered_statistic": best, "found": bool(ok)})
    return {"simulated_signals": True, "injected_network_snr": target, "threshold": threshold,
            "found": int(found), "n": n, "efficiency": found / n,
            "efficiency_95_ci": [float(x) for x in binomtest(found, n).proportion_ci(method="exact")], "trials": trials}


def validate_candidate(h: Filtered, l: Filtered, c: Coincidence, alpha: float, injections: int,
                       noise_trials: int, seed: int) -> list[dict]:
    """Each check has a criterion fixed here, before its result is known."""
    checks: list[dict] = []

    def add(name: str, passed: bool, detail: dict) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    add("data quality flags", h.s.dq_ok is True and l.s.dq_ok is True, {h.s.detector: h.s.dq_ok, l.s.detector: l.s.dq_ok})
    add("no hardware injection", h.s.hw_injection is False and l.s.hw_injection is False,
        {h.s.detector: h.s.hw_injection, l.s.detector: l.s.hw_injection})
    ep = excess_power_search(h, l)
    agree = abs(ep["time"] - c.merger_time) < 0.3
    add("unmodelled excess power agrees", ep["false_alarm_probability"] <= 0.05 and agree, ep)
    alt = matched_filter_search(Filtered(h.s, seg_s=2.0), Filtered(l.s, seg_s=2.0), [c.params])
    add("robust to PSD segment length",
        alt.false_alarm_probability <= alpha and abs(alt.merger_time - c.merger_time) < 0.05
        and abs(alt.statistic / c.statistic - 1) < 0.2, alt.to_dict())
    inj = injection_recovery(h, l, c.statistic, c.background_max, injections, seed, c.merger_time)
    add("injection recovery at the candidate's strength (>= 50%)", inj["efficiency"] >= 0.5, inj)
    nc = noise_control(h, l, alpha, noise_trials, seed + 1)
    add("simulated-noise false alarms (at most 1)", nc["false_alarms"] <= 1, nc)
    return checks
