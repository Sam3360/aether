"""Optional adapters for NeonPrint, WhyFail and MemoBox. The science never imports them directly.

Every adapter degrades to a plain behaviour if its library is missing, disabled or raises.
"""
from __future__ import annotations

import os
import re

_SECRET = re.compile(r"(?i)(bearer\s+|(?:token|api[_-]?key|password|secret)[\"']?\s*[=:]\s*[\"']?)[^\s\"'&,}]+")


def redact(text: str) -> str:
    """Applied to everything AETHER logs or remembers, with or without WhyFail."""
    for name, value in os.environ.items():
        if len(value) >= 8 and re.search(r"(?i)(token|key|secret|password)", name):
            text = text.replace(value, "[redacted]")
    return _SECRET.sub(r"\1[redacted]", text)
