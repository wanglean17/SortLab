"""Тесты аналитики, экспорта и аналитических вкладок GUI (offscreen)."""

from __future__ import annotations

import csv
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from algorithms import list_algorithms
from analysis.benchmark import benchmark_on_array, run_benchmark_series
from analysis.export import (
    COMPARISON_HEADERS, SERIES_HEADERS, build_comparison_rows, compute_growth_rows,
    write_comparison_csv, write_series_csv,
)
from data.generator import generate_array


def _read(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.reader(fh, delimiter=";"))


def test_comparison_csv(tmp_path):
    arr = generate_array(50, "random", seed=4517)
    rows = build_comparison_rows(benchmark_on_array(arr))
    assert [r.algorithm_id for r in rows] == [a.id for a in list_algorithms()]
    out = _read(write_comparison_csv(rows, tmp_path / "c.csv"))
    assert tuple(out[0]) == COMPARISON_HEADERS
    assert len(out) == 7
    assert all(len(r) == len(COMPARISON_HEADERS) for r in out)
    assert "O(" in out[1][-1]


def test_growth_factors_quadratic_vs_nlogn():
    series = run_benchmark_series(
        sizes=[200, 400], algorithms=["bubble", "merge"], repeats=1, seed=4517
    )
    growth = {g.point.algorithm_id: g for g in compute_growth_rows(series) if g.size_factor}
    assert growth["bubble"].size_factor == 2
    assert 3.5 < growth["bubble"].comparisons_factor < 4.5
    assert 2.0 < growth["merge"].comparisons_factor < 2.6


def test_series_csv_and_first_growth_empty(tmp_path):
    series = run_benchmark_series(sizes=[10, 20], algorithms=["insertion"], repeats=1)
    out = _read(write_series_csv(series, tmp_path / "s.csv"))
    assert tuple(out[0]) == SERIES_HEADERS
    assert out[1][-4:] == ["", "", "", ""]
    assert out[2][-4] == "2.000"


def test_on_start_callback_called_before_each_run():
    seen = []
    run_benchmark_series(
        sizes=[10], algorithms=["bubble", "heap"], repeats=2,
        on_start=lambda d, t, s: seen.append((d, t)),
    )
    assert seen == [(0, 4), (1, 4), (2, 4), (3, 4)]


# ----------------------------------------------------------------- GUI
pyside = pytest.importorskip("PySide6")


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _wait(tab, app):
    worker = tab._worker
    assert worker.wait(60_000)
    app.processEvents()
    assert not tab.is_running


def test_comparison_tab_run_and_export(app, tmp_path):
    from ui.comparison_tab import ComparisonTab

    tab = ComparisonTab()
    assert len(tab.checklist.selected_ids()) == 6
    assert tab.size_spin.value() == 1000 and tab.seed_edit.text() == "4517"
    tab.size_spin.setValue(100)
    tab.start_comparison()
    _wait(tab, app)
    assert tab.table.rowCount() == 6
    assert tab.table.columnCount() == 7
    for i in range(tab.metric_combo.count()):
        tab.metric_combo.setCurrentIndex(i)
        tab.log_check.setChecked(bool(i % 2))
    assert tab.export_csv(str(tmp_path / "t.csv"))
    assert tab.export_png(str(tmp_path / "g.png"))
    assert (tmp_path / "g.png").read_bytes()[:4] == b"\x89PNG"


def test_experiment_tab_run_cancel_and_export(app, tmp_path):
    from ui.experiment_tab import ExperimentTab, parse_sizes

    assert parse_sizes("100, 10 ;50") == [10, 50, 100]
    with pytest.raises(ValueError):
        parse_sizes("5")
    tab = ExperimentTab()
    assert tab.sizes_edit.text() == "10, 100, 200, 400"
    tab.repeats_spin.setValue(1)
    tab.start_experiment()
    _wait(tab, app)
    assert tab.table.rowCount() == 24
    assert tab.export_csv(str(tmp_path / "e.csv"))
    assert tab.export_png(str(tmp_path / "e.png"))
    tab.set_dark(True)

    tab.start_experiment()
    tab.cancel()
    _wait(tab, app)


def test_learning_tab_quiz_and_game(app):
    from ui.learning_content import QUIZ
    from ui.learning_tab import LearningTab

    assert 8 <= len(QUIZ) <= 10
    assert all(0 <= q.correct < len(q.options) for q in QUIZ)
    tab = LearningTab()
    quiz = tab.quiz_tab
    for q in QUIZ:
        quiz.radios[q.correct].setChecked(True)
        quiz.check_answer()
        quiz.next_question()
    assert quiz.percent() == 100
    game = tab.guess_tab
    game.new_round()
    game._timer.stop()
    wrong = next(i for i in game.answer_btns if i != game._target_id)
    game.answer(wrong)
    assert game._total == 1 and game._correct == 0
    assert "Неверно" in game.result_label.toPlainText()
    for i in range(tab.reference_tab.combo.count()):
        tab.reference_tab.combo.setCurrentIndex(i)
        assert tab.reference_tab.code.toPlainText()
