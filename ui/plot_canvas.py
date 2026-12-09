"""Встроенный холст Matplotlib с поддержкой светлой/тёмной темы."""

from __future__ import annotations

from pathlib import Path

from matplotlib.axes import Axes
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

ALGO_COLORS: dict[str, str] = {
    "bubble": "#EF4444",
    "selection": "#F59E0B",
    "insertion": "#10B981",
    "merge": "#3B82F6",
    "quick": "#8B5CF6",
    "heap": "#EC4899",
}

_LIGHT = {"bg": "#FFFFFF", "fg": "#1E293B", "grid": "#E2E8F0"}
_DARK = {"bg": "#1E293B", "fg": "#E2E8F0", "grid": "#334155"}


class MplCanvas(FigureCanvasQTAgg):
    """Холст с одной осью; ``prepare()`` перед рисованием, ``finalize()`` после."""

    def __init__(self, parent=None) -> None:
        self.figure = Figure(figsize=(6, 3.6), dpi=100, layout="constrained")
        super().__init__(self.figure)
        self.setParent(parent)
        self.ax: Axes = self.figure.add_subplot(111)
        self.dark = False
        self.setMinimumHeight(220)

    @property
    def _c(self) -> dict[str, str]:
        return _DARK if self.dark else _LIGHT

    def prepare(self) -> Axes:
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        return self.ax

    def show_message(self, text: str) -> None:
        ax = self.prepare()
        ax.text(0.5, 0.5, text, ha="center", va="center", transform=ax.transAxes)
        ax.set_xticks([])
        ax.set_yticks([])
        self.finalize(legend=False)

    def finalize(self, legend: bool = True) -> None:
        c = self._c
        ax = self.ax
        self.figure.set_facecolor(c["bg"])
        ax.set_facecolor(c["bg"])
        ax.title.set_color(c["fg"])
        ax.xaxis.label.set_color(c["fg"])
        ax.yaxis.label.set_color(c["fg"])
        ax.tick_params(colors=c["fg"])
        for spine in ax.spines.values():
            spine.set_color(c["grid"])
        ax.grid(True, color=c["grid"], linewidth=0.7, alpha=0.9)
        ax.set_axisbelow(True)
        for text in ax.texts:
            text.set_color(c["fg"])
        if legend and ax.get_legend_handles_labels()[0]:
            leg = ax.legend(fontsize=8, facecolor=c["bg"], edgecolor=c["grid"])
            for t in leg.get_texts():
                t.set_color(c["fg"])
        self.draw()

    def save_png(self, path: str | Path) -> Path:
        target = Path(path)
        self.figure.savefig(target, dpi=150, facecolor=self.figure.get_facecolor(), format="png")
        return target
