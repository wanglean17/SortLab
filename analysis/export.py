"""Подготовка таблиц результатов, коэффициентов роста и экспорт в CSV (без зависимости от Qt)."""

from __future__ import annotations

import csv
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from algorithms import SortResult, get_algorithm
from algorithms.base import AlgorithmMetadata
from analysis.benchmark import BenchmarkPoint, BenchmarkSeriesResult

COMPARISON_HEADERS: tuple[str, ...] = (
    "Алгоритм", "Сравнения", "Перестановки", "Итерации", "Обращения", "Время (с)",
    "Теоретическая сложность",
)

SERIES_HEADERS: tuple[str, ...] = (
    "Алгоритм", "n", "Тип массива", "Повторы", "Время ср. (с)", "Время мин. (с)",
    "Время макс. (с)", "Сравнения", "Перестановки", "Итерации", "Обращения",
    "Рост n (x)", "Рост времени (x)", "Рост сравнений (x)", "Рост перестановок (x)",
)


def complexity_text(md: AlgorithmMetadata) -> str:
    """Краткая запись теоретической сложности: лучший / средний / худший случай."""
    return f"{md.best_time} / {md.average_time} / {md.worst_time}"


@dataclass(frozen=True, slots=True)
class ComparisonRow:
    """Строка таблицы вкладки «Сравнение»."""

    algorithm_id: str
    name: str
    comparisons: int
    swaps: int
    iterations: int
    accesses: int
    time: float
    complexity: str

    def as_csv_row(self) -> list[str]:
        return [
            self.name, str(self.comparisons), str(self.swaps), str(self.iterations),
            str(self.accesses), f"{self.time:.6f}", self.complexity,
        ]


def build_comparison_rows(
    results: Mapping[str, SortResult], order: Sequence[str] | None = None
) -> list[ComparisonRow]:
    """Превращает словарь ``algorithm_id -> SortResult`` в строки таблицы."""
    ids = [i for i in (order or list(results)) if i in results]
    rows: list[ComparisonRow] = []
    for algo_id in ids:
        algo = get_algorithm(algo_id)
        m = results[algo_id].metrics
        rows.append(
            ComparisonRow(
                algorithm_id=algo_id,
                name=algo.name_ru,
                comparisons=m.comparisons,
                swaps=m.swaps,
                iterations=m.iterations,
                accesses=m.array_accesses,
                time=m.execution_time,
                complexity=complexity_text(algo.metadata),
            )
        )
    return rows


def write_comparison_csv(rows: Sequence[ComparisonRow], path: str | Path) -> Path:
    """Сохраняет таблицу сравнения в CSV (UTF-8 с BOM, разделитель ``;`` — для Excel)."""
    target = Path(path)
    with target.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(COMPARISON_HEADERS)
        for row in rows:
            writer.writerow(row.as_csv_row())
    return target


@dataclass(frozen=True, slots=True)
class GrowthRow:
    """Точка эксперимента с коэффициентами роста относительно предыдущего размера."""

    point: BenchmarkPoint
    size_factor: float | None
    time_factor: float | None
    comparisons_factor: float | None
    swaps_factor: float | None


def _ratio(cur: float, prev: float) -> float | None:
    return cur / prev if prev > 0 else None


def compute_growth_rows(series: BenchmarkSeriesResult) -> list[GrowthRow]:
    """Для каждого алгоритма считает отношения метрик между соседними размерами ``n``."""
    rows: list[GrowthRow] = []
    for points in series.by_algorithm.values():
        ordered = sorted(points, key=lambda p: p.size)
        prev: BenchmarkPoint | None = None
        for p in ordered:
            if prev is None:
                rows.append(GrowthRow(p, None, None, None, None))
            else:
                rows.append(
                    GrowthRow(
                        p,
                        _ratio(p.size, prev.size),
                        _ratio(p.avg_time, prev.avg_time),
                        _ratio(p.comparisons, prev.comparisons),
                        _ratio(p.swaps, prev.swaps),
                    )
                )
            prev = p
    return rows


def _fmt(value: float | None) -> str:
    return "" if value is None else f"{value:.3f}"


def write_series_csv(series: BenchmarkSeriesResult, path: str | Path) -> Path:
    """Сохраняет результаты серии экспериментов (с коэффициентами роста) в CSV."""
    target = Path(path)
    with target.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(SERIES_HEADERS)
        for g in compute_growth_rows(series):
            p = g.point
            writer.writerow([
                p.algorithm_name_ru, p.size, p.dataset_type, p.repeats,
                f"{p.avg_time:.6f}", f"{p.min_time:.6f}", f"{p.max_time:.6f}",
                p.comparisons, p.swaps, p.iterations, p.array_accesses,
                _fmt(g.size_factor), _fmt(g.time_factor),
                _fmt(g.comparisons_factor), _fmt(g.swaps_factor),
            ])
    return target
