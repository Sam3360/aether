"""IMRPhenomA-style non-spinning inspiral-merger-ringdown waveform.

Source: Ajith et al., "A template bank for gravitational waveforms from coalescing
binary black holes" (Phys. Rev. D 77, 104017). Coefficients were transcribed by hand
and are therefore checked empirically by the test suite (match against an independent
SEOBNRv2 reference template), not assumed correct. Limitations: no spin, precession,
eccentricity, higher modes or calibration uncertainty.
"""
from __future__ import annotations

import numpy as np

MSUN_S = 4.925490947e-6  # G*Msun/c^3 in seconds

_TRANSITIONS = {
    "merge": (2.9740e-1, 4.4810e-2, 9.5560e-2),
    "ring": (5.9411e-1, 8.9794e-2, 1.9111e-1),
    "sigma": (5.0801e-1, 7.7515e-2, 2.2369e-2),
    "cut": (8.4845e-1, 1.2848e-1, 2.7299e-1),
}
_PHASE = {
    0: (1.7516e-1, 7.9483e-2, -7.2390e-2),
    2: (-5.1571e1, -1.7595e1, 1.3253e1),
    3: (6.5866e2, 1.7803e2, -1.5972e2),
    4: (-3.9031e3, -7.7493e2, 8.8195e2),
    6: (-2.4874e4, -1.4892e3, 4.4588e3),
    7: (2.5196e4, 3.3970e2, -3.9573e3),
}


def imr_waveform(freqs: np.ndarray, m1: float, m2: float, f_low: float = 30.0) -> np.ndarray:
    """Frequency-domain strain (numpy rfft sign convention, fixed by the reference-template test), arbitrary amplitude, merger near t=0."""
    if m1 <= 0 or m2 <= 0:
        raise ValueError("component masses must be positive")
    total = (m1 + m2) * MSUN_S
    eta = m1 * m2 / (m1 + m2) ** 2
    f = {k: (a * eta**2 + b * eta + c) / (np.pi * total) for k, (a, b, c) in _TRANSITIONS.items()}
    out = np.zeros(freqs.shape, dtype=complex)
    band = (freqs >= f_low) & (freqs < f["cut"])
    x = freqs[band]
    lorentz = f["sigma"] / (2 * np.pi * ((x - f["ring"]) ** 2 + f["sigma"] ** 2 / 4))
    w = (np.pi * f["sigma"] / 2) * (f["ring"] / f["merge"]) ** (-2 / 3)
    amp = np.where(
        x < f["merge"], (x / f["merge"]) ** (-7 / 6),
        np.where(x < f["ring"], (x / f["merge"]) ** (-2 / 3), w * lorentz),
    )
    v = (np.pi * total * x) ** (1 / 3)
    phase = sum((a * eta**2 + b * eta + c) * v ** (k - 5) for k, (a, b, c) in _PHASE.items()) / eta
    out[band] = amp * np.exp(1j * phase)
    return out


def taylorf2_aligned(freqs: np.ndarray, m1: float, m2: float, chi: float = 0.0, f_low: float = 30.0) -> np.ndarray:
    """TaylorF2 stationary-phase inspiral: 3.5PN non-spinning phase plus the 1.5PN spin-orbit term.

    Approximations: both spins aligned with the orbit and equal (chi1 = chi2 = chi); spin-spin and
    higher-order spin terms omitted; Newtonian amplitude; ends at the Schwarzschild ISCO, so there is
    NO merger or ringdown. Useful only where the inspiral dominates the band (total mass below about
    35 Msun). See Buonanno et al., Phys. Rev. D 80, 084043 for the TaylorF2 family.
    """
    if m1 <= 0 or m2 <= 0 or not -1 < chi < 1:
        raise ValueError("masses must be positive and |chi| < 1")
    total = (m1 + m2) * MSUN_S
    eta = m1 * m2 / (m1 + m2) ** 2
    band = (freqs >= f_low) & (freqs < 1 / (6**1.5 * np.pi * total))
    x = freqs[band]
    v = (np.pi * total * x) ** (1 / 3)
    euler, v_isco = 0.5772156649015329, 6**-0.5
    beta = (113 / 12 - 19 * eta / 3) * chi
    series = (
        1
        + (20 / 9) * (743 / 336 + 11 * eta / 4) * v**2
        + (4 * beta - 16 * np.pi) * v**3
        + 10 * (3058673 / 1016064 + 5429 * eta / 1008 + 617 * eta**2 / 144) * v**4
        + np.pi * (38645 / 756 - 65 * eta / 9) * (1 + 3 * np.log(v / v_isco)) * v**5
        + (11583231236531 / 4694215680 - 640 * np.pi**2 / 3 - 6848 * euler / 21 - 6848 * np.log(4 * v) / 21
           + (-15737765635 / 3048192 + 2255 * np.pi**2 / 12) * eta + 76055 * eta**2 / 1728
           - 127825 * eta**3 / 1296) * v**6
        + np.pi * (77096675 / 254016 + 378515 * eta / 1512 - 74045 * eta**2 / 756) * v**7
    )
    out = np.zeros(freqs.shape, dtype=complex)
    out[band] = x ** (-7 / 6) * np.exp(-1j * 3 / (128 * eta) * v**-5 * series)
    return out
