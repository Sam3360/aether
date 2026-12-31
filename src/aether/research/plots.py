"""Plots drawn from the arrays computed in an experiment."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ..observation.anomaly import Filtered
from ..observation.signal import spectrogram


def analysis_plot(h: Filtered, l: Filtered, centre: float, path: Path) -> None:
    fig, axes = plt.subplots(3, 2, figsize=(11, 9))
    for col, x in enumerate((h, l)):
        name = x.s.detector
        axes[0, col].loglog(x.f[1:], np.sqrt(x.S[1:]))
        axes[0, col].set(xlim=(20, x.fmax), title=f"{name} amplitude spectral density", xlabel="Hz")
        t = np.arange(x.n) / x.fs - centre
        keep = np.abs(t) < 0.3
        axes[1, col].plot(t[keep], x.white[keep], lw=0.8)
        axes[1, col].set(title=f"{name} whitened strain", xlabel="s from trigger")
        f, ts, P = spectrogram(x.white, x.fs)
        k, fk = np.abs(ts - centre) < 0.5, f <= 400
        axes[2, col].pcolormesh(ts[k] - centre, f[fk], P[np.ix_(fk, k)], shading="auto", vmin=0, vmax=15)
        axes[2, col].set(title=f"{name} spectrogram", xlabel="s from trigger", ylabel="Hz")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=90)
    plt.close(fig)
