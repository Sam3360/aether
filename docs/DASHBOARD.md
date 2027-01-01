# AETHER dashboard

![Overview](overview.png)
![Strain viewer](strain.png)

## Audit of 0.1.0 (before this work)
- Engine: `aether start`, one instance (OS file lock), SQLite task queue; stop through a flag file. **No pause.**
- Experiments, hypotheses (immutable versions), validations, reports and datasets already recorded.
- **Missing:** any API, activity history for engine events, manual queueing without running in-process,
  stored plot arrays, observational comparison for theory, a pause control.
- **Defect:** `.gitignore` had `data/`, which kept `src/aether/data/` out of Git. The published repository
  could not be imported. Fixed on this branch.

## Architecture
    VibeUI window  --HTTP 127.0.0.1 + token-->  aether serve  -->  SQLite + flag files  <--  aether start
    (aether dashboard)                          (API)                                        (engine)

Three separate processes. Only the engine runs science as a result of dashboard actions. The API reads the
record, queues tasks and starts/pauses/stops the engine. It also recomputes plot arrays and theory previews
for display; these are never written to the record. Closing the window stops nothing.

Why local HTTP: the standard library covers it, it works on Windows and Linux, and any future front end can use it.
Why desktop: VibeUI is a Tkinter framework.

## Run it (Windows PowerShell, from the project folder)
    py -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install ".[dashboard,plotly]"
    aether --home work init
    aether --home work import tests\fixtures --source "test fixtures"
    aether --home work start            # terminal 1 (or press Start in the dashboard)
    aether --home work dashboard        # terminal 2; starts the API if none is running

To connect to an engine that is already running, point `dashboard` at the same `--home`. To run the API
yourself: `aether --home work serve --port 8765`, then `aether --home work dashboard --no-autostart`.
The API that `dashboard` starts keeps running after the window closes; end it from Task Manager
(a `python ... serve` process) or restart Windows. There is no `serve stop` command.

## Controls
- **Start / Pause / Resume / Stop**: pause and stop take effect after the current task. The badge shows the real state.
- **Queue analysis / archive scan / experiment**: queued for the engine. An identical pending task is refused; an
  already completed one asks before running again.
- **Run validation** (Experiments page): CANDIDATE analysis experiments only.
- **Export report**: Markdown plus figures. No PDF or Word export.
- **Preview** (Theoretical lab): calculated on demand and labelled as not recorded.
- Success messages appear only after the backend answers successfully.

## VibeUI 3.0.0: what is used, and gaps
Used: `Window`, `create_theme`, `sidebar`, `row`, `column`, `grid`, `card`, `tabs`, `add_label`, `add_heading`,
`add_button`, `add_badge`, `add_dropdown`, `add_input`, `add_textarea`, `add_table`, `add_separator`,
`add_status_bar`, `add_tooltip`, `add_widget` with a custom `Widget` (charts), `toast`, `confirm`, `save_file`.

| Gap found | Workaround here | Possible VibeUI improvement |
|---|---|---|
| No charts | Matplotlib inside a custom `Widget` (Plotly cannot render in Tkinter; optional HTML export) | a chart widget |
| Tables lack widths and selection callbacks | `ttk.Treeview` through `.widget` | `on_select`, column widths |
| Tabs and textarea cannot expand | `pack_configure` (private `_nb` for tabs) | `expand=True` |
| Readonly dropdown unreadable in custom dark themes | `ttk.Style.map` | style the readonly state |
| Labels centre when stretched | set `anchor="w"` afterwards | `align` on labels |
| Status bar added last gets squeezed | repack before the private `_body` | reserve its space |
| No page switching | hide and show `column` frames | a stack/pages container |

Private attributes (`_body`, `_nb`) tie this to 3.0.0, which is why the version is pinned.

## Troubleshooting
- **BACKEND OFFLINE**: run `aether --home <folder> serve` and read `<folder>/data/api.log`.
- **Start fails**: read `<folder>/data/engine.log`.
- **Missing or wrong token**: the dashboard and API are using different `--home` folders, or an old server holds the
  port. Try `--port`.
- **No experiments**: import data or queue a scan, then start the engine.
- **dashboard dependencies missing**: `pip install ".[dashboard]"`.

## Known limitations
- Not tested on Windows; tested on Linux under a virtual display. Designed at 1280x860, no scrolling pages.
- Live GWOSC, arXiv and Crossref have still not been exercised successfully.
- Settings are read-only. Reports export as Markdown and PNG only.
- No theory-versus-observation comparison, no published-parameter comparison beyond event GPS time.
- Lists load whole (timeline: latest 300). "Current experiment" is shown as the running task.
- The API token protects against other users and web pages, not against programs running as you.
