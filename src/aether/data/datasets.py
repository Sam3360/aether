"""Original data files: content-addressed, read-only, checksum-verified."""
from __future__ import annotations

import hashlib
import json
import shutil
import stat
from pathlib import Path

from ..observation.signal import DataError, load_strain
from ..storage.db import Database, new_id, now


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def used_bytes(raw_dir: Path) -> int:
    return sum(p.stat().st_size for p in raw_dir.glob("*") if p.is_file()) if raw_dir.exists() else 0


def register(db: Database, raw_dir: Path, file: Path, event: str, source: str, verified_origin: bool) -> str:
    """Validate, copy and record a strain file. Returns the existing id for duplicates."""
    digest = sha256(file)
    if row := db.one("SELECT id FROM datasets WHERE sha256=?", digest):
        return row["id"]
    s = load_strain(file)
    raw_dir.mkdir(parents=True, exist_ok=True)
    dest = raw_dir / f"{digest[:12]}_{file.name}"
    if not dest.exists():
        shutil.copyfile(file, dest)
        dest.chmod(stat.S_IREAD)
    did = new_id("DS")
    meta = {"gps_start": s.gps_start, "fs": s.fs, "duration": s.duration, "original_name": file.name}
    db.run("INSERT INTO datasets VALUES(?,?,?,?,?,?,?,?,?,?)", did, event, s.detector, str(dest.resolve()), digest,
           source, int(verified_origin), now(), dest.stat().st_size, json.dumps(meta))
    return did


def verified_path(row: dict) -> Path:
    path = Path(row["path"])
    if not path.exists():
        raise DataError(f"dataset {row['id']} is missing from disk: {path}")
    if sha256(path) != row["sha256"]:
        raise DataError(f"dataset {row['id']} failed its checksum: file changed since retrieval")
    return path
