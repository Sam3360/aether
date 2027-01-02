"""Rough parameter summaries from the template grid, and comparison with published values.

This is NOT Bayesian parameter estimation: it weights grid points by exp(SNR^2/2) (flat prior over the
grid, maximised over phase and time, no calibration or distance), so intervals are indicative only and
are limited by grid spacing.
"""
from __future__ import annotations

import numpy as np

from .anomaly import Coincidence, Filtered


def chirp_mass(m1: float, m2: float) -> float:
    return (m1 * m2) ** 0.6 / (m1 + m2) ** 0.2


def grid_summary(h: Filtered, l: Filtered, c: Coincidence, bank: list[tuple]) -> dict:
    rows = []
    for params in bank:
        total = 0.0
        for det, t0 in ((h, c.time_h), (l, c.time_l)):
            i, w = int(round(t0 * det.fs)), int(0.01 * det.fs)
            total += float(np.max(np.abs(det.snr(det.template(*params))[i - w: i + w + 1]))) ** 2
        rows.append((total, params))
    power = np.array([r[0] for r in rows])
    weight = np.exp((power - power.max()) / 2)
    weight /= weight.sum()

    def interval(values: list[float], grid: list[float] | None = None, ratio: float = 1.0) -> dict:
        """Weighted 5-95% range, widened by half a grid step: a grid cannot resolve anything finer."""
        order = np.argsort(values)
        cdf = np.cumsum(weight[order])
        q = lambda x: float(np.array(values)[order][min(np.searchsorted(cdf, x), len(values) - 1)])  # noqa: E731
        low, high = q(0.05), q(0.95)
        if grid:
            points = sorted(set(grid))
            i, j = points.index(low), points.index(high)
            low = (points[i - 1] + low) / 2 if i else low
            high = (points[j + 1] + high) / 2 if j + 1 < len(points) else high
        return {"median": q(0.5), "low_90": low / ratio**0.5, "high_90": high * ratio**0.5}

    totals = sorted({round(p[0] + p[1], 6) for _, p in rows})
    step = (totals[-1] / totals[0]) ** (1 / (len(totals) - 1)) if len(totals) > 1 else 1.0
    ratios = [round(p[1] / p[0], 6) for _, p in rows]
    out = {"method": "template-grid likelihood weights, widened to grid resolution; indicative only, not "
                     "parameter estimation",
           "best": {"mass_1": c.m1, "mass_2": c.m2, "chirp_mass": chirp_mass(c.m1, c.m2),
                    "mass_ratio": c.m2 / c.m1, "chi_eff": c.chi},
           "chirp_mass_detector": interval([chirp_mass(p[0], p[1]) for _, p in rows], ratio=step),
           "mass_ratio": interval(ratios, ratios)}
    if all(len(p) > 2 for _, p in rows):
        out["chi_eff"] = interval([p[2] for _, p in rows], [p[2] for _, p in rows])
    return out


def compare(summary: dict, published: dict) -> list[dict]:
    """Like with like: source-frame published masses are redshifted into the detector frame."""
    z = published.get("redshift")
    rows: list[dict] = []

    def add(name: str, ours: dict | None, best: float | None, low: float, high: float, value: float, note: str) -> None:
        overlap = None if ours is None else bool(ours["low_90"] <= high and ours["high_90"] >= low)
        rows.append({"parameter": name, "aether_best": best, "aether_90": ours, "published": value,
                     "published_low": low, "published_high": high, "intervals_overlap": overlap, "note": note})

    mc = published.get("chirp_mass_source")
    if mc and z is not None:
        k = 1 + z
        add("chirp mass (detector frame)", summary["chirp_mass_detector"], summary["best"]["chirp_mass"],
            (mc["best"] + mc["lower"]) * k, (mc["best"] + mc["upper"]) * k, mc["best"] * k,
            "published source-frame value x (1+z); redshift uncertainty not propagated")
    m1, m2 = published.get("mass_1_source"), published.get("mass_2_source")
    if m1 and m2:
        q = m2 / m1
        rows.append({"parameter": "mass ratio", "aether_best": summary["best"]["mass_ratio"],
                     "aether_90": summary["mass_ratio"], "published": q, "published_low": None,
                     "published_high": None, "intervals_overlap": None,
                     "note": "ratio of published medians; its uncertainty is not given"})
    chi = published.get("chi_eff")
    if chi:
        add("effective spin", summary.get("chi_eff"), summary["best"]["chi_eff"], chi["best"] + chi["lower"],
            chi["best"] + chi["upper"], chi["best"],
            "equal aligned spins, so chi equals chi_eff" if "chi_eff" in summary else "not modelled by this bank")
    return rows
