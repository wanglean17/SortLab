"""Виджет визуализации сортировки: отрисовка столбцов через QPainter."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from algorithms.base import SortStep

VALUE_LABELS_MAX_SIZE = 35


@dataclass(frozen=True)
class VisualPalette:
    """Цвета визуализатора."""

    background: str
    normal: str
    comparing: str
    swapping: str
    pivot: str
    sorted: str
    text: str
    muted: str
    axis: str


LIGHT_PALETTE = VisualPalette(
    background="#FFFFFF", normal="#8FA3C0", comparing="#F59E0B", swapping="#DC2626",
    pivot="#7C3AED", sorted="#16A34A", text="#1E293B", muted="#64748B", axis="#94A3B8",
)
DARK_PALETTE = VisualPalette(
    background="#0F172A", normal="#64748B", comparing="#FBBF24", swapping="#F87171",
    pivot="#A78BFA", sorted="#4ADE80", text="#E2E8F0", muted="#94A3B8", axis="#475569",
)


class VisualizerWidget(QWidget):
    """Рисует массив вертикальными столбцами с подсветкой состояния шага."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._palette = LIGHT_PALETTE
        self._array: list[int] = []
        self._comparing: tuple[int, ...] = ()
        self._swapping: tuple[int, ...] = ()
        self._pivot: int | None = None
        self._sorted: frozenset[int] = frozenset()
        self._description = "Сгенерируйте массив и нажмите «Старт» или «Шаг»."
        self.setMinimumSize(420, 260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    # ------------------------------------------------------------------ API
    def set_palette(self, palette: VisualPalette) -> None:
        self._palette = palette
        self.update()

    def set_array(self, array: Sequence[int], description: str | None = None) -> None:
        """Показывает массив без подсветки."""
        self._array = list(array)
        self._comparing = ()
        self._swapping = ()
        self._pivot = None
        self._sorted = frozenset()
        if description is not None:
            self._description = description
        self.update()

    def set_step(self, step: SortStep) -> None:
        """Показывает состояние массива на шаге алгоритма."""
        self._array = list(step.array)
        self._comparing = tuple(step.comparing)
        self._swapping = tuple(step.swapping)
        self._pivot = step.pivot
        self._sorted = frozenset(step.sorted_indices)
        self._description = step.description
        self.update()

    def set_description(self, text: str) -> None:
        self._description = text
        self.update()

    @property
    def description(self) -> str:
        return self._description

    @property
    def array(self) -> list[int]:
        return list(self._array)

    # ------------------------------------------------------------ рисование
    def _color_for(self, index: int) -> QColor:
        p = self._palette
        if self._pivot is not None and index == self._pivot:
            return QColor(p.pivot)
        if index in self._swapping:
            return QColor(p.swapping)
        if index in self._comparing:
            return QColor(p.comparing)
        if index in self._sorted:
            return QColor(p.sorted)
        return QColor(p.normal)

    def _draw_legend(self, painter: QPainter, width: int) -> int:
        """Рисует легенду в верхней части; возвращает её высоту."""
        p = self._palette
        items = [
            ("Обычный", p.normal), ("Сравниваются", p.comparing),
            ("Перестановка / запись", p.swapping), ("Опорный (pivot)", p.pivot),
            ("Отсортировано", p.sorted),
        ]
        font = QFont(self.font())
        font.setPointSizeF(9.5)
        painter.setFont(font)
        fm = painter.fontMetrics()
        x, y, row_h = 12, 8, max(18, fm.height() + 4)
        for label, color in items:
            need = 16 + fm.horizontalAdvance(label) + 22
            if x + need > width - 8 and x > 12:
                x = 12
                y += row_h
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(QRectF(x, y + (row_h - 12) / 2, 12, 12), 3, 3)
            painter.setPen(QColor(p.text))
            painter.drawText(QRectF(x + 18, y, need, row_h), Qt.AlignmentFlag.AlignVCenter, label)
            x += need
        return y + row_h + 8

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        w, h = self.width(), self.height()
        painter.fillRect(self.rect(), QColor(p.background))

        top = self._draw_legend(painter, w)

        # строка комментария снизу
        font = QFont(self.font())
        font.setPointSizeF(10.5)
        font.setBold(True)
        painter.setFont(font)
        comment_h = painter.fontMetrics().height() * 2 + 8
        painter.setPen(QColor(p.text))
        painter.drawText(
            QRectF(12, h - comment_h - 4, w - 24, comment_h),
            Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
            self._description,
        )

        arr = self._array
        n = len(arr)
        if n == 0:
            return
        area_l, area_r = 12.0, w - 12.0
        area_t = top + 18  # место под подписи над столбцами
        area_b = h - comment_h - 12 - 18  # место под подписи под отрицательными
        if area_b - area_t < 20:
            return

        hi = max(0, max(arr))
        lo = min(0, min(arr))
        span = (hi - lo) or 1
        scale = (area_b - area_t) / span
        zero_y = area_t + hi * scale

        slot = (area_r - area_l) / n
        gap = 1.0 if slot < 6 else min(4.0, slot * 0.15)
        bar_w = max(1.0, slot - gap)

        show_values = n <= VALUE_LABELS_MAX_SIZE
        if show_values:
            vfont = QFont(self.font())
            vfont.setPointSizeF(max(6.5, min(10.0, bar_w / 3.2)))
            vfont.setBold(True)

        painter.setPen(Qt.PenStyle.NoPen)
        for i, v in enumerate(arr):
            x = area_l + i * slot + gap / 2
            bh = max(abs(v) * scale, 2.0)
            y = zero_y - bh if v >= 0 else zero_y
            painter.setBrush(self._color_for(i))
            painter.drawRoundedRect(QRectF(x, y, bar_w, bh), min(3.0, bar_w / 3), min(3.0, bar_w / 3))
            if show_values:
                painter.setFont(vfont)
                painter.setPen(QColor(p.text))
                if v >= 0:
                    r = QRectF(x - slot / 2, y - 16, bar_w + slot, 15)
                    flag = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom
                else:
                    r = QRectF(x - slot / 2, y + bh + 1, bar_w + slot, 15)
                    flag = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop
                painter.drawText(r, flag, str(v))
                painter.setPen(Qt.PenStyle.NoPen)

        if lo < 0:
            pen = QPen(QColor(p.axis))
            pen.setWidthF(1.5)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(int(area_l), int(zero_y), int(area_r), int(zero_y))
