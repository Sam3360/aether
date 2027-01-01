"""AETHER workstation, laid out with VibeUI. All data and commands go through the API."""
from __future__ import annotations

import base64
import queue
import subprocess
import sys
import tempfile
import time
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import ttk

import vibe as vi

from . import charts, format as fmt
from .client import ApiError, Client, Offline

PAGES = ("Overview", "Observational lab", "Theoretical lab", "Experiments", "Hypotheses", "Timeline", "Reports",
         "Settings")
FONT = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"

vi.create_theme("aether", background="#0f151c", surface="#151e28", text="#dbe4ea", muted="#8d9dab",
                border="#2b3946", accent="#5aa9c9", accent_fg="#06131a", danger="#d9776b", success="#4f9a6d",
                warning="#d2a857", font_family=FONT)


class Table:
    """VibeUI table plus column widths, row identity, selection and a scrollbar-free wheel scroll."""

    def __init__(self, win: vi.Window, columns: list[tuple[str, int]], height: int, on_select=None):
        self.table = win.add_table([c for c, _ in columns], height=height)
        self.tree = self.table.widget
        for name, width in columns:
            self.tree.column(name, width=width, stretch=True)
        self.tree.pack_configure(fill="x")
        self.ids: dict[str, str] = {}
        self.selected: str | None = None
        self.on_select = on_select
        self.tree.bind("<<TreeviewSelect>>", self._picked)

    def _picked(self, _=None) -> None:
        sel = self.tree.selection()
        if sel and self.ids.get(sel[0]) != self.selected:
            self.selected = self.ids.get(sel[0])
            if self.on_select and self.selected:
                self.on_select(self.selected)

    def fill(self, rows: list[tuple[str, list]]) -> None:
        self.table.set_rows([r for _, r in rows])
        items = self.tree.get_children()
        self.ids = {item: key for item, (key, _) in zip(items, rows)}
        for item, key in self.ids.items():
            if key == self.selected:
                self.tree.selection_set(item)
                self.tree.see(item)


