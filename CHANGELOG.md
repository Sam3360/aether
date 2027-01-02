# Changelog

## 0.3.0
- Fixed: `import` said "queued" when nothing was queued; `start` processed 0 tasks without saying why.
- Added `queue`, `retry`, `netcheck`, `import --rerun`, a dashboard Queue page, and the lock holder's PID.
- GWOSC: connect/read timeouts, retries with backoff and jitter, Retry-After, typed errors. `verify-live`
  requests one event instead of the whole catalogue (0.2 fetched the catalogue twice).
- Science: aligned-spin TaylorF2 inspiral experiment, grid parameter comparison, third-detector check,
  band-sensitivity experiment, injection-efficiency confidence intervals.
- CI workflow for Windows and Linux.

## 0.2.0
Autonomous planner, journal, integrations, resumable downloads, hybrid dashboard.
