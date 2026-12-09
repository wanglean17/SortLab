"""Вкладка «Визуализация»: управление данными, воспроизведение и статистика."""

from __future__ import annotations

import random
from typing import Iterator

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIntValidator
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFormLayout, QFrame, QGridLayout, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSlider, QSpinBox,
    QVBoxLayout, QWidget,
)

from algorithms import SortAlgorithm, list_algorithms
from algorithms.base import SortStep
from data.generator import (
    DATASET_LABELS_RU, DATASET_TYPES, DEFAULT_SEED, generate_array, load_array_from_file,
)
from visualization.visualizer_widget import DARK_PALETTE, LIGHT_PALETTE, VisualizerWidget

ANIM_MIN_SIZE = 10
ANIM_MAX_SIZE = 200
ANIM_DEFAULT_SIZE = 30


def _scroll(widget: QWidget, width: int) -> QScrollArea:
    area = QScrollArea()
    area.setWidget(widget)
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setFixedWidth(width)
    return area


class VisualizationTab(QWidget):
    """Полноценная вкладка интерактивной визуализации сортировок."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._algorithms: list[SortAlgorithm] = list_algorithms()
        self._source: list[int] = []
        self._steps: Iterator[SortStep] | None = None
        self._finished = False
        self._started = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)

        self._build_ui()
        self._generate()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        # --- левая панель
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(2, 2, 6, 2)
        lv.setSpacing(8)

        data_box = QGroupBox("Данные")
        form = QFormLayout(data_box)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.algo_combo = QComboBox()
        for a in self._algorithms:
            self.algo_combo.addItem(f"{a.name_ru} ({a.name_en})", a.id)
        self.type_combo = QComboBox()
        for c in (self.algo_combo, self.type_combo):
            c.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            c.setMinimumContentsLength(8)
        for t in DATASET_TYPES:
            self.type_combo.addItem(DATASET_LABELS_RU[t], t)
        self.size_spin = QSpinBox()
        self.size_spin.setRange(ANIM_MIN_SIZE, ANIM_MAX_SIZE)
        self.size_spin.setValue(ANIM_DEFAULT_SIZE)
        self.seed_edit = QLineEdit(str(DEFAULT_SEED))
        self.seed_edit.setValidator(QIntValidator(0, 2_000_000_000, self))
        rnd_btn = QPushButton("🎲 Случайный seed")
        rnd_btn.clicked.connect(self._random_seed)
        form.addRow("Алгоритм", self.algo_combo)
        form.addRow("Тип массива", self.type_combo)
        form.addRow("Размер", self.size_spin)
        hint = QLabel(
            f"Для плавной анимации — {ANIM_MIN_SIZE}…{ANIM_MAX_SIZE} элементов. "
            "Массивы до 10 000 исследуются во вкладках «Сравнение» и «Эксперимент»."
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        form.addRow(hint)
        form.addRow("Seed", self.seed_edit)
        form.addRow(rnd_btn)
        gen_btn = QPushButton("Сгенерировать массив")
        gen_btn.setObjectName("primary")
        gen_btn.clicked.connect(self._generate)
        load_btn = QPushButton("Загрузить из файла (.txt/.csv)")
        load_btn.clicked.connect(self._load_file)
        form.addRow(gen_btn)
        form.addRow(load_btn)
        lv.addWidget(data_box)

        play_box = QGroupBox("Воспроизведение")
        pg = QGridLayout(play_box)
        self.start_btn = QPushButton("▶ Старт")
        self.start_btn.setObjectName("primary")
        self.pause_btn = QPushButton("⏸ Пауза")
        self.step_btn = QPushButton("⏭ Шаг")
        self.reset_btn = QPushButton("↺ Сброс")
        self.start_btn.clicked.connect(self._start)
        self.pause_btn.clicked.connect(self._pause)
        self.step_btn.clicked.connect(self._single_step)
        self.reset_btn.clicked.connect(self._reset)
        pg.addWidget(self.start_btn, 0, 0)
        pg.addWidget(self.pause_btn, 0, 1)
        pg.addWidget(self.step_btn, 1, 0)
        pg.addWidget(self.reset_btn, 1, 1)
        speed_row = QHBoxLayout()
        speed_row.addWidget(QLabel("Медленно"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(0, 100)
        self.speed_slider.setValue(60)
        self.speed_slider.valueChanged.connect(self._apply_speed)
        speed_row.addWidget(self.speed_slider, 1)
        speed_row.addWidget(QLabel("Быстро"))
        pg.addWidget(QLabel("Скорость анимации"), 2, 0, 1, 2)
        pg.addLayout(speed_row, 3, 0, 1, 2)
        self.speed_label = QLabel()
        self.speed_label.setObjectName("hint")
        pg.addWidget(self.speed_label, 4, 0, 1, 2)
        lv.addWidget(play_box)
        lv.addStretch(1)

        # --- центр
        self.visualizer = VisualizerWidget()
        self.visualizer.setStyleSheet("")
        center = QFrame()
        center.setObjectName("card")
        cl = QVBoxLayout(center)
        cl.setContentsMargins(4, 4, 4, 4)
        cl.addWidget(self.visualizer)

        # --- правая панель
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(6, 2, 2, 2)
        rv.setSpacing(8)

        live_box = QGroupBox("Живая статистика")
        lg = QGridLayout(live_box)
        self._stat_labels: dict[str, QLabel] = {}
        for row, (key, title) in enumerate([
            ("size", "Размер массива"), ("comparisons", "Сравнения"), ("swaps", "Перестановки"),
            ("iterations", "Итерации"), ("accesses", "Обращения к массиву"),
        ]):
            name = QLabel(title)
            name.setObjectName("statName")
            val = QLabel("0")
            val.setObjectName("statValue")
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            lg.addWidget(name, row, 0)
            lg.addWidget(val, row, 1)
            self._stat_labels[key] = val
        rv.addWidget(live_box)

        cx_box = QGroupBox("Теоретическая сложность")
        cg = QGridLayout(cx_box)
        self._cx_labels: dict[str, QLabel] = {}
        for row, (key, title) in enumerate([
            ("best", "Лучший случай"), ("avg", "Средний случай"), ("worst", "Худший случай"),
            ("space", "Память"), ("stable", "Устойчивость"),
        ]):
            name = QLabel(title)
            name.setObjectName("statName")
            val = QLabel("—")
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            val.setWordWrap(True)
            cg.addWidget(name, row, 0)
            cg.addWidget(val, row, 1)
            self._cx_labels[key] = val
        rv.addWidget(cx_box)

        time_box = QGroupBox("Чистое время сортировки (без анимации)")
        tl = QVBoxLayout(time_box)
        self.pure_time_label = QLabel("—")
        self.pure_time_label.setObjectName("statValue")
        self.pure_time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note = QLabel("Измеряется вызовом run() на копии исходного массива.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        tl.addWidget(self.pure_time_label)
        tl.addWidget(note)
        rv.addWidget(time_box)
        rv.addStretch(1)

        root.addWidget(_scroll(left, 350))
        root.addWidget(center, 1)
        root.addWidget(_scroll(right, 300))

        self.algo_combo.currentIndexChanged.connect(self._on_algorithm_changed)
        self._apply_speed()
        self._update_buttons()

    # ----------------------------------------------------------- helpers
    @property
    def algorithm(self) -> SortAlgorithm:
        return self._algorithms[self.algo_combo.currentIndex()]

    def set_dark(self, dark: bool) -> None:
        self.visualizer.set_palette(DARK_PALETTE if dark else LIGHT_PALETTE)

    def _parse_seed(self) -> int | None:
        text = self.seed_edit.text().strip()
        if not text:
            return None
        try:
            return int(text)
        except ValueError:
            return None

    def _random_seed(self) -> None:
        self.seed_edit.setText(str(random.randint(0, 999_999)))
        self._generate()

    def _apply_speed(self) -> None:
        v = self.speed_slider.value()
        interval = max(2, int(round(1000 * (0.002 ** (v / 100)))))  # 1000 мс … 2 мс
        self._timer.setInterval(interval)
        self.speed_label.setText(f"Интервал шага: {interval} мс")

    def _update_buttons(self) -> None:
        running = self._timer.isActive()
        self.start_btn.setEnabled(not running and not self._finished)
        self.pause_btn.setEnabled(running)
        self.step_btn.setEnabled(not running and not self._finished)

    def _set_stats(self, step: SortStep | None) -> None:
        m = step.metrics if step is not None else None
        self._stat_labels["size"].setText(str(len(self._source)))
        self._stat_labels["comparisons"].setText(str(m.comparisons if m else 0))
        self._stat_labels["swaps"].setText(str(m.swaps if m else 0))
        self._stat_labels["iterations"].setText(str(m.iterations if m else 0))
        self._stat_labels["accesses"].setText(str(m.array_accesses if m else 0))

    def _update_algorithm_info(self) -> None:
        md = self.algorithm.metadata
        self._cx_labels["best"].setText(md.best_time)
        self._cx_labels["avg"].setText(md.average_time)
        self._cx_labels["worst"].setText(md.worst_time)
        self._cx_labels["space"].setText(md.space_complexity)
        self._cx_labels["stable"].setText("устойчивая" if md.stable else "неустойчивая")
        self._update_pure_time()

    def _update_pure_time(self) -> None:
        if not self._source:
            self.pure_time_label.setText("—")
            return
        res = self.algorithm.run(list(self._source))
        ms = res.metrics.execution_time * 1000
        self.pure_time_label.setText(f"{ms:.4f} мс" if ms < 1000 else f"{ms / 1000:.3f} с")

    # ----------------------------------------------------------- actions
    def set_array(self, arr: list[int], message: str) -> None:
        self._timer.stop()
        self._source = list(arr)
        self._reset(message)
        self._update_algorithm_info()

    def _generate(self) -> None:
        seed = self._parse_seed()
        if seed is None and self.seed_edit.text().strip():
            QMessageBox.warning(self, "SortLab", "Seed должен быть целым неотрицательным числом.")
            return
        arr = generate_array(
            self.size_spin.value(), self.type_combo.currentData(), seed=seed
        )
        self.set_array(arr, "Массив сгенерирован. Нажмите «Старт» или «Шаг».")

    def _load_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Загрузить массив", "", "Данные (*.txt *.csv);;Все файлы (*)"
        )
        if not path:
            return
        try:
            arr = load_array_from_file(path, max_size=ANIM_MAX_SIZE)
        except Exception as exc:  # noqa: BLE001 — показываем пользователю любую ошибку чтения
            QMessageBox.warning(
                self, "SortLab",
                f"Не удалось загрузить файл (для анимации допустимо до {ANIM_MAX_SIZE} чисел):\n{exc}",
            )
            return
        if not arr:
            QMessageBox.warning(self, "SortLab", "В файле нет целых чисел.")
            return
        self.set_array(arr, f"Загружено {len(arr)} чисел из файла. Нажмите «Старт» или «Шаг».")

    def _on_algorithm_changed(self) -> None:
        self._timer.stop()
        self._reset("Алгоритм изменён. Нажмите «Старт» или «Шаг».")
        self._update_algorithm_info()

    def _reset(self, message: str | None = None) -> None:
        self._timer.stop()
        self._steps = None
        self._finished = False
        self._started = False
        self.visualizer.set_array(
            self._source, message if isinstance(message, str) else "Сброс. Нажмите «Старт» или «Шаг»."
        )
        self._set_stats(None)
        self._update_buttons()

    def _next_step(self) -> bool:
        """Выполняет один шаг; возвращает False, если алгоритм завершён."""
        if self._finished or not self._source:
            return False
        if self._steps is None:
            self._steps = self.algorithm.steps(list(self._source))
        try:
            step = next(self._steps)
        except StopIteration:
            self._finish()
            return False
        self._started = True
        self.visualizer.set_step(step)
        self._set_stats(step)
        return True

    def _finish(self) -> None:
        self._finished = True
        self._timer.stop()
        self._update_buttons()

    def _on_tick(self) -> None:
        if not self._next_step():
            self._finish()

    def _start(self) -> None:
        if self._finished or not self._source:
            return
        self._timer.start()
        self._update_buttons()

    def _pause(self) -> None:
        self._timer.stop()
        self._update_buttons()

    def _single_step(self) -> None:
        if not self._timer.isActive():
            self._next_step()
            self._update_buttons()


