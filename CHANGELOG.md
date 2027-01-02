# Changelog

## 0.3.0
- Fixed: `import` said "queued" when nothing was queued; `start` processed 0 tasks without saying why.
- Added `queue`, `retry`, `netcheck`, `import --rerun`, a dashboard Queue page, and the lock holder's PID.
- GWOSC: connect/read timeouts, retries with backoff and jitter, Retry-After, typed errors. `verify-live`
  requests one event instead of the whole catalogue (0.2 fetched the catalogue twice).
- Science: aligned-spin TaylorF2 inspiral experiment, grid parameter comparison, third-detector check,
  band-sensitivity experiment, injection-efficiency confidence intervals.
- CI workflow for Windows and Linux.
- Fixed before release: `verify-live` and downloads failed with "fewer than two detectors" because only the
  newest event version was searched for strain files. Ctrl+C no longer prints a traceback; `netcheck` shows
  progress and uses short timeouts.

## 0.2.0
Autonomous planner, journal, integrations, resumable downloads, hybrid dashboard.
