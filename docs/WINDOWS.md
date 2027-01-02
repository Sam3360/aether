# Windows setup and troubleshooting (not yet tested on Windows by the author)

    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install ".[all]"
    aether --home work init
    aether --home work netcheck
    aether --home work verify-live
    aether --home work import tests\fixtures --source "test fixtures"
    aether --home work start --once
    aether --home work queue
    aether --home work dashboard

An existing 0.2 `work` folder can be reused. If activation is blocked:
`Set-ExecutionPolicy -Scope Process RemoteSigned`.

| Symptom | What to do |
|---|---|
| processed 0 task(s) | Read the lines under it, or `aether queue`. Already analysed data needs `import ... --rerun`. |
| already running (PID ...) | `aether --home work stop`; the dashboard's Start button leaves an engine running. |
| Read timeout from GWOSC | `netcheck`; raise `read_timeout_seconds` or lower `catalogue_page_size` in config.toml; `retry`. |
| A failed task | `aether --home work retry` (or a task ID). |
| Dashboard says offline | Check `work\data\api.log`. An old 0.2 API process must be ended in Task Manager first. |

## CLI reference
`init, status, start [--once], stop, pause, resume, queue, retry [ID], scan, netcheck, verify-live,
import FOLDER --source TEXT [--rerun], analyse EVENT, theory MODEL [VALUES], validate ID, report ID,
experiment list|show, hypothesis list|show, journal list|show|summarise|export, memory QUERY, backup, serve,
dashboard, doctor`
