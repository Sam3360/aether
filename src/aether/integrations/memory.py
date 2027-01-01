"""MemoBox: searchable research context. It is a recall aid, never evidence.

Nothing in the engine reads a number, status or verdict from here. The journal in SQLite is the
permanent record; this file can be deleted without losing research.
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from . import redact

LIMIT = 2000  # MemoBox rewrites its whole JSON file on every write, so keep it bounded


class Memory:
    def __init__(self, path: Path, enabled: bool = True):
        self.path, self.brain, self.problem = path, None, None
        if not enabled:
            self.problem = "disabled in configuration"
            return
        try:
            from memobox import Brain
            self._guard()
            self.brain = Brain(path)
        except Exception as exc:
            self.problem = f"MemoBox unavailable: {type(exc).__name__}: {exc}"

    @property
    def available(self) -> bool:
        return self.brain is not None

    def _guard(self) -> None:
        """MemoBox reads a corrupt file as empty and would overwrite it, so set it aside first."""
        if self.path.exists():
            try:
                if not isinstance(json.loads(self.path.read_text(encoding="utf-8")), dict):
                    raise ValueError
            except ValueError:
                self.path.replace(self.path.with_name(f"{self.path.name}.corrupt-{int(time.time())}"))

    def remember(self, kind: str, ref: str, text: str) -> bool:
        if not self.brain:
            return False
        try:
            self._guard()
            key = f"{time.time_ns():020d}-{uuid.uuid4().hex[:6]}"  # unique: entries are never overwritten
            self.brain.remember(key, {"kind": kind, "ref": ref, "text": redact(text)[:1500]}, category=kind)
            entries = self.brain.all()
            for old in sorted(entries)[: max(0, len(entries) - LIMIT)]:
                self.brain.forget(old)
            return True
        except Exception as exc:
            self.problem = f"MemoBox write failed: {exc}"
            return False

    def search(self, query: str = "", limit: int = 30) -> list[dict]:
        """Newest first. MemoBox matches one substring, so each word is searched and hits ranked."""
        if not self.brain:
            return []
        try:
            self._guard()
            words = [w for w in query.split() if w]
            if not words:
                found = self.brain.all()
                keys = sorted(found, reverse=True)
            else:
                found, hits = {}, {}
                for w in words:
                    for k, v in self.brain.search(w).items():
                        found[k], hits[k] = v, hits.get(k, 0) + 1
                keys = sorted(found, key=lambda k: (hits[k], k), reverse=True)
            return [found[k] for k in keys[:limit]]
        except Exception as exc:
            self.problem = f"MemoBox read failed: {exc}"
            return []
