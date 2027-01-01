"""Small standard-library client for the local API."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode


class Offline(Exception):
    pass


class ApiError(Exception):
    pass


class Client:
    def __init__(self, home: Path, port: int = 8765, timeout: float = 30):
        self.home, self.base, self.timeout = home, f"http://127.0.0.1:{port}/api/", timeout
        # loopback requests must never go through a system proxy
        self._open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

    def _token(self) -> str:
        try:
            return (self.home / "data" / "api.token").read_text().strip()
        except OSError as exc:
            raise Offline("no API token yet: start the API with 'aether serve'") from exc

    def call(self, path: str, body: dict | None = None, **query: object) -> object:
        url = self.base + path + (f"?{urlencode(query)}" if query else "")
        req = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                                     {"Authorization": f"Bearer {self._token()}", "Content-Type": "application/json"})
        try:
            with self._open(req, timeout=self.timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            try:
                message = json.load(exc)["error"]
            except (ValueError, KeyError):
                message = f"HTTP {exc.code}"
            raise ApiError(message) from exc
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise Offline(f"backend not reachable at {self.base}") from exc
