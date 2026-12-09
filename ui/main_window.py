"""Главное окно SortLab."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QMainWindow, QPushButton, QTabWidget, QTextBrowser,
    QVBoxLayout, QWidget,
)

from ui.styles import get_stylesheet
from ui.visualization_tab import VisualizationTab

ABOUT_HTML = """
<h2>SortLab</h2>
<p>Учебное приложение для изучения, визуализации и экспериментального сравнения
классических алгоритмов сортировки: пузырьком, выбором, вставками, слиянием,
быстрой сортировки и пирамидальной сортировки.</p>

<h3>Архитектура</h3>
<ul>
<li><b>algorithms/</b> — алгоритмическое ядро: 6 сортировок с режимом анализа <code>run()</code>
и пошаговым режимом <code>steps()</code>, метрики (сравнения, перестановки, итерации, обращения, время).</li>
<li><b>data/</b> — генератор массивов (5 типов, воспроизводимый seed) и загрузка из .txt/.csv.</li>
<li><b>analysis/</b> — бенчмарки и серии замеров с колбэками прогресса и отмены.</li>
<li><b>visualization/</b> — виджет отрисовки столбцов через QPainter.</li>
<li><b>ui/</b> — интерфейс на PySide6: главное окно, вкладки, QSS-темы.</li>
<li><b>tests/</b> — автотесты pytest.</li>
</ul>

<h3>Команда группы 4517</h3>
<ul>
<li><b>М.Р. Рзаев</b> — руководитель проекта</li>
<li><b>К.А. Балакин</b> — ведущий разработчик ядра</li>
<li><b>Е.В. Авдошин</b> — разработчик UI/UX и визуализации</li>
<li><b>Н.В. Малашенко</b> — тестировщик и аналитик</li>
</ul>
"""


def _placeholder(text: str) -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    label = QLabel(text)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setObjectName("hint")
    label.setStyleSheet("font-size: 14pt;")
    lay.addWidget(label)
    return w


class MainWindow(QMainWindow):
    """Главное окно с вкладками."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SortLab — визуализация и анализ алгоритмов сортировки")
        self.resize(1280, 720)
        self.setMinimumSize(1000, 600)
        self._dark = False

        central = QWidget()
        central.setObjectName("root")
        lay = QVBoxLayout(central)
        lay.setContentsMargins(12, 8, 12, 12)

        top = QHBoxLayout()
        title = QLabel("SortLab")
        title.setObjectName("title")
        top.addWidget(title)
        top.addStretch(1)
        self.theme_btn = QPushButton("🌙 Тёмная тема")
        self.theme_btn.clicked.connect(self.toggle_theme)
        top.addWidget(self.theme_btn)
        lay.addLayout(top)

        self.tabs = QTabWidget()
        self.visualization_tab = VisualizationTab()
        self.tabs.addTab(self.visualization_tab, "Визуализация")
        self.tabs.addTab(_placeholder("Будет добавлено на этапе 3"), "Сравнение")
        self.tabs.addTab(_placeholder("Будет добавлено на этапе 3"), "Эксперимент")
        self.tabs.addTab(_placeholder("Будет добавлено на этапе 3"), "Обучение")
        about = QTextBrowser()
        about.setHtml(ABOUT_HTML)
        about.setOpenExternalLinks(False)
        self.tabs.addTab(about, "О проекте")
        lay.addWidget(self.tabs, 1)
        self.setCentralWidget(central)
        self._apply_theme()

    def toggle_theme(self) -> None:
        self._dark = not self._dark
        self._apply_theme()

    def _apply_theme(self) -> None:
        self.setStyleSheet(get_stylesheet(self._dark))
        self.visualization_tab.set_dark(self._dark)
        self.theme_btn.setText("☀ Светлая тема" if self._dark else "🌙 Тёмная тема")


def run_gui(argv: list[str] | None = None) -> int:
    """Запускает GUI-приложение."""
    import sys

    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()
