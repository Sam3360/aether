"""Three complementary detectors.

1. matched filter (modelled): template bank, chi-squared glitch veto, H1-L1 coincidence.
2. excess power (unmodelled): clustered time-frequency energy, H1-L1 coincidence.
3. residual coherence: correlated H1-L1 structure left after subtracting the best template.

Significance is always estimated from time slides of the same data, never from a
Gaussian-noise assumption.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy import ndimage, signal

from .signal import Strain, psd_on_grid, spectrogram, whiten
from .waveforms import imr_waveform, taylorf2_aligned

LAG_S = 0.015  # light travel time H1-L1 (10 ms) plus timing error
_LAGS = {frozenset(("H1", "L1")): LAG_S, frozenset(("H1", "V1")): 0.033, frozenset(("L1", "V1")): 0.032}


def lag_for(a: "Filtered", b: "Filtered") -> float:
    return _LAGS.get(frozenset((a.s.detector, b.s.detector)), LAG_S)


def spin_bank() -> list[tuple[float, float, float]]:
    """Aligned-spin inspiral bank, fixed from physical ranges (not tuned to any event)."""
    return [(float(M / (1 + q)), float(M * q / (1 + q)), chi) for M in np.geomspace(14, 35, 16)
            for q in (1.0, 0.5, 0.3) for chi in (-0.3, 0.0, 0.2, 0.4, 0.6)]


def template_bank(mtot: tuple[float, float] = (14, 100), n: int = 24, qs: tuple[float, ...] = (1.0, 0.6, 0.35)) -> list[tuple[float, float]]:
    return [(float(M / (1 + q)), float(M * q / (1 + q))) for M in np.geomspace(*mtot, n) for q in qs]


class Filtered:
    """One detector's conditioned data, reused across templates."""

    def __init__(self, s: Strain, fmin: float = 30, fmax: float = 1024, seg_s: float = 4.0, edge_s: float = 4.0):
        self.s, self.n, self.fs = s, len(s.data), s.fs
        self.fmin, self.fmax = fmin, min(fmax, 0.45 * s.fs)
        self.df = s.fs / self.n
        self._templates: dict[tuple, np.ndarray] = {}
        self.f = np.fft.rfftfreq(self.n, 1 / s.fs)
        self.S = psd_on_grid(s.data, s.fs, seg_s)
        self.d = np.fft.rfft(s.data * signal.windows.tukey(self.n, 2 * s.fs / self.n)) / s.fs
        self.inv = np.where((self.f >= self.fmin) & (self.f <= self.fmax), 1 / self.S, 0.0)
        self.valid = slice(int(edge_s * s.fs), self.n - int(edge_s * s.fs))
        self.white = whiten(s.data, s.fs, self.S, self.fmin, self.fmax)

    def template(self, m1: float, m2: float, chi: float | None = None) -> np.ndarray:
        """Aligned so the envelope peak (merger) is at t=0, making trigger times comparable across the bank."""
        key = (m1, m2, chi)
        if key not in self._templates:
            h = (imr_waveform(self.f, m1, m2, self.fmin) if chi is None
                 else taylorf2_aligned(self.f, m1, m2, chi, self.fmin))
            if len(self._templates) >= 128:  # bound memory for large banks
                self._templates.pop(next(iter(self._templates)))
            self._templates[key] = h * np.exp(2j * np.pi * self.f * self.merger_offset(h))
        return self._templates[key]

    def _series(self, integrand: np.ndarray) -> np.ndarray:
        q = np.zeros(self.n, complex)
        q[: len(integrand)] = integrand
        return np.fft.ifft(q) * self.n * 4 * self.df

    def merger_offset(self, h: np.ndarray) -> float:
        """Seconds between the template's reference time and its envelope peak."""
        x = np.abs(signal.hilbert(np.fft.irfft(h, self.n)))
        i = int(np.argmax(x))
        return (i if i < self.n // 2 else i - self.n) / self.fs

    def sigma(self, h: np.ndarray) -> float:
        return float(np.sqrt(4 * self.df * np.sum(np.abs(h) ** 2 * self.inv)))

    def snr(self, h: np.ndarray) -> np.ndarray:
        """Complex SNR time series; |z| is maximised over coalescence phase."""
        return self._series(self.d * np.conj(h) * self.inv) / self.sigma(h)

    def reduced_chisq(self, h: np.ndarray, idx: int, bins: int = 8) -> float:
        """Allen's power chi-squared at one time: glitches fill template bands unevenly."""
        power = np.cumsum(np.abs(h) ** 2 * self.inv)
        edges = np.searchsorted(power, power[-1] * np.arange(1, bins) / bins)
        phasor = np.exp(2j * np.pi * np.arange(len(self.f)) * idx / self.n)
        integrand = self.d * np.conj(h) * self.inv * phasor * 4 * self.df / self.sigma(h)
        parts = np.array([p.sum() for p in np.split(integrand, edges)])
        return float(bins * np.sum(np.abs(parts - parts.sum() / bins) ** 2) / (2 * bins - 2))


def reweighted(rho: np.ndarray | float, chisq: float) -> np.ndarray | float:
    return rho if chisq <= 1 else rho / ((1 + chisq**3) / 2) ** (1 / 6)


@dataclass
class Coincidence:
    statistic: float
    time_h: float  # seconds from segment start
    time_l: float
    snr_h: float
    snr_l: float
    chisq_h: float
    chisq_l: float
    m1: float
    m2: float
    slides: int
    louder_slides: int
    background_seconds: float
    false_alarm_probability: float
    merger_time: float = 0.0  # seconds from segment start, template delay removed
    background_max: float = 0.0
    detectors: str = "H1,L1"  # order of the _h/_l fields

    chi: float | None = None  # None: non-spinning IMR model; a number: aligned-spin inspiral model

    @property
    def params(self) -> tuple:
        return (self.m1, self.m2) if self.chi is None else (self.m1, self.m2, self.chi)

    def to_dict(self) -> dict:
        return asdict(self)


def _windowed_max(x: np.ndarray, half: int) -> np.ndarray:
    return ndimage.maximum_filter1d(x, 2 * half + 1, mode="wrap")


def _background(pairs: list[tuple[np.ndarray, np.ndarray]], fs: float, lag: int, veto: int | None, step_s: float) -> np.ndarray:
    """Loudest coincidence per time slide, maximised over every template (the trials factor)."""
    n = len(pairs[0][0])
    shifts = np.arange(int(step_s * fs), n - int(step_s * fs), int(step_s * fs))
    best = np.zeros(len(shifts))
    for a, b in pairs:
        a, b = a.copy(), b.copy()
        if veto is not None:  # remove the foreground candidate from the background
            w = int(0.2 * fs)
            a[max(0, veto - w): veto + w] = 0
            b[max(0, veto - w): veto + w] = 0
        bm = _windowed_max(b, lag)
        # keep only samples that can matter, so hundreds of slides stay cheap
        idx = np.argsort(a)[-600:]
        vals = a[idx] ** 2 + bm[(idx[None, :] + shifts[:, None]) % n] ** 2
        best = np.maximum(best, np.sqrt(vals.max(axis=1)))
    return best


def matched_filter_search(h: Filtered, l: Filtered, bank: list[tuple[float, float]], step_s: float = 0.1) -> Coincidence:
    lag = int(lag_for(h, l) * h.fs)
    pairs, peaks = [], []
    for params in bank:
        th, tl = h.template(*params), l.template(*params)
        a = np.abs(h.snr(th))[h.valid].copy()
        b = np.abs(l.snr(tl))[l.valid].copy()
        # chi-squared veto applied to the loudest samples of each detector
        for arr, det, tmpl in ((a, h, th), (b, l, tl)):
            for _ in range(3):
                i = int(np.argmax(arr))
                if arr[i] < 5.5:
                    break
                chi = det.reduced_chisq(tmpl, i + det.valid.start)
                new = float(reweighted(arr[i], chi))
                if new >= arr[i] * 0.999:
                    break
                w = int(0.05 * det.fs)
                seg = arr[max(0, i - w): i + w]
                seg *= new / arr[i]
        comb = np.sqrt(a**2 + _windowed_max(b, lag) ** 2)
        i = int(np.argmax(comb))
        pairs.append((a.astype(np.float32), b.astype(np.float32)))
        peaks.append((float(comb[i]), i, params))
    n = max(range(len(peaks)), key=lambda k: peaks[k][0])
    stat, i, params = peaks[n]
    a, b = pairs[n]
    j = max(0, i - lag) + int(np.argmax(b[max(0, i - lag): i + lag + 1]))
    bg = _background(pairs, h.fs, lag, i, step_s)
    louder = int(np.sum(bg >= stat))
    off = h.valid.start
    th, tl = h.template(*params), l.template(*params)
    return Coincidence(
        statistic=stat, time_h=(i + off) / h.fs, time_l=(j + off) / h.fs,
        snr_h=float(np.abs(h.snr(th)[i + off])), snr_l=float(np.abs(l.snr(tl)[j + off])),
        chisq_h=h.reduced_chisq(th, i + off), chisq_l=l.reduced_chisq(tl, j + off),
        m1=params[0], m2=params[1], chi=params[2] if len(params) > 2 else None, slides=len(bg), louder_slides=louder, background_seconds=len(bg) * len(a) / h.fs,
        false_alarm_probability=(1 + louder) / (1 + len(bg)),
        merger_time=(i + off) / h.fs + h.merger_offset(th), background_max=float(bg.max()),
        detectors=f"{h.s.detector},{l.s.detector}",
    )


def excess_power_track(x: Filtered, fmax: float = 400) -> tuple[np.ndarray, np.ndarray]:
    """Per time bin: energy of pixels above threshold, pooled over a 0.1 s window."""
    f, t, P = spectrogram(x.white, x.fs)
    P = P[(f >= x.fmin) & (f <= fmax)]
    keep = (t > x.valid.start / x.fs) & (t < x.valid.stop / x.fs)
    e = np.where(P > 4.0, P - 4.0, 0).sum(axis=0)[keep]
    return t[keep], ndimage.uniform_filter1d(e, 7) * 7


def excess_power_search(h: Filtered, l: Filtered, step_s: float = 0.1) -> dict:
    t, a = excess_power_track(h)
    _, b = excess_power_track(l)
    dt = t[1] - t[0]
    lag = max(1, round(lag_for(h, l) / dt))
    comb = np.minimum(a, _windowed_max(b, lag))  # both detectors must be loud
    i = int(np.argmax(comb))
    shifts = np.arange(max(1, int(step_s / dt)), len(a) - int(step_s / dt), max(1, int(step_s / dt)))
    a2, b2 = a.copy(), b.copy()
    w = int(0.2 / dt)
    a2[max(0, i - w): i + w] = 0
    b2[max(0, i - w): i + w] = 0
    bm = _windowed_max(b2, lag)
    bg = np.array([np.minimum(a2, np.roll(bm, s)).max() for s in shifts])
    louder = int(np.sum(bg >= comb[i]))
    return {
        "statistic": float(comb[i]), "time": float(t[i]), "slides": len(bg), "louder_slides": louder,
        "false_alarm_probability": (1 + louder) / (1 + len(bg)),
    }


def fitted_model(det: Filtered, c: Coincidence, ti: float) -> np.ndarray:
    """Best template with least-squares amplitude and phase at time ti (frequency domain)."""
    t = det.template(*c.params)
    i = int(round(ti * det.fs))
    amp = det.snr(t)[i] / det.sigma(t)
    return amp * t * np.exp(-2j * np.pi * det.f * i / det.fs)


def residual_coherence(h: Filtered, l: Filtered, c: Coincidence, window_s: float = 0.2) -> dict:
    """Maximum |H1-L1 correlation| of template-subtracted data, against off-source windows."""
    res = []
    for det, ti in ((h, c.time_h), (l, c.time_l)):
        model = fitted_model(det, c, ti)
        data = np.fft.irfft(det.d * det.fs - model * det.fs, det.n)
        res.append(whiten(data, det.fs, det.S, det.fmin, 400))
    a, b = res
    w, lag = int(window_s * h.fs), int(lag_for(h, l) * h.fs)

    def corr(start: int) -> float:
        x = a[start: start + w]
        return max(
            abs(float(np.dot(x, y) / np.sqrt(np.dot(x, x) * np.dot(y, y))))
            for s in range(-lag, lag + 1, 2)
            for y in (b[start + s: start + s + w],)
        )

    on = corr(int(c.time_h * h.fs) - int(0.75 * w))
    off = [corr(s) for s in range(h.valid.start, h.valid.stop - w, w)
           if abs(s / h.fs - c.time_h) > 1.0]
    louder = int(np.sum(np.array(off) >= on))
    return {
        "correlation": on, "off_source_windows": len(off), "off_source_median": float(np.median(off)),
        "p_value": (1 + louder) / (1 + len(off)),
    }
