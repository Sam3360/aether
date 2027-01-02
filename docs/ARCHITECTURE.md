# Architecture (0.3.0)

0.3 adds `core/queue.py` (why tasks wait), `data/netcheck.py`, `observation/parameters.py`, and `spin` and
`sensitivity` experiment kinds. The scheduler returns a RunReport. The audit table below is from 0.2.

    aether dashboard (VibeUI + ttk) --HTTP(S) + token--> aether serve --> SQLite, flag files <-- aether start
                                                                              ^                     |
                                                                              |        child process per experiment
    data/raw (read-only originals)   data/memory.json (MemoBox, recall only)  journal/*.md (exports)

## Audit of 0.1 (what changed and why)
| Finding | Fix |
|---|---|
| GWOSC/arXiv/Crossref failures | The build sandbox cannot resolve those hosts. Not a code fault, and not proof the code works. |
| Downloads restarted from zero, no progress | HTTP Range resume, length check, progress table |
| Event list made ~17+ requests and ignored published values | `lastver`, `include-default-parameters`, `pagesize` |
| Engine only reacted to scans | Rule-based planner |
| A hung experiment stalled the engine | Child process with time limit |
| Dashboard used VibeUI private attributes (`_nb`, `_body`) | Removed; see DASHBOARD.md |
| PyPI and GitHub VibeUI "3.0.0" differ | Only the public API of the PyPI wheel is used |
| `pip install aether-research` 0.1.0 has no dashboard/API | Fixed by publishing 0.2.0 |

## Research loop
Queued work runs first. Otherwise the planner queues ONE step and records why, in this order:
analyse new data (80), validate candidates (70), follow up a failed reproduction (60), repeat an inconclusive
residual test (55), unexplored theory parameters (30), convergence checks (25). Each step is hashed, so it
runs once. With nothing left the engine sleeps until the next archive scan. This is a fixed rule set, not
open-ended intelligence: it will not invent new kinds of experiment.

## Limits
Experiments per UTC day, seconds per experiment, free disk, load per CPU (not Windows), download size budget,
file size guard, request pacing. There is no hard RAM or CPU-percentage cap (use systemd `MemoryMax=`/`CPUQuota=`).
Checkpoint granularity is one experiment: an interrupted experiment restarts from the beginning.

## Integrity
Finished experiments, hypothesis versions and journal entries cannot be edited (database triggers; these stop
code mistakes, not someone editing the file). Published values are read only after analysis. Memory text
never feeds a number, status or verdict.
