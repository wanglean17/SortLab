"""Вкладка «Сравнение»: один массив — несколько алгоритмов."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QLabel, QMessageBox, QProgressBar, QPushButton, QSpinBox, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from algorithms import SortResult, get_algorithm
from analysis.export import (
    COMPARISON_HEADERS, ComparisonRow, build_comparison_rows, write_comparison_csv,
)
from data.generator import DATASET_LABELS_RU, DATASET_TYPES, MAX_SIZE, MIN_SIZE, generate_array
from ui.plot_canvas import ALGO_COLORS, MplCanvas
from ui.widgets import AlgorithmChecklist, make_seed_edit, parse_seed
from ui.workers import TaskWorker, shutdown_worker

METRICS = (
    ("time", "Время (с)"),
    ("comparisons", "Сравнения"),
    ("swaps", "Перестановки"),
)


class ComparisonTab(QWidget):
    """Сравнение выбранных алгоритмов на одном и том же массиве."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._worker: TaskWorker | None = None
        self._rows: list[ComparisonRow] = []
        self._dark = False
        self._build_ui()
        self._redraw_plot()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)

        left = QWidget()
        left.setFixedWidth(350)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)

        self.checklist = AlgorithmChecklist()
        lv.addWidget(self.checklist)

        box = QGroupBox("Входной массив")
        form = QFormLayout(box)
        self.size_spin = QSpinBox()
        self.size_spin.setRange(MIN_SIZE, MAX_SIZE)
        self.size_spin.setValue(1000)
        self.type_combo = QComboBox()
        for t in DATASET_TYPES:
            self.type_combo.addItem(DATASET_LABELS_RU[t], t)
        self.seed_edit = make_seed_edit()
        form.addRow("Размер n", self.size_spin)
        form.addRow("Тип массива", self.type_combo)
        form.addRow("Seed", self.seed_edit)
        hint = QLabel(
            "Квадратичные алгоритмы на n ≈ 10 000 могут считаться десятки секунд; "
            "отмена срабатывает после завершения текущего алгоритма."
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        form.addRow(hint)
        lv.addWidget(box)

        self.run_btn = QPushButton("Сравнить")
        self.run_btn.setObjectName("primary")
        self.run_btn.clicked.connect(self.start_comparison)
        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel)
        btns = QHBoxLayout()
        btns.addWidget(self.run_btn)
        btns.addWidget(self.cancel_btn)
        lv.addLayout(btns)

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

        self.table = QTableWidget(0, len(COMPARISON_HEADERS))
        self.table.setHorizontalHeaderLabels(list(COMPARISON_HEADERS))
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        right.addWidget(self.table)

        plot_box = QWidget()
        pv = QVBoxLayout(plot_box)
        pv.setContentsMargins(0, 0, 0, 0)
        ctrl = QHBoxLayout()
        ctrl.addWidget(QLabel("Метрика:"))
        self.metric_combo = QComboBox()
        for key, title in METRICS:
            self.metric_combo.addItem(title, key)
        self.log_check = QCheckBox("Логарифмическая шкала Y")
        ctrl.addWidget(self.metric_combo)
        ctrl.addWidget(self.log_check)
        ctrl.addStretch(1)
        self.csv_btn = QPushButton("Экспорт таблицы в CSV")
        self.png_btn = QPushButton("Сохранить график в PNG")
        ctrl.addWidget(self.csv_btn)
        ctrl.addWidget(self.png_btn)
        pv.addLayout(ctrl)
        self.canvas = MplCanvas()
        pv.addWidget(self.canvas, 1)
        right.addWidget(plot_box)
        right.setSizes([220, 420])

        root.addWidget(left)
        root.addWidget(right, 1)

        self.metric_combo.currentIndexChanged.connect(self._redraw_plot)
        self.log_check.toggled.connect(self._redraw_plot)
        self.csv_btn.clicked.connect(lambda: self.export_csv())
        self.png_btn.clicked.connect(lambda: self.export_png())
        self._update_export_buttons()

    # -------------------------------------------------------------- запуск
    @property
    def is_running(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    def start_comparison(self) -> None:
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
        size = self.size_spin.value()
        dataset = self.type_combo.currentData()

        def task(progress, is_cancelled):
            progress(0, len(ids), "Генерация массива…")
            arr = generate_array(size, dataset, seed=seed)
            results: dict[str, SortResult] = {}
            for i, algo_id in enumerate(ids):
                if is_cancelled():
                    break
                algo = get_algorithm(algo_id)
                progress(i, len(ids), f"Считается: {algo.name_ru} (n={size})…")
                results[algo_id] = algo.run(arr.copy())
            progress(len(results), len(ids), "Завершено")
            return results

        self._worker = TaskWorker(task, self)
        self._worker.progress.connect(self._on_progress)
        self._worker.succeeded.connect(self._on_done)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._on_thread_finished)
        self._order = ids
        self._set_running(True)
        self.progress.setRange(0, len(ids))
        self.progress.setValue(0)
        self._worker.start()

    def cancel(self) -> None:
        if self._worker is not None and self.is_running:
            self._worker.cancel()
            self.status_label.setText("Отмена… дождёмся окончания текущего алгоритма.")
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

    def _on_done(self, results: dict[str, SortResult]) -> None:
        cancelled = self._worker is not None and self._worker.is_cancelled()
        if results:
            self._rows = build_comparison_rows(results, self._order)
            self._fill_table()
            self._redraw_plot()
        self.status_label.setText(
            "Отменено пользователем (показаны завершённые алгоритмы)." if cancelled
            else f"Готово: {len(results)} алг."
        )

    def _on_failed(self, message: str) -> None:
        self.status_label.setText("Ошибка расчёта.")
        QMessageBox.critical(self, "SortLab", f"Ошибка при расчёте:\n{message}")

    def _on_thread_finished(self) -> None:
        self._set_running(False)
        self._update_export_buttons()

    # ------------------------------------------------------------- вывод
    def _fill_table(self) -> None:
        self.table.setRowCount(len(self._rows))
        for r, row in enumerate(self._rows):
            for c, text in enumerate(row.as_csv_row()):
                item = QTableWidgetItem(text)
                if 1 <= c <= 5:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(r, c, item)

    def _redraw_plot(self) -> None:
        self.canvas.dark = self._dark
        if not self._rows:
            self.canvas.show_message("Нет данных. Нажмите «Сравнить».")
            return
        key = self.metric_combo.currentData()
        title = self.metric_combo.currentText()
        values = [
            {"time": r.time, "comparisons": r.comparisons, "swaps": r.swaps}[key] for r in self._rows
        ]
        ax = self.canvas.prepare()
        bars = ax.bar(
            [r.name for r in self._rows], values,
            color=[ALGO_COLORS.get(r.algorithm_id, "#64748B") for r in self._rows],
        )
        if self.log_check.isChecked() and any(v > 0 for v in values):
            ax.set_yscale("log")
        ax.set_ylabel(title)
        ax.set_title(f"Сравнение алгоритмов: {title}")
        ax.tick_params(axis="x", labelrotation=20)
        for bar, v in zip(bars, values):
            label = f"{v:.4f}" if key == "time" else str(v)
            ax.annotate(
                label, (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                ha="center", va="bottom", fontsize=8, xytext=(0, 2), textcoords="offset points",
                color=("#E2E8F0" if self._dark else "#1E293B"),
            )
        self.canvas.finalize(legend=False)

    def set_dark(self, dark: bool) -> None:
        self._dark = dark
        self._redraw_plot()

    def _update_export_buttons(self) -> None:
        has = bool(self._rows)
        self.csv_btn.setEnabled(has)
        self.png_btn.setEnabled(has)

    # ----------------------------------------------------------- экспорт
    def export_csv(self, path: str | None = None) -> str | None:
        if not self._rows:
            return None
        if path is None:
            path, _ = QFileDialog.getSaveFileName(
                self, "Экспорт таблицы в CSV", "comparison.csv", "CSV (*.csv)"
            )
            if not path:
                return None
        write_comparison_csv(self._rows, path)
        self.status_label.setText(f"Таблица сохранена: {path}")
        return path

    def export_png(self, path: str | None = None) -> str | None:
        if not self._rows:
            return None
        if path is None:
            path, _ = QFileDialog.getSaveFileName(
                self, "Сохранить график", "comparison.png", "PNG (*.png)"
            )
            if not path:
                return None
        self.canvas.save_png(path)
        self.status_label.setText(f"График сохранён: {path}")
        return path