class Dashboard:
    def __init__(self, client: Client):
        self.client = client
        self.win = vi.Window("AETHER", size=(1280, 860), theme="aether")
        self.win.set_min_size(1024, 720)
        self.pool = ThreadPoolExecutor(max_workers=3)
        self.results: queue.Queue = queue.Queue()
        self.online: bool | None = None
        self.state, self.revision, self.page = "unknown", None, PAGES[0]
        self.busy: set[str] = set()
        self.series: dict = {}
        self._build()
        self._polish()
        self.win.root.after(80, self._drain)
        self._tick()

    # ---- async plumbing: network never runs on the Tk thread ----------------
    def ask(self, fn, done, key: str | None = None, fail=None) -> None:
        if key:
            if key in self.busy:
                return
            self.busy.add(key)
        future = self.pool.submit(fn)
        future.add_done_callback(lambda f: self.results.put((f, done, key, fail)))

    def _drain(self) -> None:
        while not self.results.empty():
            future, done, key, fail = self.results.get()
            self.busy.discard(key)
            try:
                done(future.result())
            except Offline as exc:
                self._set_online(False, str(exc))
                if fail:
                    fail(str(exc))
            except ApiError as exc:
                if fail:
                    fail(str(exc))
                else:
                    self.notify(str(exc), "error")
            except Exception as exc:  # shown, never swallowed
                self.notify(f"{type(exc).__name__}: {exc}", "error")
        self.win.root.after(80, self._drain)

    def notify(self, message: str, kind: str = "info") -> None:
        self.last_notice = (kind, message)
        vi.toast(message, type=kind, duration=4500, parent=self.win)

    # ---- layout -------------------------------------------------------------
    def _build(self) -> None:
        w = self.win
        self.status_bar = w.add_status_bar("Connecting…")
        self.status_bar.pack_configure(before=w._body)
        with w.row(gap=14, expand=True):
            with w.sidebar(width=190, gap=2):
                w.add_label("AETHER", size="xl", bold=True)
                w.add_label("Relativity research", size="sm", color="#8d9dab")
                w.add_separator()
                self.nav = {p: w.add_button(p, variant="ghost", on_click=lambda p=p: self.show(p)) for p in PAGES}
                for b in self.nav.values():
                    b.pack_configure(fill="x")
                    b.config(anchor="w")
            with w.column(expand=True, gap=6) as main:
                main.pack_configure(side="left")
                with w.row(gap=8, align="center"):
                    self.badge = w.add_badge("CONNECTING", "warning")
                    self.controls = {
                        a: w.add_button(a.capitalize(), size="sm", variant="danger" if a == "stop" else "secondary",
                                        on_click=lambda a=a: self.engine(a))
                        for a in ("start", "pause", "resume", "stop")}
                    w.add_button("Refresh", size="sm", variant="ghost", on_click=self.refresh)
                    self.current = w.add_label("", size="sm", color="#8d9dab")
                self.frames = {}
                for name in PAGES:
                    with w.column(expand=True) as frame:
                        self.frames[name] = frame
                        getattr(self, "_page_" + name.split()[0].lower())()
                    frame.pack_forget()
        self.show(PAGES[0])

    def _polish(self) -> None:
        """Gaps in VibeUI styling: readonly dropdowns, borders, disabled buttons, left alignment."""
        s = ttk.Style(self.win.root)
        s.map("Vibe.TCombobox", fieldbackground=[("readonly", "#151e28")], foreground=[("readonly", "#dbe4ea")],
              selectbackground=[("readonly", "#151e28")], selectforeground=[("readonly", "#dbe4ea")])
        s.configure("Vibe.TCombobox", arrowcolor="#dbe4ea", bordercolor="#2b3946", lightcolor="#151e28",
                    darkcolor="#151e28")
        flat = {"bordercolor": "#2b3946", "lightcolor": "#151e28", "darkcolor": "#151e28"}
        for style in ("Vibe.Treeview", "Vibe.Treeview.Heading", "Vibe.TNotebook", "Vibe.TNotebook.Tab"):
            s.configure(style, **flat)
        s.configure("Vibe.Treeview.Heading", relief="flat")
        s.configure("TSeparator", background="#2b3946")

        def left(widget: tk.Widget) -> None:
            if isinstance(widget, tk.Label):
                widget.config(anchor="w")
            if isinstance(widget, tk.Button):
                widget.config(disabledforeground="#5d6d7a")
            for child in widget.winfo_children():
                left(child)

        left(self.win.root)

    def _text(self, rows: int) -> vi.widgets.TextArea:
        area = self.win.add_textarea(rows=rows)
        area.widget.config(font=(FONT, 10), wrap="word", state="disabled", bg="#151e28", fg="#dbe4ea", relief="flat")
        area.widget.pack_configure(fill="both", expand=True)
        return area

    @staticmethod
    def _write(area, text: str) -> None:
        area.widget.config(state="normal")
        if area.get() != text:
            area.set(text)
        area.widget.config(state="disabled")

    def _term(self, widget: tk.Widget, text: str) -> None:
        self.win.add_tooltip(widget, text)

    def _tabs(self, names: list[str]):
        tabs = self.win.tabs(names)
        tabs._nb.pack_configure(fill="both", expand=True)  # VibeUI has no expand option for tabs
        return tabs

    def _chart(self) -> charts.Chart:
        chart = charts.Chart()
        self.win.add_widget(chart)
        chart.tk_widget.pack_configure(fill="both", expand=True)
        return chart

    # ---- pages --------------------------------------------------------------
    def _page_overview(self) -> None:
        w = self.win
        w.add_heading("Overview", 2)
        self.metrics = {}
        names = (("experiments_completed", "Completed"), ("experiments_running", "Running"),
                 ("experiments_failed", "Failed"), ("hypotheses", "Hypotheses"),
                 ("hypotheses_awaiting_test", "Awaiting test"), ("hypotheses_rejected", "Not supported / rejected"),
                 ("hypotheses_inconclusive", "Inconclusive"), ("hypotheses_review", "Need review"))
        with w.grid(columns=4):
            for key, title in names:
                with w.card(padding=10, gap=0):
                    self.metrics[key] = w.add_label("–", size="xl", bold=True)
                    w.add_label(title, size="sm", color="#8d9dab")
        term = w.add_label("Candidates", size="lg", bold=True)
        self._term(term, "An unusual result that passed initial screening. It is not a discovery.")
        self.candidates = Table(w, [("Experiment", 150), ("Event", 110), ("Screening", 150), ("Validation", 190)], 5,
                                self.open_experiment)
        w.add_label("Latest activity", size="lg", bold=True)
        self.activity = Table(w, [("Time (UTC)", 170), ("Type", 150), ("Detail", 600)], 8)

    def _page_observational(self) -> None:
        w = self.win
        w.add_heading("Observational lab", 2)
        with w.row(align="center"):
            w.add_label("Experiment")
            self.obs_pick = w.add_dropdown([""], on_change=self.load_observation)
            self.obs_pick.widget.config(width=42, state="readonly")
            self.obs_html = w.add_button("Open in Plotly", size="sm", variant="secondary", on_click=self.open_plotly)
        with w.row(align="center"):
            w.add_label("Registered event")
            self.event_pick = w.add_dropdown([""])
            self.event_pick.widget.config(width=24, state="readonly")
            w.add_button("Queue analysis", size="sm",
                         on_click=lambda: self.submit({"kind": "analyse", "event": self.event_pick.get()}))
            w.add_button("Queue archive scan", size="sm", variant="secondary",
                         on_click=lambda: self.submit({"kind": "scan"}))
        tabs = self._tabs(["Candidate", "Strain", "Spectrum", "Spectrogram", "Noise"])
        with tabs.tab("Candidate"):
            self.obs_text = self._text(22)
        self.obs_charts = {}
        for name, draw in (("Strain", charts.strain), ("Spectrum", charts.spectrum),
                           ("Spectrogram", charts.spectrogram), ("Noise", charts.noise)):
            with tabs.tab(name):
                self.obs_charts[name] = (self._chart(), draw)

    def _page_theoretical(self) -> None:
        w = self.win
        w.add_heading("Theoretical lab", 2)
        with w.row(align="center"):
            w.add_label("Model")
            self.model_pick = w.add_dropdown(["schwarzschild", "reissner-nordstrom", "bardeen"], default="bardeen")
            self.model_pick.widget.config(state="readonly", width=20)
            w.add_label("Parameter")
            self.param = w.add_input()
            self.impact_label = w.add_label("Impact b/M")
            self.impact = w.add_input()
        self.param.widget.insert(0, "0.5")
        self.impact.widget.insert(0, "6")
        self._term(self.impact_label, "Impact parameter: how far from the centre the light ray would pass unbent.")
        with w.row():
            w.add_button("Preview", size="sm", variant="secondary", on_click=self.preview)
            w.add_button("Queue experiment", size="sm", on_click=self.queue_theory)
        tabs = self._tabs(["Curvature", "Light ray", "Model notes", "Recorded results"])
        with tabs.tab("Curvature"):
            self.curv = self._chart()
        with tabs.tab("Light ray"):
            self.geo = self._chart()
        with tabs.tab("Model notes"):
            self.model_text = self._text(18)
        with tabs.tab("Recorded results"):
            self.theory_table = Table(w, [("Experiment", 160), ("Model", 160), ("State", 100)], 6, self.load_theory)
            self.theory_text = self._text(12)
            w.add_label("Comparison with observations: unavailable. The engine does not compute one yet.", size="sm")

    def _page_experiments(self) -> None:
        w = self.win
        w.add_heading("Experiments", 2)
        self.exp_table = Table(w, [("ID", 125), ("Type", 80), ("Subject", 130), ("State", 185), ("Validation", 185),
                                   ("Started (UTC)", 135), ("Finished (UTC)", 135)], 9, self.load_experiment)
        with w.row():
            self.validate_btn = w.add_button("Run validation", size="sm", on_click=self.validate)
            w.add_button("Show in lab", size="sm", variant="secondary",
                         on_click=lambda: self.open_observation(self.exp_table.selected))
            w.add_button("Open report", size="sm", variant="secondary",
                         on_click=lambda: self.open_report(self.exp_table.selected))
        self.exp_text = self._text(18)

    def _page_hypotheses(self) -> None:
        w = self.win
        w.add_heading("Hypotheses", 2)
        with w.row(align="center"):
            w.add_label("Status")
            self.h_status = w.add_dropdown(["all", "PROPOSED", "UNDER_TEST", "NOT_SUPPORTED", "REJECTED",
                                            "INCONCLUSIVE", "REQUIRES_REVIEW"], default="all",
                                           on_change=lambda _: self.fill_hypotheses())
            w.add_label("Area")
            self.h_area = w.add_dropdown(["all", "observation", "theory"], default="all",
                                         on_change=lambda _: self.fill_hypotheses())
        self.hyp_rows: list[dict] = []
        self.hyp_table = Table(w, [("ID", 140), ("Area", 110), ("Status", 150), ("Statement", 600)], 7,
                               self.load_hypothesis)
        self.hyp_text = self._text(20)

    def _page_timeline(self) -> None:
        w = self.win
        w.add_heading("Research timeline", 2)
        with w.row(align="center"):
            w.add_label("Show")
            self.t_type = w.add_dropdown(["all", "error", "experiment started", "experiment completed",
                                          "data registered", "hypothesis", "validation", "report", "engine"],
                                         default="all", on_change=lambda _: self.fill_timeline())
        self.events: list[dict] = []
        self.timeline_table = Table(w, [("Time (UTC)", 170), ("Type", 150), ("Reference", 140), ("Detail", 520)], 18,
                                    self.show_event)
        self.timeline_text = self._text(5)

    def _page_reports(self) -> None:
        w = self.win
        w.add_heading("Reports", 2)
        self.report_table = Table(w, [("Experiment", 160), ("Type", 100), ("Subject", 150), ("State", 160)], 7,
                                  self.load_report)
        with w.row():
            w.add_button("Export report…", size="sm", on_click=self.export_report)
        self.report: dict | None = None
        tabs = self._tabs(["Text", "Figure"])
        with tabs.tab("Text"):
            self.report_text = self._text(18)
        with tabs.tab("Figure"):
            self.report_chart = self._chart()

    def _page_settings(self) -> None:
        w = self.win
        w.add_heading("Settings", 2)
        w.add_label("Read-only. Edit config.toml in the project folder, then restart the engine and API.", size="sm")
        self.settings_text = self._text(28)

    # ---- connection and refresh ----------------------------------------------
    def _tick(self) -> None:
        self.ask(lambda: self.client.call("status"), self._status, key="status")
        self.win.root.after(2000, self._tick)

    def _set_online(self, online: bool, reason: str = "") -> None:
        if not online:
            self.badge.config(text="BACKEND OFFLINE", bg="#d9776b")
            self.status_bar.set(f"{reason}. Shown data may be out of date. Start it with: "
                                f"aether --home \"{self.client.home}\" serve")
            for b in self.controls.values():
                b.config(state="disabled")
            self.current.config(text="")
            self.state, self.revision = "unknown", None
        self.online = online

    def _status(self, s: dict) -> None:
        self._set_online(True)
        self.state = s["engine"]["state"]
        colour = {"running": "#4f9a6d", "paused": "#d2a857", "pausing": "#d2a857", "stopping": "#d2a857"}
        self.badge.config(text=f"ENGINE {self.state.upper()}", bg=colour.get(self.state, "#5b6b79"))
        allowed = {"stopped": ("start",), "running": ("pause", "stop"), "paused": ("resume", "stop"),
                   "pausing": ("resume", "stop")}.get(self.state, ())
        for name, b in self.controls.items():
            enabled = name in allowed and f"cmd:{name}" not in self.busy
            b.config(state="normal" if enabled else "disabled")
            if name == "stop":
                b.config(bg="#d9776b" if enabled else "#151e28")
        now = "; ".join(f"{t['kind']} {t['payload']}" for t in s["engine"]["current"])
        self.current.config(text=(f"Now: {now}"[:80] if now else f"{s['queued']} queued"))
        self.status_bar.set(f"Connected to AETHER {s['version']} at {s['home']}")
        if s["revision"] != self.revision:
            self.revision = s["revision"]
            self.refresh()

    def show(self, page: str) -> None:
        self.frames[self.page].pack_forget()
        self.page = page
        self.frames[page].pack(side="top", fill="both", expand=True)
        for name, b in self.nav.items():
            b.config(bg="#233240" if name == page else "#151e28", fg="#ffffff" if name == page else "#5aa9c9")
        self.refresh()

    def _get(self, path: str, done) -> None:
        self.ask(lambda: self.client.call(path), done, key=path)

    def refresh(self) -> None:
        if not hasattr(self, "settings_text"):
            return
        page = self.page
        if page == "Overview":
            self._get("overview", self.fill_overview)
        elif page == "Timeline":
            self._get("timeline", lambda r: (setattr(self, "events", r), self.fill_timeline()))
        elif page == "Hypotheses":
            self._get("hypotheses", lambda r: (setattr(self, "hyp_rows", r), self.fill_hypotheses()))
        elif page == "Settings":
            self._get("config", lambda c: self._write(self.settings_text, "\n".join(
                [f"API: {self.client.base}", ""] + [f"{k} = {v}" for k, v in c.items()])))
        else:
            self._get("experiments", self.fill_experiments)
        if page == "Observational lab":
            self._get("datasets", self.fill_events)

    # ---- fillers ------------------------------------------------------------
    def fill_overview(self, o: dict) -> None:
        for key, label in self.metrics.items():
            label.config(text=str(o[key]))
        self.candidates.fill([(e["id"], [e["id"], e["subject"], e["state"], e["validation"] or "not run"])
                              for e in o["candidates"]])
        self.activity.fill([(str(i), [a["at"][:19], a["type"], a["text"]]) for i, a in enumerate(o["activity"])])

    def fill_experiments(self, rows: list[dict]) -> None:
        self.exp_rows = {r["id"]: r for r in rows}
        self.exp_table.fill([(r["id"], [r["id"], r["kind"], r["subject"], r["state"], r["validation"] or "–",
                                        r["started_at"][:16].replace("T", " "), (r["finished_at"] or "")[:16].replace("T", " ")]) for r in rows])
        self.report_table.fill([(r["id"], [r["id"], r["kind"], r["subject"], r["state"]])
                                for r in rows if r["finished_at"]])
        self.theory_table.fill([(r["id"], [r["id"], r["subject"], r["state"]]) for r in rows if r["kind"] == "theory"])
        self.obs_options = {f"{r['subject']}  {r['id']}  {r['state']}": r["id"] for r in rows
                            if r["kind"] == "analysis"}
        self.obs_pick.widget.config(values=list(self.obs_options))
        if self.page == "Observational lab" and not self.obs_options:
            self._write(self.obs_text, "No observational experiments yet. Import or scan for data, then start the engine.")

    def fill_events(self, events: dict) -> None:
        names = [e for e, rows in events.items() if {"H1", "L1"} <= {r["detector"] for r in rows}]
        self.event_pick.widget.config(values=names)
        if names and self.event_pick.get() not in names:
            self.event_pick.set(names[0])

    def fill_hypotheses(self) -> None:
        status, area = self.h_status.get(), self.h_area.get()
        self.hyp_table.fill([(h["id"], [h["id"], h["programme"], h["status"], h["description"]])
                             for h in self.hyp_rows
                             if status in ("all", h["status"]) and area in ("all", h["programme"])])
        if self.hyp_table.selected:
            self.load_hypothesis(self.hyp_table.selected)

    def fill_timeline(self) -> None:
        kind = self.t_type.get()
        self.shown = [e for e in self.events if kind in ("all", e["type"])]
        self.timeline_table.fill([(str(i), [e["at"][:19], e["type"], e["ref"], e["text"]])
                                  for i, e in enumerate(self.shown)])

    def show_event(self, key: str) -> None:
        e = self.shown[int(key)]
        self._write(self.timeline_text, f"{e['at']}  {e['type']}  {e['ref']}\n{e['text']}")

    def load_experiment(self, eid: str) -> None:
        self.ask(lambda: self.client.call(f"experiments/{eid}"),
                 lambda e: self._write(self.exp_text, fmt.experiment(e)))

    def load_theory(self, eid: str) -> None:
        self.ask(lambda: self.client.call(f"experiments/{eid}"),
                 lambda e: self._write(self.theory_text, fmt.experiment(e)))

    def load_hypothesis(self, hid: str) -> None:
        self.ask(lambda: self.client.call(f"hypotheses/{hid}"),
                 lambda h: self._write(self.hyp_text, fmt.hypothesis(h)))

    def open_experiment(self, eid: str) -> None:
        self.exp_table.selected = eid
        self.show("Experiments")
        self.load_experiment(eid)

    def open_observation(self, eid: str | None) -> None:
        row = getattr(self, "exp_rows", {}).get(eid)
        if not row or row["kind"] == "theory":
            return self.notify("Select an analysis or validation experiment first.", "warning")
        eid = row["config"].get("parent", eid)
        self.show("Observational lab")
        parent = self.exp_rows[eid]
        label = f"{parent['subject']}  {eid}  {parent['state']}"
        self.obs_pick.set(label)
        self.obs_options = {**getattr(self, "obs_options", {}), label: eid}
        self.load_observation(label)

    def load_observation(self, label: str) -> None:
        eid = self.obs_options.get(label)
        if not eid:
            return
        self.obs_selected = eid
        self.series = {}
        for chart, _ in self.obs_charts.values():
            chart.message("Reading and conditioning the recorded strain…")

        def show(data: dict) -> None:
            if eid != self.obs_selected:
                return  # the user has since picked another experiment
            self.series = data
            for chart, draw in self.obs_charts.values():
                draw(chart, data)

        def failed(message: str) -> None:
            if eid == self.obs_selected:
                for chart, _ in self.obs_charts.values():
                    chart.message(f"Data unavailable: {message}")

        self.ask(lambda: self.client.call(f"experiments/{eid}"),
                 lambda e: self._write(self.obs_text, fmt.candidate(e)))
        self.ask(lambda: self.client.call(f"experiments/{eid}/series"), show, fail=failed)

    def open_plotly(self) -> None:
        if not self.series:
            return self.notify("Load an experiment's data first.", "warning")
        path = Path(tempfile.gettempdir()) / f"aether_{self.series['experiment']}.html"
        try:
            charts.plotly_html(self.series, path)
        except ImportError:
            return self.notify('Plotly is not installed. Run: pip install ".[plotly]"', "warning")
        webbrowser.open(path.as_uri())

    def preview(self) -> None:
        try:
            param, b = float(self.param.get()), float(self.impact.get())
        except ValueError:
            return self.notify("Parameter and impact must be numbers.", "error")
        model = self.model_pick.get()
        if model == "schwarzschild":
            param = 0.0
        self.curv.message("Calculating…")
        self.geo.message("Calculating…")

        def show(d: dict) -> None:
            charts.curvature(self.curv, d)
            charts.geodesic(self.geo, d)
            self._write(self.model_text, "\n\n".join(f"{k.capitalize()}: {v}" for k, v in d["info"].items())
                        + f"\n\nPhoton sphere r = {d['photon_sphere']:.5f} M, critical b = {d['critical_b']:.5f} M"
                        + "\nThis preview is not a recorded experiment.")

        def failed(message: str) -> None:
            self.curv.message(f"Not calculated: {message}")
            self.geo.message(f"Not calculated: {message}")

        self.ask(lambda: self.client.call("preview", model=model, param=param, b=b), show, fail=failed)

    # ---- commands: success is announced only from the backend's answer ------
    def engine(self, action: str) -> None:
        self.controls[action].config(state="disabled")
        self.ask(lambda: self.client.call(f"engine/{action}", {}),
                 lambda r: (self.notify(r["message"], "success"), self.refresh()), key=f"cmd:{action}")

    def submit(self, body: dict) -> None:
        if body["kind"] == "analyse" and not body["event"]:
            return self.notify("No event with both H1 and L1 data is registered.", "warning")

        def done(r: dict) -> None:
            if r.get("needs_rerun"):
                if vi.confirm(f"{r['message']} Run it again as a new experiment?", "Run again"):
                    self.submit({**body, "rerun": True})
                return
            self.notify(r["message"], "success")

        self.ask(lambda: self.client.call("tasks", body), done, key=f"submit:{body}")

    def queue_theory(self) -> None:
        model = self.model_pick.get()
        try:
            values = [0.0] if model == "schwarzschild" else [float(self.param.get())]
        except ValueError:
            return self.notify("Parameter must be a number.", "error")
        self.submit({"kind": "theory", "model": model, "values": values})

    def validate(self) -> None:
        if not self.exp_table.selected:
            return self.notify("Select a candidate experiment first.", "warning")
        self.submit({"kind": "validate", "experiment": self.exp_table.selected})

    # ---- reports --------------------------------------------------------------
    def open_report(self, eid: str | None) -> None:
        if not eid:
            return self.notify("Select an experiment first.", "warning")
        self.report_table.selected = eid
        self.show("Reports")
        self.load_report(eid)

    def load_report(self, eid: str) -> None:
        def show(r: dict) -> None:
            self.report = r
            self._write(self.report_text, r["markdown"])
            if not r["images"]:
                return self.report_chart.message("This report has no figure.")
            from io import BytesIO

            from matplotlib.image import imread
            ax = self.report_chart.axes()[0, 0]
            ax.imshow(imread(BytesIO(base64.b64decode(next(iter(r["images"].values())))), format="png"))
            ax.axis("off")
            self.report_chart.done()

        self.ask(lambda: self.client.call(f"reports/{eid}"), show)

    def export_report(self) -> None:
        if not self.report:
            return self.notify("Select a report first.", "warning")
        path = vi.save_file("Export report", ".md", (("Markdown", "*.md"),))
        if path:
            self.write_report(Path(path))

    def write_report(self, path: Path) -> None:
        try:
            path.write_text(self.report["markdown"], encoding="utf-8")
            for name, data in self.report["images"].items():
                (path.parent / name).write_bytes(base64.b64decode(data))
        except OSError as exc:
            return self.notify(f"Export failed: {exc}", "error")
        self.notify(f"Exported to {path}", "success")

    def run(self) -> None:
        try:
            self.win.run()
        finally:
            self.pool.shutdown(wait=False, cancel_futures=True)


def launch(home: Path, port: int, autostart: bool = True) -> int:
    client = Client(home, port)
    if autostart:
        try:
            client.call("status")
        except Offline:
            if (home / "data" / "aether.db").exists():  # detached: outlives the window
                kw: dict = {"creationflags": 0x00000208} if sys.platform == "win32" else {"start_new_session": True}
                with open(home / "data" / "api.log", "ab") as log:
                    subprocess.Popen([sys.executable, "-m", "aether.cli.main", "--home", str(home), "serve",
                                      "--port", str(port)], stdin=subprocess.DEVNULL, stdout=log, stderr=log, **kw)
                time.sleep(1.5)
        except ApiError as exc:
            print(f"warning: {exc}", file=sys.stderr)
    Dashboard(client).run()
    return 0
