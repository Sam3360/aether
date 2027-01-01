"""NeonPrint: coloured terminal output. Presentation only; records stay in SQLite."""
from __future__ import annotations

import os
import sys

_COLOUR = {"SUCCESS": "green", "VALIDATED_CANDIDATE": "green", "NO_ANOMALY": "cyan", "CANDIDATE": "yellow",
           "INCONCLUSIVE": "yellow", "REQUIRES_REVIEW": "magenta", "FAILED": "red", "ERROR": "red",
           "WARNING": "yellow", "INFO": "cyan", "PASS": "green", "FAIL": "red"}


def style(text: str, state: str, enabled: bool = True, stream=None) -> str:
    stream = stream or sys.stdout
    colour = _COLOUR.get(state)
    # neonprint wraps stdout on import (colorama), so only import it for a real terminal
    if not enabled or not colour or "NO_COLOR" in os.environ or not getattr(stream, "isatty", lambda: False)():
        return text
    try:
        from neonprint import text as neon
        return getattr(neon(text), colour)().bold().build()
    except Exception:
        return text


def show(text: str, state: str = "", enabled: bool = True) -> None:
    print(style(text, state, enabled), flush=True)
