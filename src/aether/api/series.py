"""Plot arrays recomputed, for display only, from an experiment's checksummed datasets."""
from __future__ import annotations

import numpy as np

from ..core.config import Config
from ..data import datasets
from ..observation import anomaly, signal
from ..theory import relativity


def observation(cfg: Config, experiment: dict) -> dict:
    rows = {d["detector"]: d for d in experiment["datasets"]}
    names = (experiment["results"] or {}).get("detectors", ["H1", "L1"])
    if not set(names) <= rows.keys() or "matched_filter" not in (experiment["results"] or {}):
        raise signal.DataError("this experiment has no two-detector search results to display")
    c = anomaly.Coincidence(**experiment["results"]["matched_filter"])
    out: dict = {"experiment": experiment["id"], "detectors": {},
                 "note": "Recomputed for display from the stored data; the recorded results are unchanged."}
    for number, det in enumerate(names):
        x = anomaly.Filtered(signal.load_strain(datasets.verified_path(rows[det]), cfg.max_samples))
        ti = c.time_h if number == 0 else c.time_l
        model = anomaly.fitted_model(x, c, ti)
        wm = signal.whiten(np.fft.irfft(model * x.fs, x.n), x.fs, x.S, x.fmin, x.fmax)
        t = np.arange(x.n) / x.fs - c.merger_time
        k = (t > -0.3) & (t < 0.15)
        f, ts, P = signal.spectrogram(x.white, x.fs)
        tk, fk = np.abs(ts - c.merger_time) < 0.6, f <= 400
        pick = np.unique(np.geomspace(max(1, int(20 / x.df)), int(x.fmax / x.df), 600).astype(int))
        core = x.white[x.valid]
        hist, edges = np.histogram((core - core.mean()) / core.std(), bins=80, range=(-6, 6), density=True)
        out["detectors"][det] = {
            "time": t[k].tolist(), "whitened": x.white[k].tolist(), "model": wm[k].tolist(),
            "freq": x.f[pick].tolist(), "asd": np.sqrt(x.S[pick]).tolist(),
            "spec_time": (ts[tk] - c.merger_time).tolist(), "spec_freq": f[fk].tolist(),
            "spec_power": np.round(P[np.ix_(fk, tk)], 2).tolist(),
            "hist_x": ((edges[:-1] + edges[1:]) / 2).tolist(), "hist": hist.tolist(),
        }
    return out


def theory(model: str, param: float, b: float) -> dict:
    """On-request preview. It is NOT a recorded experiment."""
    if model not in relativity.REGISTRY:
        raise ValueError(f"unknown model {model}")
    rs, bc = relativity.photon_sphere(model, param)
    radii = np.linspace(2.0, 12.0, 200)
    import sympy as sp
    K = sp.lambdify(relativity.r, relativity.curvature(model)["kretschmann"].subs(
        {relativity.M: 1, relativity.p: param}), "numpy")
    ref = 48 / radii**6
    m = relativity.REGISTRY[model]
    return {"model": model, "parameter": param, "b": b, "units": "G = c = M = 1", "recorded": False,
            "r": radii.tolist(), "kretschmann": (np.ones_like(radii) * K(radii)).tolist(),
            "schwarzschild_kretschmann": ref.tolist(), "photon_sphere": rs, "critical_b": bc,
            "path": relativity.light_path(model, b, param),
            "info": {"assumptions": m.assumptions, "equations": m.equations, "validity": m.validity,
                     "limitations": m.limitations, "reference": m.reference}}
