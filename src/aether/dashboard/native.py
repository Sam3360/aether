"""Native Tkinter/ttk components used where VibeUI 3.0.0 does not provide what AETHER needs.

Each is created inside a plain frame: either one yielded by VibeUI's public `column()` context
(see `host`) or a native tab. Only `pack` is used inside those frames, matching VibeUI.
"""
from __future__ import annotations

import tkinter as tk
from contextlib import contextmanager
from tkinter import ttk

import vibe as vi

BG, PANEL, FG, MUTED, LINE, ACCENT = "#0f151c", "#151e28", "#dbe4ea", "#8d9dab", "#2b3946", "#5aa9c9"


def style(root: tk.Misc, font: str) -> None:
    s = ttk.Style(root)
    flat = {"bordercolor": LINE, "lightcolor": PANEL, "darkcolor": PANEL}
    s.configure("A.Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=22, **flat)
    s.map("A.Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#06131a")])
    s.configure("A.Treeview.Heading", background=BG, foreground=MUTED, relief="flat", font=(font, 9, "bold"), **flat)
    s.map("A.Treeview.Heading", background=[("active", LINE)])
    s.configure("A.TNotebook", background=BG, **flat)
    s.configure("A.TNotebook.Tab", background=PANEL, foreground=FG, padding=(12, 5), **flat)
    s.map("A.TNotebook.Tab", background=[("selected", ACCENT)], foreground=[("selected", "#06131a")])
    for name in ("A.Vertical.TScrollbar",):
        s.configure(name, background=LINE, troughcolor=PANEL, arrowcolor=FG, **flat)
    # readonly comboboxes are unreadable with some custom VibeUI themes
    s.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", FG)])
    s.map("Vibe.TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", FG)],
          selectbackground=[("readonly", PANEL)], selectforeground=[("readonly", FG)])
    s.configure("Vibe.TCombobox", arrowcolor=FG, **flat)


@contextmanager
def host(win: vi.Window, expand: bool = False):
    """A frame inside the current VibeUI container that native widgets can safely fill."""
    with win.column(expand=expand) as frame:
        frame.pack_configure(fill="both" if expand else "x", expand=expand)
        yield frame


def scrolled(parent: tk.Misc, widget_factory, expand: bool = True):
    frame = tk.Frame(parent, bg=LINE, bd=0)
    frame.pack(fill="both", expand=expand, pady=3)
    widget = widget_factory(frame)
    bar = ttk.Scrollbar(frame, orient="vertical", command=widget.yview, style="A.Vertical.TScrollbar")
    widget.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    widget.pack(side="left", fill="both", expand=True, padx=1, pady=1)
    return widget


class Table:
    """ttk.Treeview: VibeUI's table lacks column widths, selection callbacks and scrolling."""

    def __init__(self, parent: tk.Misc, columns: list[tuple[str, int]], height: int, on_select=None,
                 expand: bool = False):
        names = [c for c, _ in columns]
        self.tree = scrolled(parent, lambda f: ttk.Treeview(f, columns=names, show="headings", height=height,
                                                             style="A.Treeview", selectmode="browse"), expand)
        for name, width in columns:
            self.tree.heading(name, text=name, anchor="w")
            self.tree.column(name, width=width, minwidth=60, stretch=True, anchor="w")
        self.selected: str | None = None
        self.on_select = on_select
        self.tree.bind("<<TreeviewSelect>>", self._picked)

    def _picked(self, _=None) -> None:
        sel = self.tree.selection()
        if sel and sel[0] != self.selected:
            self.selected = sel[0]
            if self.on_select:
                self.on_select(sel[0])

    def fill(self, rows: list[tuple[str, list]]) -> None:
        self.tree.delete(*self.tree.get_children())
        for key, values in rows:
            self.tree.insert("", "end", iid=str(key), values=[str(v) for v in values])
        if self.selected and self.tree.exists(self.selected):
            self.tree.selection_set(self.selected)


class Text:
    """Read-only scrolled tk.Text: VibeUI's textarea cannot expand or scroll."""

    def __init__(self, parent: tk.Misc, rows: int, font: str, expand: bool = True):
        self.widget = scrolled(parent, lambda f: tk.Text(f, height=rows, wrap="word", font=(font, 10), bg=PANEL,
                                                         fg=FG, relief="flat", insertbackground=FG,
                                                         highlightthickness=0, state="disabled"), expand)

    def set(self, value: str) -> None:
        if self.widget.get("1.0", "end-1c") == value:
            return  # keep the reader's scroll position across refreshes
        self.widget.configure(state="normal")
        self.widget.delete("1.0", "end")
        self.widget.insert("1.0", value)
        self.widget.configure(state="disabled")

    def get(self) -> str:
        return self.widget.get("1.0", "end-1c")


class Tabs:
    """ttk.Notebook: VibeUI's TabGroup offers no public way to make the notebook fill the window."""

    def __init__(self, parent: tk.Misc, names: list[str]):
        self.notebook = ttk.Notebook(parent, style="A.TNotebook")
        self.notebook.pack(fill="both", expand=True)
        self.frames = {n: tk.Frame(self.notebook, bg=BG) for n in names}
        for name, frame in self.frames.items():
            self.notebook.add(frame, text=name)

    def __getitem__(self, name: str) -> tk.Frame:
        return self.frames[name]

    def show(self, name: str) -> None:
        self.notebook.select(self.frames[name])
