# AETHER
**Autonomous Exploration of Theoretical and Empirical Relativity.** *Exploring what the universe hasn't told us yet.*

Version 0.2.0. A research engine that analyses gravitational-wave strain, studies a few space-time models,
chooses its next experiment by recorded rules and keeps a permanent journal. **It has discovered nothing new.**

## Verified and not verified
- Real strain analysis: yes, four events, from a public mirror of the GWOSC tutorial.
- Live GWOSC download, arXiv, Crossref, NASA ADS: **never run successfully** (the build sandbox cannot reach them).
  Response formats were checked against GWOSC's live API pages. Run `aether verify-live` to test for real.
- Windows and an actual cloud VM: not tested.

## Install and run (Windows PowerShell)
    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install ".[all]"
    aether --home work init
    aether --home work verify-live            # real GWOSC check (internet)
    aether --home work import tests\fixtures --source "test fixtures"   # offline alternative
    aether --home work start                  # runs until `aether stop` or Ctrl+C
    aether --home work dashboard              # second terminal
Other commands: `status, pause, resume, stop, scan, experiment, hypothesis, validate, report, journal, memory,
backup, serve, doctor`. Offline: everything except scan, download, literature search and `verify-live`.

## Documentation
[Architecture](docs/ARCHITECTURE.md) · [Journal](docs/JOURNAL.md) · [Dashboard](docs/DASHBOARD.md) ·
[Integrations](docs/INTEGRATIONS.md) · [Linux deployment](docs/DEPLOY_LINUX.md) · [Example journal](examples/README.md)

## Known limitations
- 32 s, 4 kHz segments; non-spinning 14-100 solar-mass bank; no neutron-star binaries; GW151226 fails to reproduce.
- Time slides within one segment cannot give detection significance; validation is not independent data.
- V1 is used only when H1 or L1 is missing; no three-detector search.
- Planner is a fixed rule set. Theory is static spherical metrics; no Kerr or numerical relativity.
- Published-value comparison covers GPS time and network SNR, not masses.
- Literature search is keyword matching; relevance is not assessed.
- The upgrade backs up a 0.1 database before migrating it.

## Data and licence
MIT. Data: Gravitational Wave Open Science Center (gwosc.org), CC BY 4.0; see `tests/fixtures/ATTRIBUTION.md`.
