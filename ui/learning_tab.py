"""Вкладка «Обучение»: справочник, мини-тест, игра «Угадай алгоритм»."""

from __future__ import annotations

import html
import random

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QPlainTextEdit, QPushButton, QRadioButton, QSplitter, QTabWidget, QTableWidget,
    QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)

from algorithms import list_algorithms
from algorithms.base import SortStep
from data.generator import generate_array
from ui.learning_content import ALGORITHM_INFO, QUIZ
from visualization.visualizer_widget import DARK_PALETTE, LIGHT_PALETTE, VisualizerWidget


def _mono_font() -> QFont:
    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    font.setFamilies(["Consolas", "Courier New", font.family()])
    font.setPointSize(10)
    return font


# ===================================================================== справочник
class ReferenceTab(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._algos = list_algorithms()
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Алгоритм:"))
        self.combo = QComboBox()
        for a in self._algos:
            self.combo.addItem(f"{a.name_ru} ({a.name_en})", a.id)
        top.addWidget(self.combo)
        top.addStretch(1)
        root.addLayout(top)

        split = QSplitter(Qt.Orientation.Horizontal)
        self.text = QTextBrowser()
        split.addWidget(self.text)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        cx_box = QGroupBox("Сложность")
        cv = QVBoxLayout(cx_box)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["Показатель", "Значение"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        cv.addWidget(self.table)
        rv.addWidget(cx_box, 0)
        code_box = QGroupBox("Псевдокод")
        kv = QVBoxLayout(code_box)
        self.code = QPlainTextEdit()
        self.code.setReadOnly(True)
        self.code.setFont(_mono_font())
        self.code.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        kv.addWidget(self.code)
        rv.addWidget(code_box, 1)
        split.addWidget(right)
        split.setSizes([520, 480])
        root.addWidget(split, 1)

        self.combo.currentIndexChanged.connect(self._show)
        self._show()

    def _show(self) -> None:
        algo = self._algos[self.combo.currentIndex()]
        info = ALGORITHM_INFO[algo.id]
        md = algo.metadata
        li = lambda items: "".join(f"<li>{html.escape(x)}</li>" for x in items)  # noqa: E731
        self.text.setHtml(
            f"<h2>{html.escape(algo.name_ru)} <small>({html.escape(algo.name_en)})</small></h2>"
            f"<h3>Идея</h3><p>{html.escape(info.idea)}</p>"
            f"<h3>Плюсы</h3><ul>{li(info.pros)}</ul>"
            f"<h3>Минусы</h3><ul>{li(info.cons)}</ul>"
            f"<h3>Когда применять</h3><p>{html.escape(info.when)}</p>"
        )
        rows = [
            ("Лучший случай", md.best_time), ("Средний случай", md.average_time),
            ("Худший случай", md.worst_time), ("Память", md.space_complexity),
            ("Устойчивость", "устойчивая" if md.stable else "неустойчивая"),
        ]
        self.table.setRowCount(len(rows))
        for r, (k, v) in enumerate(rows):
            self.table.setItem(r, 0, QTableWidgetItem(k))
            self.table.setItem(r, 1, QTableWidgetItem(v))
        self.table.setFixedHeight(self.table.horizontalHeader().height() + 30 * len(rows) + 6)
        self.code.setPlainText(info.pseudocode)


# ======================================================================= мини-тест
class QuizTab(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._idx = 0
        self._score = 0
        self._answered = False
        root = QVBoxLayout(self)
        self.progress_label = QLabel()
        self.progress_label.setObjectName("hint")
        self.question = QLabel()
        self.question.setWordWrap(True)
        self.question.setStyleSheet("font-size: 13pt; font-weight: 600;")
        root.addWidget(self.progress_label)
        root.addWidget(self.question)

        self.group = QButtonGroup(self)
        self.radios: list[QRadioButton] = []
        for i in range(4):
            rb = QRadioButton()
            self.group.addButton(rb, i)
            self.radios.append(rb)
            root.addWidget(rb)

        self.feedback = QLabel()
        self.feedback.setWordWrap(True)
        root.addWidget(self.feedback)

        row = QHBoxLayout()
        self.check_btn = QPushButton("Проверить")
        self.check_btn.setObjectName("primary")
        self.next_btn = QPushButton("Далее")
        self.restart_btn = QPushButton("Пройти заново")
        row.addWidget(self.check_btn)
        row.addWidget(self.next_btn)
        row.addWidget(self.restart_btn)
        row.addStretch(1)
        root.addLayout(row)
        root.addStretch(1)

        self.check_btn.clicked.connect(self.check_answer)
        self.next_btn.clicked.connect(self.next_question)
        self.restart_btn.clicked.connect(self.restart)
        self.restart()

    @property
    def score(self) -> int:
        return self._score

    def restart(self) -> None:
        self._idx = 0
        self._score = 0
        self._show_question()

    def _show_question(self) -> None:
        q = QUIZ[self._idx]
        self._answered = False
        self.progress_label.setText(f"Вопрос {self._idx + 1} из {len(QUIZ)} · верно: {self._score}")
        self.question.setText(q.text)
        self.group.setExclusive(False)
        for i, rb in enumerate(self.radios):
            rb.setChecked(False)
            rb.setText(q.options[i])
            rb.setVisible(True)
            rb.setEnabled(True)
        self.group.setExclusive(True)
        self.feedback.setText("")
        self.check_btn.setEnabled(True)
        self.next_btn.setEnabled(False)
        self.next_btn.setText("Далее" if self._idx < len(QUIZ) - 1 else "Показать результат")

    def check_answer(self) -> None:
        if self._answered:
            return
        choice = self.group.checkedId()
        if choice < 0:
            self.feedback.setText("Сначала выберите вариант ответа.")
            return
        q = QUIZ[self._idx]
        self._answered = True
        if choice == q.correct:
            self._score += 1
            head = "✅ Верно!"
        else:
            head = f"❌ Неверно. Правильный ответ: «{q.options[q.correct]}»."
        self.feedback.setText(f"{head}\n{q.explanation}")
        for rb in self.radios:
            rb.setEnabled(False)
        self.check_btn.setEnabled(False)
        self.next_btn.setEnabled(True)
        self.progress_label.setText(f"Вопрос {self._idx + 1} из {len(QUIZ)} · верно: {self._score}")

    def next_question(self) -> None:
        if not self._answered:
            return
        if self._idx < len(QUIZ) - 1:
            self._idx += 1
            self._show_question()
        else:
            self._show_result()

    def percent(self) -> int:
        return round(100 * self._score / len(QUIZ))

    def _show_result(self) -> None:
        pct = self.percent()
        verdict = (
            "Отлично!" if pct >= 90 else "Хорошо." if pct >= 70
            else "Неплохо, но стоит повторить справочник." if pct >= 50
            else "Загляните в «Справочник алгоритмов» и попробуйте снова."
        )
        self.progress_label.setText("Тест завершён")
        self.question.setText(f"Ваш результат: {self._score} из {len(QUIZ)} — {pct}%")
        for rb in self.radios:
            rb.setVisible(False)
        self.feedback.setText(verdict)
        self.check_btn.setEnabled(False)
        self.next_btn.setEnabled(False)


# ======================================================================= игра
class GuessGameTab(QWidget):
    FRAME_MS = 70
    ARRAY_SIZE = 24

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._algos = list_algorithms()
        self._rng = random.Random()
        self._steps: list[SortStep] = []
        self._pos = 0
        self._target_id: str | None = None
        self._answered = False
        self._total = 0
        self._correct = 0
        self._timer = QTimer(self)
        self._timer.setInterval(self.FRAME_MS)
        self._timer.timeout.connect(self._tick)

        root = QVBoxLayout(self)
        self.score_label = QLabel()
        self.score_label.setObjectName("hint")
        root.addWidget(self.score_label)
        self.visualizer = VisualizerWidget()
        root.addWidget(self.visualizer, 1)

        ctrl = QHBoxLayout()
        self.new_btn = QPushButton("🎲 Новый раунд")
        self.new_btn.setObjectName("primary")
        self.replay_btn = QPushButton("↺ Повторить анимацию")
        ctrl.addWidget(self.new_btn)
        ctrl.addWidget(self.replay_btn)
        ctrl.addStretch(1)
        root.addLayout(ctrl)

        box = QGroupBox("Какой это алгоритм?")
        grid = QGridLayout(box)
        self.answer_btns: dict[str, QPushButton] = {}
        for i, a in enumerate(self._algos):
            b = QPushButton(a.name_ru)
            b.clicked.connect(lambda _=False, aid=a.id: self.answer(aid))
            self.answer_btns[a.id] = b
            grid.addWidget(b, i // 3, i % 3)
        root.addWidget(box)

        self.result_label = QTextBrowser()
        self.result_label.setMaximumHeight(120)
        root.addWidget(self.result_label)

        self.new_btn.clicked.connect(self.new_round)
        self.replay_btn.clicked.connect(self.replay)
        self._update_score()
        self._set_answers_enabled(False)
        self.replay_btn.setEnabled(False)
        self.visualizer.set_array(
            generate_array(self.ARRAY_SIZE, "random", seed=4517),
            "Нажмите «Новый раунд», чтобы запустить скрытый алгоритм.",
        )

    def set_dark(self, dark: bool) -> None:
        self.visualizer.set_palette(DARK_PALETTE if dark else LIGHT_PALETTE)

    def _update_score(self) -> None:
        self.score_label.setText(f"Счёт: {self._correct} из {self._total}")

    def _set_answers_enabled(self, enabled: bool) -> None:
        for b in self.answer_btns.values():
            b.setEnabled(enabled)

    def new_round(self) -> None:
        algo = self._rng.choice(self._algos)
        kind = self._rng.choice(["random", "random", "reversed", "nearly_sorted"])
        arr = generate_array(self.ARRAY_SIZE, kind, seed=self._rng.randint(0, 999_999))
        self._target_id = algo.id
        self._steps = list(algo.steps(arr))
        self._initial = arr
        self._answered = False
        self.result_label.setHtml("")
        self._set_answers_enabled(True)
        self.replay_btn.setEnabled(True)
        self.replay()

    def replay(self) -> None:
        if not self._steps:
            return
        self._pos = 0
        self.visualizer.set_array(self._initial, "Скрытый алгоритм работает… Угадайте его!")
        self._timer.start()

    def _tick(self) -> None:
        if self._pos >= len(self._steps):
            self._timer.stop()
            return
        self.visualizer.set_step(self._steps[self._pos])
        # Название алгоритма в описании шага может выдать ответ — скрываем до ответа.
        if not self._answered:
            self.visualizer.set_description("Скрытый алгоритм работает… Угадайте его!")
        self._pos += 1

    def answer(self, algo_id: str) -> None:
        if self._answered or self._target_id is None:
            return
        self._answered = True
        self._timer.stop()
        self._total += 1
        ok = algo_id == self._target_id
        if ok:
            self._correct += 1
        target = next(a for a in self._algos if a.id == self._target_id)
        info = ALGORITHM_INFO[target.id]
        verdict = (
            "<b>✅ Верно!</b>" if ok
            else f"<b>❌ Неверно.</b> Это была «{html.escape(target.name_ru)}»."
        )
        self.result_label.setHtml(
            f"{verdict}<br>Алгоритм: <b>{html.escape(target.name_ru)}</b>. "
            f"{html.escape(info.visual_hint)}"
        )
        self._set_answers_enabled(False)
        self._update_score()
        # показываем финальное состояние
        if self._steps:
            self.visualizer.set_step(self._steps[-1])
            self.visualizer.set_description(f"Это {target.name_ru}.")

    def stop(self) -> None:
        self._timer.stop()


# ======================================================================= контейнер
class LearningTab(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        self.sub_tabs = QTabWidget()
        self.reference_tab = ReferenceTab()
        self.quiz_tab = QuizTab()
        self.guess_tab = GuessGameTab()
        self.sub_tabs.addTab(self.reference_tab, "Справочник алгоритмов")
        self.sub_tabs.addTab(self.quiz_tab, "Мини-тест")
        self.sub_tabs.addTab(self.guess_tab, "Угадай алгоритм")
        lay.addWidget(self.sub_tabs)

    def set_dark(self, dark: bool) -> None:
        self.guess_tab.set_dark(dark)
