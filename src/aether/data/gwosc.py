"""GWOSC API v2 client. Failures raise; nothing is ever substituted for missing data."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import requests

BASE = "https://gwosc.org/api/v2"


class NetworkError(Exception):
    """Temporary transport or server failure: worth retrying."""


class ArchiveError(Exception):
    """The archive answered, but not with something usable."""


class GWOSC:
    def __init__(self, session: Any = None, interval: float = 1.0, timeout: float = 60):
        self.session = session or requests.Session()
        self.interval, self.timeout, self._last = interval, timeout, 0.0

    def _get(self, url: str, **kw: Any) -> Any:
        time.sleep(max(0.0, self._last + self.interval - time.monotonic()))
        self._last = time.monotonic()
        try:
            r = self.session.get(url, timeout=self.timeout, **kw)
        except requests.RequestException as exc:
            raise NetworkError(f"GWOSC request failed: {exc}") from exc
        if r.status_code == 429 or r.status_code >= 500:
            raise NetworkError(f"GWOSC returned HTTP {r.status_code}")
        if r.status_code != 200:
            raise ArchiveError(f"GWOSC returned HTTP {r.status_code} for {url}")
        return r

    def _pages(self, url: str, max_pages: int = 100) -> list[dict]:
        out: list[dict] = []
        for _ in range(max_pages):
            try:
                body = self._get(url).json()
                out += body["results"]
                url = body["next"]
            except (ValueError, KeyError, TypeError) as exc:
                raise ArchiveError(f"unexpected GWOSC response: {exc}") from exc
            if not url:
                return out
        raise ArchiveError("pagination limit reached; catalogue would be incomplete")

    def events(self) -> list[dict]:
        """Latest version of every event: [{name, version_id, gps}]."""
        latest: dict[str, dict] = {}
        for e in self._pages(f"{BASE}/event-versions"):
            vid = e.get("shortName") or (f"{e['name']}-v{e['version']}" if "name" in e and "version" in e else None)
            if not vid:
                raise ArchiveError("event entry lacks an identifier; API format may have changed")
            name, _, v = vid.rpartition("-v")
            version = int(v) if v.isdigit() else 0
            if name not in latest or version > latest[name]["version"]:
                latest[name] = {"name": name, "version": version, "version_id": vid, "gps": e.get("gps")}
        return sorted(latest.values(), key=lambda e: e["gps"] or 0, reverse=True)

    def strain_files(self, version_id: str) -> dict[str, str]:
        """{detector: url} for 32 s, 4 kHz HDF5 files of H1 and L1."""
        out = {}
        for f in self._pages(f"{BASE}/event-versions/{version_id}/strain-files"):
            if f.get("duration") == 32 and f.get("sample_rate_kHz") == 4 and f.get("file_format", "").upper().startswith("HDF"):
                out[f["detector"]] = f["download_url"]
        return {d: u for d, u in out.items() if d in ("H1", "L1")}

    def download(self, url: str, dest: Path, max_bytes: int) -> Path:
        """Atomic download: a partial file is removed and never presented as data."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_name(dest.name + ".part")
        r = self._get(url, stream=True)
        size = 0
        try:
            with open(part, "wb") as fh:
                for chunk in r.iter_content(1 << 16):
                    size += len(chunk)
                    if size > max_bytes:
                        raise ArchiveError("download exceeds the configured disk limit")
                    fh.write(chunk)
            expected = r.headers.get("Content-Length")
            encoded = r.headers.get("Content-Encoding")
            if size == 0 or (expected and not encoded and size != int(expected)):
                raise NetworkError(f"truncated download ({size} of {expected} bytes)")
            os.replace(part, dest)
        except requests.RequestException as exc:
            raise NetworkError(f"download interrupted: {exc}") from exc
        finally:
            part.unlink(missing_ok=True)
        return dest
