import shutil
from pathlib import Path

import h5py
import numpy as np
import pytest
import requests

from aether.core.config import Config
from aether.core.engine import Engine
from aether.data.gwosc import GWOSC
from aether.storage.db import Database

FIX = Path(__file__).parent / "fixtures"


class Response:
    def __init__(self, status=200, body=None, content=b"", headers=None, text=""):
        self.status_code, self.body, self.content, self.headers, self.text = status, body, content, headers or {}, text

    def json(self):
        if self.body is None:
            raise ValueError("not JSON")
        return self.body

    def iter_content(self, _):
        yield self.content

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


class Session:
    """Scripted transport. With no script, behaves like a dead network."""

    def __init__(self, *responses):
        self.responses = list(responses)

    def get(self, url, **kw):
        if not self.responses:
            raise requests.ConnectionError("network down (test)")
        return self.responses.pop(0)


@pytest.fixture
def engine(tmp_path):
    cfg = Config(home=tmp_path, literature=False, injections=4, noise_trials=2, retry_base_seconds=0.0,
                 request_interval_seconds=0.0, max_retries=1, autonomous=False, isolate_tasks=False)
    db = Database(cfg.db_path)
    yield Engine(cfg, db, GWOSC(Session(), interval=0))
    db.close()


def write_noise(path: Path, detector: str, seed: int, flags: bool = True) -> None:
    """SIMULATED Gaussian noise in the GWOSC file layout, for controls only."""
    fs, n = 4096, 32 * 4096
    with h5py.File(path, "w") as h:
        ds = h.create_dataset("strain/Strain", data=np.random.default_rng(seed).standard_normal(n) * 1e-21)
        ds.attrs["Xspacing"] = 1 / fs
        h["meta/GPSstart"] = 1000000000
        h["meta/Detector"] = detector
        if flags:  # simulated flags, so the search (not the DQ gate) decides the outcome
            h["quality/simple/DQmask"] = np.full(32, 127)
            h["quality/simple/DQShortnames"] = [b"DATA", b"CBC_CAT1", b"CBC_CAT2"]
            h["quality/injections/Injmask"] = np.full(32, 31)
            h["quality/injections/InjShortnames"] = [b"NO_CBC_HW_INJ"]


@pytest.fixture
def noise_dir(tmp_path):
    d = tmp_path / "noise"
    d.mkdir()
    write_noise(d / "H-H1_SIMULATED-32.hdf5", "H1", 1)
    write_noise(d / "L-L1_SIMULATED-32.hdf5", "L1", 2)
    return d


@pytest.fixture
def real_dir(tmp_path):
    d = tmp_path / "real"
    d.mkdir()
    for f in FIX.glob("[HL]-*1126259446-32.hdf5"):
        shutil.copy(f, d)
    return d
