"""Configuration with defaults; a TOML file may override any key."""
from __future__ import annotations

import os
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
connect_timeout_seconds = 15.0
read_timeout_seconds = 120.0
request_retries = 3
catalogue_page_size = 50
# autonomous research
autonomous = true
max_experiments_per_day = 40
max_task_seconds = 1800
isolate_tasks = true           # run each experiment in a child process (enables the time limit)
min_free_disk_mb = 500
max_load_per_cpu = 2.0         # Linux/macOS only
literature_retry_hours = 24.0
backup_hours = 24.0
backup_keep = 7
data_dir = ""                  # default: <home>/data
# optional integrations (pip install "aether-research[integrations]")
neonprint = true               # coloured terminal output
whyfail = true                 # likely-cause explanations for failures
whyfail_locals = false         # let WhyFail inspect local variables (redacted)
memobox = true                 # searchable research memory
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
    connect_timeout_seconds: float = 15.0
    read_timeout_seconds: float = 120.0
    request_retries: int = 3
    catalogue_page_size: int = 50
    autonomous: bool = True
    max_experiments_per_day: int = 40
    max_task_seconds: int = 1800
    isolate_tasks: bool = True
    min_free_disk_mb: int = 500
    max_load_per_cpu: float = 2.0
    literature_retry_hours: float = 24.0
    backup_hours: float = 24.0
    backup_keep: int = 7
    data_dir: str = ""
    neonprint: bool = True
    whyfail: bool = True
    whyfail_locals: bool = False
    memobox: bool = True

    @property
    def data(self) -> Path:
        return Path(self.data_dir).expanduser() if self.data_dir else self.home / "data"

    @property
    def db_path(self) -> Path:
        return self.data / "aether.db"

    @property
    def raw_dir(self) -> Path:
        return self.data / "raw"

    @property
    def backup_dir(self) -> Path:
        return self.data / "backups"

    @property
    def journal_dir(self) -> Path:
        return self.home / "journal"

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
        for f in fields(cls):  # environment variables AETHER_<KEY> override the file
            value = os.environ.get(f"AETHER_{f.name.upper()}")
            if f.name == "home" or value is None:
                continue
            if f.type == "bool":
                if value.lower() not in ("true", "false", "1", "0"):
                    raise ValueError(f"AETHER_{f.name.upper()} must be true or false")
                raw[f.name] = value.lower() in ("true", "1")
            else:
                raw[f.name] = {"int": int, "float": float, "str": str}[str(f.type)](value)
        cfg = cls(home=home, **raw)
        if not 0 < cfg.alpha < 1 or cfg.archive_check_hours <= 0 or cfg.injections < 1:
            raise ValueError("invalid configuration value")
        return cfg
