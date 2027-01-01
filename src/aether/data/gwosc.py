"""GWOSC API v2 client. Failures raise; nothing is ever substituted for missing data."""
from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any, Callable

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

    def _get(self, url: str, ok: tuple[int, ...] = (200,), **kw: Any) -> Any:
        time.sleep(max(0.0, self._last + self.interval - time.monotonic()))
        self._last = time.monotonic()
        try:
            r = self.session.get(url, timeout=self.timeout, **kw)
        except requests.RequestException as exc:
            raise NetworkError(f"GWOSC request failed: {exc}") from exc
        if r.status_code == 429 or r.status_code >= 500:
            raise NetworkError(f"GWOSC returned HTTP {r.status_code}")
        if r.status_code not in ok:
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
        """Latest version of every event, with published default parameters where GWOSC gives them."""
        latest: dict[str, dict] = {}
        for e in self._pages(f"{BASE}/event-versions?lastver=true&include-default-parameters=true&pagesize=100"):
            vid = e.get("shortName") or (f"{e['name']}-v{e['version']}" if "name" in e and "version" in e else None)
            if not vid:
                raise ArchiveError("event entry lacks an identifier; API format may have changed")
            name, _, v = vid.rpartition("-v")
            version = int(v) if v.isdigit() else 0
            if name not in latest or version > latest[name]["version"]:
                params = {q["name"]: q.get("best") for q in e.get("default_parameters") or [] if "name" in q}
                latest[name] = {"name": name, "version": version, "version_id": vid, "gps": e.get("gps"),
                                "params": params}
        return sorted(latest.values(), key=lambda e: e["gps"] or 0, reverse=True)

    def strain_files(self, version_id: str) -> dict[str, str]:
        """{detector: url} for 32 s, 4 kHz HDF5 files of H1, L1 and V1."""
        out = {}
        for f in self._pages(f"{BASE}/event-versions/{version_id}/strain-files"):
            if f.get("duration") == 32 and f.get("sample_rate_kHz") == 4 and f.get("file_format", "").upper().startswith("HDF"):
                out[f["detector"]] = f["download_url"]
        return {d: u for d, u in out.items() if d in ("H1", "L1", "V1")}

    def download(self, url: str, dest: Path, max_bytes: int,
                 progress: Callable[[int, int | None], None] | None = None) -> Path:
        """Resumable download. Bytes stay in <dest>.part until the length has been confirmed."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_name(dest.name + ".part")
        have = part.stat().st_size if part.exists() else 0
        # identity encoding keeps byte ranges and Content-Length meaningful
        headers = {"Accept-Encoding": "identity", **({"Range": f"bytes={have}-"} if have else {})}
        try:
            r = self._get(url, stream=True, headers=headers, ok=(200, 206, 416))
            if r.status_code == 416:  # our partial file is not a prefix of the remote one
                part.unlink(missing_ok=True)
                raise NetworkError("server rejected the resume range; restarting from zero")
            total: int | None = None
            if r.status_code == 206:
                m = re.match(r"bytes (\d+)-\d+/(\d+)", r.headers.get("Content-Range", ""))
                if not m or int(m.group(1)) != have:
                    part.unlink(missing_ok=True)
                    raise NetworkError("inconsistent resume response; restarting from zero")
                total = int(m.group(2))
            else:
                have = 0  # range ignored: start again
                if r.headers.get("Content-Length"):
                    total = int(r.headers["Content-Length"])
            size = have
            with open(part, "ab" if have else "wb") as fh:
                for chunk in r.iter_content(1 << 16):
                    size += len(chunk)
                    if size > max_bytes:
                        fh.close()
                        part.unlink(missing_ok=True)
                        raise ArchiveError("download exceeds the configured disk limit")
                    fh.write(chunk)
                    if progress:
                        progress(size, total)
        except requests.RequestException as exc:
            raise NetworkError(f"download interrupted: {exc}") from exc
        if size == 0 or (total is not None and size != total):
            raise NetworkError(f"truncated download ({size} of {total} bytes); will resume")
        os.replace(part, dest)
        return dest
