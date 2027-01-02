"""Staged connectivity check so a failure can be located: DNS, connection, then an API answer."""
from __future__ import annotations

import socket
import time
from typing import Any, Callable

import requests

from .gwosc import classify

TARGETS = (("GWOSC", "gwosc.org", "https://gwosc.org/api/v2/runs"),
           ("GWOSC events", "gwosc.org",
            "https://gwosc.org/api/v2/event-versions?name-contains=GW150914&lastver=true"),
           ("arXiv", "export.arxiv.org", "https://export.arxiv.org/api/query?search_query=all:gravity&max_results=1"),
           ("Crossref", "api.crossref.org", "https://api.crossref.org/works?rows=1"))


def check(connect: float = 10, read: float = 20, session: Any = None, resolve=socket.getaddrinfo,
          on_start: Callable[[str], None] | None = None) -> list[dict]:
    session = session or requests.Session()
    out = []
    for name, host, url in TARGETS:
        row = {"service": name, "ok": False, "stage": "dns", "detail": "", "seconds": None}
        if on_start:
            on_start(name)
        start = time.monotonic()
        try:
            resolve(host, 443)
            row["stage"] = "request"
            r = session.get(url, timeout=(connect, read))
            row.update(stage="response", ok=r.status_code == 200, detail=f"HTTP {r.status_code}")
        except requests.RequestException as exc:
            error = classify(exc)
            row["detail"] = f"{type(error).__name__}: {str(error)[:200]}"
        except OSError as exc:
            row["detail"] = f"cannot resolve {host}: {exc}"
        row["seconds"] = round(time.monotonic() - start, 2)
        out.append(row)
    return out
