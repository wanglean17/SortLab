"""Общие виджеты для аналитических вкладок."""

from __future__ import annotations

from PySide6.QtGui import QIntValidator
from PySide6.QtWidgets import QCheckBox, QGridLayout, QGroupBox, QHBoxLayout, QLineEdit, QPushButton, QWidget

from algorithms import list_algorithms
from data.generator import DEFAULT_SEED


class AlgorithmChecklist(QGroupBox):
    """Чекбоксы выбора алгоритмов (по умолчанию выбраны все 6)."""

    def __init__(self, title: str = "Алгоритмы", parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        self._boxes: dict[str, QCheckBox] = {}
        grid = QGridLayout(self)
        grid.setSpacing(4)
        algos = list_algorithms()
        for i, algo in enumerate(algos):
            cb = QCheckBox(algo.name_ru)
            cb.setChecked(True)
            self._boxes[algo.id] = cb
            grid.addWidget(cb, i, 0, 1, 2)
        row = QHBoxLayout()
        all_btn = QPushButton("Все")
        none_btn = QPushButton("Снять")
        all_btn.clicked.connect(lambda: self.set_all(True))
        none_btn.clicked.connect(lambda: self.set_all(False))
        row.addWidget(all_btn)
        row.addWidget(none_btn)
        grid.addLayout(row, len(algos), 0, 1, 2)

    def set_all(self, checked: bool) -> None:
        for cb in self._boxes.values():
            cb.setChecked(checked)

    def set_selected(self, ids: list[str]) -> None:
        for algo_id, cb in self._boxes.items():
            cb.setChecked(algo_id in ids)

    def selected_ids(self) -> list[str]:
        return [i for i, cb in self._boxes.items() if cb.isChecked()]


def make_seed_edit(parent: QWidget | None = None) -> QLineEdit:
    edit = QLineEdit(str(DEFAULT_SEED), parent)
    edit.setValidator(QIntValidator(0, 2_000_000_000, edit))
    return edit


def parse_seed(edit: QLineEdit) -> int | None:
    """Возвращает seed или ``None`` при пустом/некорректном поле."""
    try:
        return int(edit.text().strip())
    except ValueError:
        return None
