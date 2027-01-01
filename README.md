# AETHER
**Autonomous Exploration of Theoretical and Empirical Relativity.**
*Exploring what the universe hasn't told us yet.*

Version 0.1.0 (first release). It screens LIGO strain for coincident transients and leftover structure,
checks candidates, studies a few spherically symmetric space-time models and records everything in SQLite.
**It has not discovered anything, and a statistical outlier from it is not evidence of new physics.**

## Read this first: what is and is not verified
- Real analysis was run on H1/L1 strain for GW150914, GW151012 (LVT151012), GW151226 and GW170104,
  taken from a **public GitHub mirror of the GWOSC tutorial**, not downloaded from GWOSC.
- **The live GWOSC, arXiv and Crossref connections have never succeeded.** The build environment
  could not reach them. They are tested only against scripted responses (the event list is a hand-written
  stand-in). Run `aether doctor` and `aether scan` first; expect to fix parsing if the API differs.
- **Windows has not been tested.** Built and run on Linux with Python 3.12. 3.10 is declared, not tested.
- NASA ADS is not implemented.

## Dashboard
A VibeUI desktop workstation with a local API. Install with `pip install ".[dashboard,plotly]"`, then run
`aether --home work dashboard`. See [docs/DASHBOARD.md](docs/DASHBOARD.md). New commands: `serve`, `dashboard`,
`pause`, `resume`.

## Install (Windows PowerShell)
    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install ".[test]"
    pytest
On Linux/macOS use `source .venv/bin/activate`. No paid service, API key or LLM is used.

## Use
    aether --home work init
    aether --home work doctor
    aether --home work scan                 # live GWOSC (unverified, see above)
    aether --home work import FOLDER --source "where these came from"   # offline route
    aether --home work start                # continuous; Ctrl+C or `aether stop` to end
    aether --home work start --once         # run whatever is ready, then exit
    aether --home work status
    aether --home work experiment list | show ID
    aether --home work hypothesis list | show ID
    aether --home work validate ID
    aether --home work report ID
`--home` can also be set with the `AETHER_HOME` variable. See `config.example.toml`.
To try it with the included real data: `aether --home work import tests/fixtures --source "test fixtures"`.

`start` runs until stopped but is not an installed service: for unattended operation across reboots,
launch it with Windows Task Scheduler. Set `OMP_NUM_THREADS=1` to limit numerical threads.

## Results from the executed run
| Event | Network SNR | Time-slide FAP | Trigger minus reference time | Outcome |
|---|---|---|---|---|
| GW150914 | 21.05 | 0.0042 | -0.01 s | passed all checks: known behaviour reproduced |
| GW170104 | 12.13 | 0.0042 | -0.01 s | passed all checks: known behaviour reproduced |
| GW151012 | 9.47 | 0.0042 | 0.00 s | unvalidated: template-free search does not see it |
| GW151226 | 7.20 | 0.0125 | 0.00 s | unvalidated: injection recovery only 30% |

FAP 0.0042 is the floor (0 of 239 slides louder), not a measured significance. No residual test met its
preregistered p <= 0.01. Published network SNRs are higher (about 24 for GW150914), consistent with a
coarse non-spinning bank; do not use the template masses as parameter estimates.

## How it works
    GWOSC / import -> checksummed read-only files -> task queue -> analysis -> validation -> report
                                                       |-> theory lab      |-> hypotheses, literature

- Search: IMRPhenomA-style bank with chi-squared veto, H1-L1 coincidence, time-slide background;
  template-free excess power; residual correlation. Coefficients are checked by matching an SEOBNRv2 template.
- Validation: data-quality and injection flags, excess power, PSD-length variation, injection recovery,
  Gaussian noise controls, Benjamini-Hochberg across analysed segments.
- Integrity: a failed experiment cannot change state; hypothesis versions cannot be edited or deleted
  (database triggers). These guard against code mistakes, not against someone editing the database file.
- Recovery: interrupted experiments are marked FAILED and their tasks run again as new experiments.
- Schema: `src/aether/storage/db.py` (versioned through `PRAGMA user_version`).

## Known limitations
- 32 s, 4 kHz, H1 and L1 only; no Virgo/KAGRA. Events without such a pair fail at download.
- Bank covers 14-100 solar masses, non-spinning: no neutron-star binaries; poor for low-mass systems.
- Time slides within 32 s cannot establish detection-level significance. No on-line glitch classification.
- PSD assumed stationary per segment; calibration uncertainty ignored; noise controls are Gaussian.
- Validation reuses the same detectors and whitening, so it is not fully independent.
- Injection times are random and seeded, but there is no formal blind-analysis protocol.
- Hypotheses come from two fixed templates (residual structure, black-hole shadow). It does not
  invent new mathematical relationships. Theory predictions are not compared with observations.
- Theory: static spherical metrics and equatorial null geodesics only; no Kerr or numerical relativity.
- Literature search is keyword-only and does not assess relevance.
- Priorities are fixed numbers. Permanently failed tasks are not retried automatically (scans are retried
  in the next 6 h slot). Limits cover disk, file size and pacing, not a CPU or RAM percentage.

## Data attribution
LIGO/Virgo data from the Gravitational Wave Open Science Center (gwosc.org), CC BY 4.0.
See `tests/fixtures/ATTRIBUTION.md`. No software licence has been chosen for AETHER itself.
