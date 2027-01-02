"""Real GW150914 strain, reference waveform, analytic GR results and simulated controls."""
import h5py
import numpy as np
import pytest
from conftest import FIX
from scipy import signal as sps

from aether.observation import anomaly, signal
from aether.observation.waveforms import imr_waveform
from aether.theory import relativity
from aether.validation import validation


@pytest.fixture(scope="module")
def event():
    return [anomaly.Filtered(signal.load_strain(next(FIX.glob(f"{d[0]}-{d}_*1126259446-32.hdf5")))) for d in ("H1", "L1")]


@pytest.fixture(scope="module")
def found(event):
    return anomaly.matched_filter_search(*event, anomaly.template_bank())


def test_waveform_matches_independent_reference(event):
    """IMRPhenomA coefficients checked against the tutorial's SEOBNRv2 template."""
    h = event[0]
    with h5py.File(FIX / "GW150914_4_template.hdf5") as f:
        ref = np.fft.rfft(f["template"][0] * sps.windows.tukey(h.n, 0.05))

    def match(m):
        t = imr_waveform(h.f, m, m)
        return np.abs(h._series(ref * np.conj(t) * h.inv)).max() / (h.sigma(ref) * h.sigma(t))

    assert max(match(m) for m in np.arange(30, 41, 1.0)) > 0.95


def test_reproduces_gw150914(event, found):
    assert abs(event[0].s.gps_start + found.merger_time - 1126259462.44) < 0.05
    assert 18 < found.statistic < 27  # published network SNR is about 24
    assert abs(found.time_h - found.time_l) <= anomaly.LAG_S
    assert found.louder_slides == 0


def test_excess_power_sees_gw150914_without_templates(event, found):
    ep = anomaly.excess_power_search(*event)
    assert ep["false_alarm_probability"] < 0.01 and abs(ep["time"] - found.merger_time) < 0.3


def test_injection_recovery_detects_loud_and_misses_weak(event, found):
    loud = validation.injection_recovery(*event, 20, found.background_max, 4, 1, found.merger_time)
    weak = validation.injection_recovery(*event, 3, found.background_max, 4, 1, found.merger_time)
    assert loud["efficiency"] == 1 and weak["efficiency"] <= 0.25


def test_noise_only_is_not_a_validated_discovery(event):
    result = validation.noise_control(*event, alpha=0.02, trials=5, seed=7)
    assert result["simulated"] and result["false_alarms"] <= 1


def test_whitening_and_spectrum():
    fs, n = 4096, 32 * 4096
    x = np.random.default_rng(0).standard_normal(n)
    white = signal.whiten(x, fs, signal.psd_on_grid(x, fs), 30, 1024)
    assert abs(white[4 * fs:-4 * fs].std() - 1) < 0.05
    tone = np.sin(2 * np.pi * 100 * np.arange(n) / fs)
    f, p = signal.psd(tone, fs)
    assert f[np.argmax(p)] == 100


def test_chisq_penalises_a_glitch(event):
    h = event[0]
    data = h.s.data.copy()
    data[10 * 4096] += 3e-18  # simulated single-sample glitch
    g = anomaly.Filtered(signal.Strain(data, h.fs, h.s.gps_start, "H1"))
    t = g.template(35, 35)
    z = np.abs(g.snr(t))[9 * 4096: 11 * 4096]
    i = int(np.argmax(z)) + 9 * 4096
    assert anomaly.reweighted(z.max(), g.reduced_chisq(t, i)) < 0.5 * z.max()


def test_benjamini_hochberg():
    assert validation.benjamini_hochberg([0.001, 0.04, 0.9], 0.05) == [True, False, False]


@pytest.mark.parametrize("model", list(relativity.REGISTRY))
def test_models_match_reference_solutions(model):
    checks = relativity.validate_model(model)
    assert all(c["passed"] for c in checks), checks
