"""Пакет сравнительного анализа и бенчмаркинга алгоритмов сортировки."""

from analysis.benchmark import (
    DEFAULT_BENCHMARK_SIZES,
    BenchmarkPoint,
    BenchmarkSeriesResult,
    CancelCheck,
    ProgressCallback,
    benchmark_on_array,
    run_benchmark_series,
)

__all__ = [
    "BenchmarkPoint",
    "BenchmarkSeriesResult",
    "CancelCheck",
    "DEFAULT_BENCHMARK_SIZES",
    "ProgressCallback",
    "benchmark_on_array",
    "run_benchmark_series",
]
