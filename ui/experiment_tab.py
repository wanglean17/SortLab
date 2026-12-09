"""Вкладка «Эксперимент»: серия замеров по размерам n, графики и коэффициенты роста."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QSpinBox, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from analysis.benchmark import BenchmarkSeriesResult, run_benchmark_series
from analysis.export import compute_growth_rows, write_series_csv
from data.generator import DATASET_LABELS_RU, DATASET_TYPES, MAX_SIZE, MIN_SIZE
from ui.plot_canvas import ALGO_COLORS, MplCanvas
from ui.widgets import AlgorithmChecklist, make_seed_edit, parse_seed
from ui.workers import TaskWorker, shutdown_worker

PRESETS: tuple[tuple[str, tuple[int, ...] | None], ...] = (
    ("Быстрый (10, 100, 200, 400)", (10, 100, 200, 400)),
    ("Стандартный (10, 100, 500, 1000, 2000)", (10, 100, 500, 1000, 2000)),
    ("Полный до 10 000 (10, 100, 500, 1000, 5000, 10000)", (10, 100, 500, 1000, 5000, 10000)),
    ("Свой набор…", None),
)

METRICS = (
    ("time", "Время выполнения (с)"),
    ("comparisons", "Количество сравнений"),
    ("swaps", "Количество перестановок"),
)

TABLE_HEADERS = (
    "Алгоритм", "n", "Время (с)", "Сравнения", "Перестановки",
    "Рост n (x)", "Рост времени (x)", "Рост сравнений (x)", "Рост перестановок (x)",
)


def parse_sizes(text: str) -> list[int]:
    """Разбирает строку ``"10, 100 500"`` в отсортированный список уникальных размеров."""
    parts = text.replace(";", ",").replace(" ", ",").split(",")
    sizes = sorted({int(p) for p in parts if p.strip()})
    if not sizes:
        raise ValueError("Укажите хотя бы один размер.")
    if sizes[0] < MIN_SIZE or sizes[-1] > MAX_SIZE:
        raise ValueError(f"Размеры должны быть в диапазоне {MIN_SIZE}…{MAX_SIZE}.")
    return sizes


class ExperimentTab(QWidget):
    """Серия экспериментов с усреднением и анализом роста."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._worker: TaskWorker | None = None
        self._series: BenchmarkSeriesResult | None = None
        self._dark = False
        self._build_ui()
        self._on_preset_changed()
        self._redraw_plot()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)

        left = QWidget()
        left.setFixedWidth(350)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)

        box = QGroupBox("Параметры эксперимента")
        form = QFormLayout(box)
        self.preset_combo = QComboBox()
        for title, sizes in PRESETS:
            self.preset_combo.addItem(title, sizes)
        self.preset_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.preset_combo.setMinimumContentsLength(12)
        self.sizes_edit = QLineEdit()
        self.type_combo = QComboBox()
        for t in DATASET_TYPES:
            self.type_combo.addItem(DATASET_LABELS_RU[t], t)
        self.seed_edit = make_seed_edit()
        self.repeats_spin = QSpinBox()
        self.repeats_spin.setRange(1, 5)
        self.repeats_spin.setValue(3)
        form.addRow("Набор размеров", self.preset_combo)
        form.addRow("Размеры n", self.sizes_edit)
        form.addRow("Тип массива", self.type_combo)
        form.addRow("Seed", self.seed_edit)
        form.addRow("Повторы (1…5)", self.repeats_spin)
        lv.addWidget(box)

        self.checklist = AlgorithmChecklist()
        lv.addWidget(self.checklist)

        self.run_btn = QPushButton("Запустить эксперимент")
        self.run_btn.setObjectName("primary")
        self.run_btn.clicked.connect(self.start_experiment)
        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel)
        row = QHBoxLayout()
        row.addWidget(self.run_btn)
        row.addWidget(self.cancel_btn)
        lv.addLayout(row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.status_label = QLabel("Готово к запуску.")
        self.status_label.setObjectName("hint")
        self.status_label.setWordWrap(True)
        lv.addWidget(self.progress)
        lv.addWidget(self.status_label)
        lv.addStretch(1)

        right = QSplitter(Qt.Orientation.Vertical)
        plot_box = QWidget()
        pv = QVBoxLayout(plot_box)
        pv.setContentsMargins(0, 0, 0, 0)
        ctrl = QHBoxLayout()
        ctrl.addWidget(QLabel("График:"))
        self.metric_combo = QComboBox()
        for key, title in METRICS:
            self.metric_combo.addItem(title, key)
        self.log_check = QCheckBox("Логарифмическая ось Y")
        ctrl.addWidget(self.metric_combo)
        ctrl.addWidget(self.log_check)
        ctrl.addStretch(1)
        self.csv_btn = QPushButton("Экспорт результатов в CSV")
        self.png_btn = QPushButton("Сохранить график в PNG")
        ctrl.addWidget(self.csv_btn)
        ctrl.addWidget(self.png_btn)
        pv.addLayout(ctrl)
        self.canvas = MplCanvas()
        pv.addWidget(self.canvas, 1)
        right.addWidget(plot_box)

        self.table = QTableWidget(0, len(TABLE_HEADERS))
        self.table.setHorizontalHeaderLabels(list(TABLE_HEADERS))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        right.addWidget(self.table)
        right.setSizes([380, 240])

        root.addWidget(left)
        root.addWidget(right, 1)

        self.preset_combo.currentIndexChanged.connect(self._on_preset_changed)
        self.metric_combo.currentIndexChanged.connect(self._redraw_plot)
        self.log_check.toggled.connect(self._redraw_plot)
        self.csv_btn.clicked.connect(lambda: self.export_csv())
        self.png_btn.clicked.connect(lambda: self.export_png())
        self._update_export_buttons()

    def _on_preset_changed(self) -> None:
        sizes = self.preset_combo.currentData()
        if sizes is None:
            self.sizes_edit.setReadOnly(False)
            self.sizes_edit.setPlaceholderText("например: 10, 100, 1000")
        else:
            self.sizes_edit.setReadOnly(True)
            self.sizes_edit.setText(", ".join(map(str, sizes)))

    # -------------------------------------------------------------- запуск
    @property
    def is_running(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    def start_experiment(self) -> None:
        if self.is_running:
            return
        ids = self.checklist.selected_ids()
        if not ids:
            QMessageBox.warning(self, "SortLab", "Выберите хотя бы один алгоритм.")
            return
        seed = parse_seed(self.seed_edit)
        if seed is None:
            QMessageBox.warning(self, "SortLab", "Seed должен быть целым неотрицательным числом.")
            return
        try:
            sizes = parse_sizes(self.sizes_edit.text())
        except ValueError as exc:
            QMessageBox.warning(self, "SortLab", f"Некорректный набор размеров: {exc}")
            return
        dataset = self.type_combo.currentData()
        repeats = self.repeats_spin.value()

        def task(progress, is_cancelled):
            return run_benchmark_series(
                sizes=sizes, dataset_type=dataset, algorithms=ids, repeats=repeats, seed=seed,
                progress_callback=progress, is_cancelled=is_cancelled, on_start=progress,
            )

        self._worker = TaskWorker(task, self)
        self._worker.progress.connect(self._on_progress)
        self._worker.succeeded.connect(self._on_done)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._on_thread_finished)
        self._set_running(True)
        self.progress.setRange(0, len(sizes) * len(ids) * repeats)
        self.progress.setValue(0)
        self.status_label.setText("Запуск…")
        self._worker.start()

    def cancel(self) -> None:
        if self._worker is not None and self.is_running:
            self._worker.cancel()
            self.status_label.setText("Отмена… дождёмся окончания текущего запуска.")
            self.cancel_btn.setEnabled(False)

    def shutdown(self) -> None:
        shutdown_worker(self._worker)

    def _set_running(self, running: bool) -> None:
        self.run_btn.setEnabled(not running)
        self.cancel_btn.setEnabled(running)
        self.checklist.setEnabled(not running)

    def _on_progress(self, done: int, total: int, text: str) -> None:
        self.progress.setRange(0, max(total, 1))
        self.progress.setValue(done)
        self.status_label.setText(text)

    def _on_done(self, series: BenchmarkSeriesResult) -> None:
        if series.points:
            self._series = series
            self._fill_table()
            self._redraw_plot()
        self.status_label.setText(
            "Отменено пользователем (показаны завершённые точки)." if series.cancelled
            else f"Готово: {len(series.points)} точек."
        )

    def _on_failed(self, message: str) -> None:
        self.status_label.setText("Ошибка расчёта.")
        QMessageBox.critical(self, "SortLab", f"Ошибка при расчёте:\n{message}")

    def _on_thread_finished(self) -> None:
        self._set_running(False)
        self._update_export_buttons()

    # ------------------------------------------------------------- вывод
    @staticmethod
    def _fmt(v: float | None) -> str:
        return "—" if v is None else f"{v:.2f}"

    def _fill_table(self) -> None:
        assert self._series is not None
        rows = compute_growth_rows(self._series)
        self.table.setRowCount(len(rows))
        for r, g in enumerate(rows):
            p = g.point
            values = [
                p.algorithm_name_ru, str(p.size), f"{p.avg_time:.6f}", str(p.comparisons),
                str(p.swaps), self._fmt(g.size_factor), self._fmt(g.time_factor),
                self._fmt(g.comparisons_factor), self._fmt(g.swaps_factor),
            ]
            for c, text in enumerate(values):
                item = QTableWidgetItem(text)
                if c >= 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)

    def _redraw_plot(self) -> None:
        self.canvas.dark = self._dark
        if self._series is None or not self._series.points:
            self.canvas.show_message("Нет данных. Запустите эксперимент.")
            return
        key = self.metric_combo.currentData()
        title = self.metric_combo.currentText()
        ax = self.canvas.prepare()
        for algo_id, pts in self._series.by_algorithm.items():
            pts = sorted(pts, key=lambda p: p.size)
            if not pts:
                continue
            ys = [{"time": p.avg_time, "comparisons": p.comparisons, "swaps": p.swaps}[key] for p in pts]
            ax.plot(
                [p.size for p in pts], ys, marker="o", linewidth=1.8,
                color=ALGO_COLORS.get(algo_id, "#64748B"), label=pts[0].algorithm_name_ru,
            )
        if self.log_check.isChecked():
            ax.set_yscale("log")
        ax.set_xlabel("Размер массива n")
        ax.set_ylabel(title)
        ax.set_title(f"{title} от n")
        self.canvas.finalize()

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        self._redraw_plot()

    def _update_export_buttons(self) -> None:
        has = self._series is not None and bool(self._series.points)
        self.csv_btn.setEnabled(has)
        self.png_btn.setEnabled(has)

    # ----------------------------------------------------------- экспорт
    def export_csv(self, path: str | None = None) -> str | None:
        if self._series is None:
            return None
        if path is None:
            path, _ = QFileDialog.getSaveFileName(
                self, "Экспорт результатов в CSV", "experiment.csv", "CSV (*.csv)"
            )
            if not path:
                return None
        write_series_csv(self._series, path)
        self.status_label.setText(f"Результаты сохранены: {path}")
        return path

    def export_png(self, path: str | None = None) -> str | None:
        if self._series is None:
            return None
        if path is None:
            path, _ = QFileDialog.getSaveFileName(
                self, "Сохранить график", "experiment.png", "PNG (*.png)"
            )
            if not path:
                return None
        self.canvas.save_png(path)
        self.status_label.setText(f"График сохранён: {path}")
        return path
