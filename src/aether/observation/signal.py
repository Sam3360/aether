"""Strain loading, data-quality checks, PSD estimation, whitening and spectrograms."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import h5py
import numpy as np
from scipy import signal, stats


class DataError(Exception):
    """Data is missing, corrupt or unusable. Never substituted with synthetic values."""


@dataclass
class Strain:
    data: np.ndarray
    fs: float
    gps_start: float
    detector: str
    dq_ok: bool | None = None  # None means the file carried no flag: unknown, not good
    hw_injection: bool | None = None
    warnings: list[str] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return len(self.data) / self.fs


def load_strain(path: Path, max_samples: int = 4096 * 4096) -> Strain:
    try:
        with h5py.File(path, "r") as h:
            ds = h["strain/Strain"]
            if ds.shape[0] > max_samples:
                raise DataError(f"{path.name}: {ds.shape[0]} samples exceeds the configured memory limit")
            data = np.asarray(ds[:], dtype=float)
            fs = 1.0 / float(ds.attrs["Xspacing"])
            out = Strain(data, fs, float(h["meta/GPSstart"][()]), h["meta/Detector"][()].decode())
            for group, mask, names in (("simple", "DQmask", "DQShortnames"), ("injections", "Injmask", "InjShortnames")):
                key = f"quality/{group}"
                if key not in h:
                    out.warnings.append(f"no {group} quality flags in file")
                    continue
                bits = np.asarray(h[f"{key}/{mask}"][:])
                labels = [n.decode() for n in h[f"{key}/{names}"][:]]
                has = lambda n: n in labels and bool(np.all(bits & (1 << labels.index(n))))  # noqa: E731
                if group == "simple":
                    out.dq_ok = all(has(n) for n in ("DATA", "CBC_CAT1", "CBC_CAT2"))
                else:
                    out.hw_injection = not has("NO_CBC_HW_INJ")
    except (OSError, KeyError) as exc:
        raise DataError(f"cannot read strain file {path.name}: {exc}") from exc
    if len(data) < 16 * fs:
        raise DataError("at least 16 s of strain is required")
    if not np.all(np.isfinite(data)):
        raise DataError(f"{path.name}: strain contains NaN or infinite samples")
    if np.std(data) == 0:
        raise DataError(f"{path.name}: strain is constant")
    return out


def psd(x: np.ndarray, fs: float, seg_s: float = 4.0) -> tuple[np.ndarray, np.ndarray]:
    """Median-averaged Welch PSD. Assumes noise is roughly stationary over the segment."""
    return signal.welch(x, fs, window="hann", nperseg=int(seg_s * fs), average="median")


def psd_on_grid(x: np.ndarray, fs: float, seg_s: float = 4.0) -> np.ndarray:
    f, p = psd(x, fs, seg_s)
    return np.interp(np.fft.rfftfreq(len(x), 1 / fs), f, p)


def whiten(x: np.ndarray, fs: float, S: np.ndarray, fmin: float, fmax: float) -> np.ndarray:
    """Whiten and band-limit; in-band white noise has approximately unit variance."""
    f = np.fft.rfftfreq(len(x), 1 / fs)
    X = np.fft.rfft(x * signal.windows.tukey(len(x), 1 / len(x) * fs))
    band = (f >= fmin) & (f <= fmax)
    W = np.where(band, X / np.sqrt(S * fs / 2), 0)
    return np.fft.irfft(W, len(x)) / np.sqrt(band.sum() / len(f))


def spectrogram(white: np.ndarray, fs: float, win_s: float = 1 / 16) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """STFT power normalised per frequency bin by its median (noise alone has median ln 2)."""
    n = int(win_s * fs)
    f, t, Z = signal.stft(white, fs, window="hann", nperseg=n, noverlap=3 * n // 4, boundary=None, padded=False)
    P = np.abs(Z) ** 2
    P /= np.median(P, axis=1, keepdims=True) / np.log(2) + 1e-30
    return f, t, P


def noise_statistics(white: np.ndarray, fs: float, edge_s: float = 4.0) -> dict[str, float]:
    """Gaussianity and stationarity diagnostics of whitened data (edges excluded)."""
    core = white[int(edge_s * fs):-int(edge_s * fs)]
    z = (core - core.mean()) / core.std()
    rms = np.array([c.std() for c in np.array_split(core, max(4, int(len(core) / fs)))])
    ks = stats.kstest(z[:: 8], "norm")  # decimated: neighbouring samples are correlated
    return {
        "std": float(core.std()),
        "excess_kurtosis": float(stats.kurtosis(z)),
        "ks_statistic": float(ks.statistic),
        "ks_pvalue_approx": float(ks.pvalue),
        "rms_variation": float(rms.std() / rms.mean()),
    }
