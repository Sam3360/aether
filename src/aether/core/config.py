"""Configuration with defaults; a TOML file may override any key."""
from __future__ import annotations

import sys
from dataclasses import dataclass, fields
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

TEMPLATE = """# AETHER configuration. All keys are optional.
archive_check_hours = 6.0
new_events_per_scan = 2        # downloads queued per scan, to stay polite to GWOSC
alpha = 0.02                   # time-slide false-alarm probability to become a CANDIDATE
injections = 20
noise_trials = 6
seed = 20150914
max_disk_mb = 2000
max_samples = 16777216         # memory guard: largest strain file analysed
idle_seconds = 30.0
pause_seconds = 1.0            # pause between tasks (CPU duty-cycle limit)
max_retries = 4
retry_base_seconds = 60.0
request_interval_seconds = 1.0
literature = true
"""


@dataclass
class Config:
    home: Path = Path(".")
    archive_check_hours: float = 6.0
    new_events_per_scan: int = 2
    alpha: float = 0.02
    injections: int = 20
    noise_trials: int = 6
    seed: int = 20150914
    max_disk_mb: int = 2000
    max_samples: int = 16777216
    idle_seconds: float = 30.0
    pause_seconds: float = 1.0
    max_retries: int = 4
    retry_base_seconds: float = 60.0
    request_interval_seconds: float = 1.0
    literature: bool = True

    @property
    def db_path(self) -> Path:
        return self.home / "data" / "aether.db"

    @property
    def raw_dir(self) -> Path:
        return self.home / "data" / "raw"

    @property
    def report_dir(self) -> Path:
        return self.home / "reports"

    @classmethod
    def load(cls, home: Path) -> "Config":
        path = home / "config.toml"
        raw = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        known = {f.name for f in fields(cls)} - {"home"}
        if unknown := set(raw) - known:
            raise ValueError(f"unknown configuration keys: {', '.join(sorted(unknown))}")
        cfg = cls(home=home, **raw)
        if not 0 < cfg.alpha < 1 or cfg.archive_check_hours <= 0 or cfg.injections < 1:
            raise ValueError("invalid configuration value")
        return cfg
