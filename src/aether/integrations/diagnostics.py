"""WhyFail: a likely-cause explanation stored beside, never instead of, the original traceback."""
from __future__ import annotations

from . import redact


def explain(exc: BaseException, enabled: bool = True, include_locals: bool = False) -> str | None:
    if not enabled:
        return None
    try:
        import whyfail
        diagnostic = whyfail.explain(exc, include_locals=include_locals, max_render_chars=200)
        return redact(whyfail.format_diagnostic(diagnostic, color=False))[:6000]
    except Exception:  # diagnostics must never break the engine; the traceback is already recorded
        return None
