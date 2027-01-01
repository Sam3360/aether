"""Small standard-library client for the local API."""
from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

from ..core.config import Config


class Offline(Exception):
    pass


class ApiError(Exception):
    pass


class Client:
    def __init__(self, home: Path, port: int = 8765, timeout: float = 30, url: str | None = None,
                 token_file: Path | None = None, cafile: str | None = None):
        if url and not (url.startswith("https://") or url.startswith("http://127.0.0.1")
                        or url.startswith("http://localhost")):
            raise ValueError("remote connections must use https://")
        self.home, self.timeout = home, timeout
        self.base = (url.rstrip("/") if url else f"http://127.0.0.1:{port}") + "/api/"
        self.token_file = token_file or Config.load(home).data / "api.token"
        handlers: list = [urllib.request.ProxyHandler({})] if "//127.0.0.1" in self.base or "//localhost" in self.base else []
        if cafile:
            handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=cafile)))
        self._open = urllib.request.build_opener(*handlers).open

    def _token(self) -> str:
        try:
            return self.token_file.read_text().strip()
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
