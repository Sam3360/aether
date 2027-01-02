"""GWOSC API v2 client. Failures raise; nothing is ever substituted for missing data."""
from __future__ import annotations

import os
import random
import re
import time
from pathlib import Path
from typing import Any, Callable

import requests

BASE = "https://gwosc.org/api/v2"


class NetworkError(Exception):
    """Temporary transport or server failure: worth retrying."""


class Unreachable(NetworkError):
    """DNS, routing, TLS or refused connection."""


class ConnectTimeout(NetworkError):
    pass


class ReadTimeout(NetworkError):
    """Connected, but the server did not send data in time."""


class ServerError(NetworkError):
    """HTTP 429 or 5xx."""


class ArchiveError(Exception):
    """The archive answered, but not with something usable."""


class HTTPStatusError(ArchiveError):
    pass


class InvalidResponse(ArchiveError):
    pass


def classify(exc: Exception) -> NetworkError:
    if isinstance(exc, requests.exceptions.ConnectTimeout):
        return ConnectTimeout(f"connection timed out: {exc}")
    if isinstance(exc, requests.exceptions.ReadTimeout):
        return ReadTimeout(f"read timed out: {exc}")
    if isinstance(exc, requests.exceptions.ConnectionError):
        return Unreachable(f"network unavailable: {exc}")
    return NetworkError(f"transport error: {exc}")


class GWOSC:
    def __init__(self, session: Any = None, interval: float = 1.0, timeout: float = 120, connect_timeout: float = 15,
                 retries: int = 0, backoff: float = 2.0, page_size: int = 50,
                 sleep: Callable[[float], None] = time.sleep):
        self.session = session or requests.Session()
        self.interval, self.timeout, self._last = interval, (connect_timeout, timeout), 0.0
        self.retries, self.backoff, self.page_size, self.sleep = retries, backoff, page_size, sleep

    def _get(self, url: str, ok: tuple[int, ...] = (200,), **kw: Any) -> Any:
        """One request with bounded retries: exponential backoff, jitter, Retry-After respected."""
        for attempt in range(self.retries + 1):
            self.sleep(max(0.0, self._last + self.interval - time.monotonic()))
            self._last = time.monotonic()
            wait = self.backoff * 2**attempt * random.uniform(0.5, 1.5)
            try:
                r = self.session.get(url, timeout=self.timeout, **kw)
            except requests.RequestException as exc:
                error: NetworkError = classify(exc)
            else:
                if r.status_code in ok:
                    return r
                if r.status_code != 429 and r.status_code < 500:
                    raise HTTPStatusError(f"GWOSC returned HTTP {r.status_code} for {url}")
                error = ServerError(f"GWOSC returned HTTP {r.status_code}")
                after = r.headers.get("Retry-After", "")
                if after.isdigit():
                    wait = min(float(after), 120.0)
            if attempt < self.retries:
                self.sleep(wait)
        raise error

    def find(self, name: str) -> dict:
        """One event by name, without downloading the whole catalogue."""
        url = f"{BASE}/event-versions?name-contains={name}&lastver=true&include-default-parameters=true"
        for e in self._parse(self._pages(url, 5)):
            if e["name"] == name:
                return e
        raise ArchiveError(f"{name} is not in the returned event list")

    def _pages(self, url: str, max_pages: int = 100) -> list[dict]:
        out: list[dict] = []
        for _ in range(max_pages):
            try:
                body = self._get(url).json()
                out += body["results"]
                url = body["next"]
            except (ValueError, KeyError, TypeError) as exc:
                raise InvalidResponse(f"unexpected GWOSC response: {exc}") from exc
            if not url:
                return out
        raise ArchiveError("pagination limit reached; catalogue would be incomplete")

    def events(self) -> list[dict]:
        """Latest version of every event, with published default parameters where GWOSC gives them."""
        url = f"{BASE}/event-versions?lastver=true&include-default-parameters=true&pagesize={self.page_size}"
        return self._parse(self._pages(url))

    def _parse(self, entries: list[dict]) -> list[dict]:
        latest: dict[str, dict] = {}
        for e in entries:
            vid = e.get("shortName") or (f"{e['name']}-v{e['version']}" if "name" in e and "version" in e else None)
            if not vid:
                raise InvalidResponse("event entry lacks an identifier; API format may have changed")
            name, _, v = vid.rpartition("-v")
            version = int(v) if v.isdigit() else 0
            if name not in latest or version > latest[name]["version"]:
                params = {}
                for q in e.get("default_parameters") or []:
                    if q.get("name") in ("chirp_mass_source", "chi_eff"):
                        params[q["name"]] = {"best": q.get("best"), "upper": q.get("upper_error"),
                                             "lower": q.get("lower_error")}
                        if None in params[q["name"]].values():
                            del params[q["name"]]
                    elif "name" in q:
                        params[q["name"]] = q.get("best")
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

    def usable_strain_files(self, name: str, version_id: str) -> tuple[str, dict[str, str]]:
        """(version used, {detector: url}) for the newest version that has 32 s files for two detectors.

        The newest version of an event is often a re-analysis whose strain is only in bulk observing-run
        files, while the dedicated 32 s files stay attached to an earlier version.
        """
        files = self.strain_files(version_id)
        if len(files) >= 2:
            return version_id, files
        tried = [version_id]
        listed = self._pages(f"{BASE}/event-versions?name-contains={name}")
        others = {e.get("shortName") for e in listed if e.get("name") == name}
        number = version_id.rpartition("-v")[2]
        others |= {f"{name}-v{k}" for k in range(1, int(number) if number.isdigit() else 1)}
        for vid in sorted((v for v in others if v and v != version_id),
                          key=lambda v: int(v.rpartition("-v")[2]) if v.rpartition("-v")[2].isdigit() else 0,
                          reverse=True):
            tried.append(vid)
            try:
                files = self.strain_files(vid)
            except HTTPStatusError:
                continue  # that version number does not exist
            if len(files) >= 2:
                return vid, files
        raise ArchiveError(f"{name}: no version offers 32 s 4 kHz HDF5 files for two detectors (tried "
                           f"{', '.join(tried)}). It may only be in 4096 s bulk files, which AETHER cannot use yet.")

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
            raise classify(exc) from exc
        if size == 0 or (total is not None and size != total):
            raise NetworkError(f"truncated download ({size} of {total} bytes); will resume")
        os.replace(part, dest)
        return dest
