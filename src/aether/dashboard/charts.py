"""Matplotlib figures wrapped as a VibeUI custom widget (VibeUI has no charting)."""
from __future__ import annotations

import tkinter as tk

import numpy as np
import vibe as vi
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

BG, PANEL, FG, GRID = "#0f151c", "#151e28", "#c9d4dc", "#2b3946"
DETECTOR = {"H1": "#e0625a", "L1": "#55a8e0"}
MODEL = "#e8d9a8"


class Chart(vi.Widget):
    def build(self, container, theme):
        frame = tk.Frame(container, bg=PANEL)
        self.figure = Figure(figsize=(9, 4.8), dpi=96, facecolor=PANEL, layout="constrained")
        self.canvas = FigureCanvasTkAgg(self.figure, master=frame)
        bar = NavigationToolbar2Tk(self.canvas, frame, pack_toolbar=False)  # zoom, pan, save image
        for item in (bar, *bar.winfo_children()):  # the Tk toolbar defaults to a light grey
            item.config(background="#c9d4dc")
        bar.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.message("Nothing selected")
        return frame

    def axes(self, rows: int = 1, cols: int = 1):
        self.figure.clear()
        axes = self.figure.subplots(rows, cols, squeeze=False)
        for ax in axes.flat:
            ax.set_facecolor(BG)
            ax.tick_params(colors=FG, labelsize=8)
            ax.grid(True, color=GRID, linewidth=0.5)
            for s in ax.spines.values():
                s.set_color(GRID)
        return axes

    def label(self, ax, title: str, x: str = "", y: str = "") -> None:
        ax.set_title(title, color=FG, fontsize=10, loc="left")
        ax.set_xlabel(x, color=FG, fontsize=8)
        ax.set_ylabel(y, color=FG, fontsize=8)

    def message(self, text: str) -> None:
        self.figure.clear()
        self.figure.text(0.5, 0.5, text, ha="center", va="center", color=FG, wrap=True)
        self.canvas.draw_idle()

    def done(self) -> None:
        self.canvas.draw_idle()


def strain(chart: Chart, data: dict) -> None:
    axes = chart.axes(2, 1)
    for ax, (det, d) in zip(axes[:, 0], data["detectors"].items()):
        ax.plot(d["time"], d["whitened"], color=DETECTOR[det], lw=0.8, label=f"{det} data")
        ax.plot(d["time"], d["model"], color=MODEL, lw=1.1, label="best template")
        chart.label(ax, f"{det} whitened strain", "seconds from trigger", "noise σ")
        ax.legend(fontsize=8, facecolor=PANEL, labelcolor=FG, edgecolor=GRID)
    chart.done()


def spectrum(chart: Chart, data: dict) -> None:
    ax = chart.axes()[0, 0]
    for det, d in data["detectors"].items():
        ax.loglog(d["freq"], d["asd"], color=DETECTOR[det], lw=0.8, label=det)
    chart.label(ax, "Noise amplitude spectral density", "Hz", "strain / √Hz")
    ax.legend(fontsize=8, facecolor=PANEL, labelcolor=FG, edgecolor=GRID)
    chart.done()


def spectrogram(chart: Chart, data: dict) -> None:
    axes = chart.axes(1, 2)
    for ax, (det, d) in zip(axes[0], data["detectors"].items()):
        mesh = ax.pcolormesh(d["spec_time"], d["spec_freq"], np.array(d["spec_power"]), vmin=0, vmax=15,
                             shading="auto", cmap="cividis")
        chart.label(ax, f"{det} time-frequency power", "seconds from trigger", "Hz")
        ax.grid(False)
    chart.figure.colorbar(mesh, ax=list(axes[0]), label="power / median")
    chart.done()


def noise(chart: Chart, data: dict) -> None:
    axes = chart.axes(1, 2)
    x = np.linspace(-6, 6, 200)
    for ax, (det, d) in zip(axes[0], data["detectors"].items()):
        ax.semilogy(d["hist_x"], np.maximum(d["hist"], 1e-7), color=DETECTOR[det], drawstyle="steps-mid")
        ax.semilogy(x, np.exp(-x**2 / 2) / np.sqrt(2 * np.pi), color=MODEL, lw=1)
        ax.set_ylim(1e-6, 1)
        chart.label(ax, f"{det} whitened noise vs Gaussian", "noise σ", "density")
    chart.done()


def curvature(chart: Chart, d: dict) -> None:
    ax = chart.axes()[0, 0]
    ax.semilogy(d["r"], d["kretschmann"], color="#55a8e0", label=d["model"])
    ax.semilogy(d["r"], d["schwarzschild_kretschmann"], "--", color=MODEL, label="Schwarzschild")
    chart.label(ax, "Kretschmann curvature scalar (preview, not a recorded experiment)", "r / M", "K M⁴")
    ax.legend(fontsize=8, facecolor=PANEL, labelcolor=FG, edgecolor=GRID)
    chart.done()


def geodesic(chart: Chart, d: dict) -> None:
    ax = chart.axes()[0, 0]
    r, phi = np.array(d["path"]["r"]), np.array(d["path"]["phi"])
    ax.plot(r * np.cos(phi), r * np.sin(phi), color="#55a8e0")
    t = np.linspace(0, 2 * np.pi, 200)
    ax.plot(d["photon_sphere"] * np.cos(t), d["photon_sphere"] * np.sin(t), ":", color=MODEL)
    ax.set_aspect("equal")
    ax.set_xlim(-14, 14)
    ax.set_ylim(-14, 14)
    chart.label(ax, f"Light ray, b = {d['b']:g} M: {d['path']['outcome']} (dotted: photon sphere)", "x / M", "y / M")
    chart.done()


def plotly_html(data: dict, path) -> None:
    """Optional standalone interactive page; requires the 'plotly' extra."""
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    fig = make_subplots(rows=2, cols=1, subplot_titles=[f"{d} whitened strain" for d in data["detectors"]])
    for row, (det, d) in enumerate(data["detectors"].items(), 1):
        fig.add_trace(go.Scatter(x=d["time"], y=d["whitened"], name=det, line={"color": DETECTOR[det]}), row, 1)
        fig.add_trace(go.Scatter(x=d["time"], y=d["model"], name=f"{det} template", line={"color": MODEL}), row, 1)
    fig.update_layout(template="plotly_dark", title=f"{data['experiment']}: {data['note']}")
    fig.write_html(path, include_plotlyjs=True)
