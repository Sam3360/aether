"""Loopback-only JSON API with a per-project bearer token."""
from __future__ import annotations

import json
import os
import secrets
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from ..core.config import Config
from ..core.scheduler import Lock
from ..observation.signal import DataError
from ..storage.db import Database
from . import series, service

HOST = "127.0.0.1"


def token_for(home: Path) -> str:
    path = home / "data" / "api.token"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(secrets.token_urlsafe(32))
    return path.read_text().strip()


def route(cfg: Config, db: Database, method: str, parts: list[str], query: dict, body: dict) -> object:
    head, rest = (parts[0] if parts else ""), parts[1:]
    if method == "POST":
        if head == "engine" and len(rest) == 1:
            return service.command(cfg, db, rest[0])
        if head == "tasks" and not rest:
            return service.submit(cfg, db, body)
    elif head == "status":
        return service.status(cfg, db)
    elif head == "overview":
        return service.overview(cfg, db)
    elif head == "experiments":
        if not rest:
            return service.experiments(db)
        if len(rest) == 1:
            return service.experiment(db, rest[0])
        if rest[1] == "series":
            return series.observation(cfg, service.experiment(db, rest[0]))
    elif head == "hypotheses":
        if not rest:
            return service.hypothesis_list(db)
        try:
            return service.hypotheses.history(db, rest[0])
        except KeyError:
            raise service.NotFound(f"no hypothesis {rest[0]}") from None
    elif head == "timeline":
        return service.timeline(db)
    elif head == "reports" and len(rest) == 1:
        return service.report(cfg, db, rest[0])
    elif head == "datasets":
        return service.datasets_by_event(db)
    elif head == "models":
        return service.models()
    elif head == "preview":
        return series.theory(query.get("model", ""), float(query.get("param", 0)), float(query.get("b", 6)))
    elif head == "config":
        return service.config_view(cfg)
    raise service.NotFound("no such endpoint")


def make_server(cfg: Config, port: int) -> ThreadingHTTPServer:
    token = token_for(cfg.home)
    Database(cfg.db_path).close()

    class Handler(BaseHTTPRequestHandler):
        timeout = 30

        def log_message(self, *args: object) -> None:
            pass

        def _reply(self, code: int, value: object) -> None:
            data = json.dumps(value, allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _handle(self, method: str) -> None:
            host = self.headers.get("Host", "").rsplit(":", 1)[0]
            auth = self.headers.get("Authorization", "")
            if host not in (HOST, "localhost"):  # blocks DNS rebinding
                return self._reply(403, {"error": "forbidden host"})
            if not secrets.compare_digest(auth.encode(), f"Bearer {token}".encode()):
                return self._reply(401, {"error": "missing or wrong token"})
            db = None
            try:
                body = {}
                if method == "POST":
                    size = int(self.headers.get("Content-Length", 0))
                    if not 0 <= size <= 65536:
                        return self._reply(413, {"error": "request too large"})
                    body = json.loads(self.rfile.read(size) or b"{}")
                    if not isinstance(body, dict):
                        raise ValueError("body must be a JSON object")
                url = urlparse(self.path)
                parts = [p for p in url.path.split("/") if p]
                if parts[:1] != ["api"]:
                    raise service.NotFound("no such endpoint")
                db = Database(cfg.db_path)
                query = {k: v[0] for k, v in parse_qs(url.query).items()}
                self._reply(200, route(cfg, db, method, parts[1:], query, body))
            except service.NotFound as exc:
                self._reply(404, {"error": str(exc)})
            except (service.Conflict, DataError) as exc:
                self._reply(409, {"error": str(exc)})
            except (ValueError, ArithmeticError) as exc:
                self._reply(400, {"error": str(exc)})
            except Exception as exc:
                traceback.print_exc()
                self._reply(500, {"error": f"{type(exc).__name__}: {exc}"})
            finally:
                if db:
                    db.close()

        def do_GET(self) -> None:
            self._handle("GET")

        def do_POST(self) -> None:
            self._handle("POST")

    return ThreadingHTTPServer((HOST, port), Handler)


def serve(cfg: Config, port: int) -> int:
    lock = Lock(cfg.home / "data" / "api.lock")
    if not lock.acquire():
        print("an API server is already running for this project", file=sys.stderr)
        return 1
    try:
        server = make_server(cfg, port)
        print(f"AETHER API on http://{HOST}:{port} (Ctrl+C stops the API only, not research)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
    finally:
        lock.release()
    return 0
