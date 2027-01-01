# NeonPrint, WhyFail, MemoBox (all optional)

    pip install "aether-research[integrations]"

| Tool (tested) | Used for | If missing, disabled or failing | Disable | Limits found |
|---|---|---|---|---|
| NeonPrint 0.1.0 | coloured states in CLI and engine output (`text().color().bold().build()`) | plain text | `neonprint=false` or `NO_COLOR` | no logging or progress API; importing it wraps stdout, so it is imported only for a terminal |
| WhyFail 3.0.0 (Python 3.10+) | likely cause for failed experiments, tasks and CLI errors (`explain`, `format_diagnostic`), stored in `diagnostics` | traceback only | `whyfail=false` | often "low confidence"; locals inspection off by default (`whyfail_locals`) |
| MemoBox 0.1.1 | searchable research context in `data/memory.json` (`Brain.remember/search/all/forget`); the planner quotes it in decision reasons | no memory; journal unaffected | `memobox=false` | rewrites the whole file (capped at 2000 entries); substring search; reads a corrupt file as empty, so AETHER sets such files aside first |

Environment overrides: `AETHER_NEONPRINT`, `AETHER_WHYFAIL`, `AETHER_MEMOBOX`. Nothing is installed at run time.
Redaction of tokens and keys is AETHER's own, applied to logs, journal and memory with or without WhyFail; it is
pattern-based, so it is not a guarantee.

Tests (`tests/test_v02.py`): persistence and search, no overwrite, corrupt file, missing package for each tool,
WhyFail beside the original traceback, colour only on terminals, memory cannot change records.

Suggestions for the libraries: MemoBox should refuse to overwrite an unreadable file, and reports `__version__`
0.1.0 in the 0.1.1 release. NeonPrint could avoid wrapping stdout at import.
