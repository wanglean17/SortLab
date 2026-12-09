"""Реализация сортировки выбором (Selection Sort)."""

from __future__ import annotations

import time
from collections.abc import Iterator, Sequence
from typing import ClassVar

from algorithms.base import (
    ALGORITHM_METADATA,
    AlgorithmMetadata,
    SortAlgorithm,
    SortMetrics,
    SortResult,
    SortStep,
)

METADATA: AlgorithmMetadata = ALGORITHM_METADATA["selection"]


class SelectionSort(SortAlgorithm):
    """Сортировка выбором минимального элемента из неотсортированной части."""

    metadata: ClassVar[AlgorithmMetadata] = METADATA

    def run(self, arr: Sequence[int]) -> SortResult:
        """Сортирует копию ``arr`` методом выбора и собирает точные метрики."""
        work = list(arr)
        n = len(work)
        comparisons = 0
        swaps = 0
        iterations = 0
        array_accesses = 0

        start_time = time.perf_counter()

        for i in range(n - 1):
            iterations += 1
            min_idx = i
            first_val = work[i]
            min_val = first_val
            array_accesses += 1

            for j in range(i + 1, n):
                curr_val = work[j]
                array_accesses += 1
                comparisons += 1
                if curr_val < min_val:
                    min_idx = j
                    min_val = curr_val

            if min_idx != i:
                work[i] = min_val
                work[min_idx] = first_val
                array_accesses += 2
                swaps += 1

        elapsed = time.perf_counter() - start_time
        metrics = SortMetrics(
            comparisons=comparisons,
            swaps=swaps,
            iterations=iterations,
            array_accesses=array_accesses,
            execution_time=elapsed,
        )
        return SortResult(sorted_array=work, metrics=metrics)

    def steps(self, arr: Sequence[int]) -> Iterator[SortStep]:
        """Генерирует пошаговое выполнение сортировки выбором."""
        work = list(arr)
        n = len(work)
        metrics = SortMetrics()

        if n <= 1:
            yield SortStep(
                array=work.copy(),
                sorted_indices=frozenset(range(n)),
                description="Массив уже отсортирован",
                metrics=metrics.snapshot(),
            )
            return

        sorted_set: frozenset[int] = frozenset()

        for i in range(n - 1):
            metrics.iterations += 1
            min_idx = i
            first_val = work[i]
            min_val = first_val
            metrics.array_accesses += 1

            for j in range(i + 1, n):
                curr_val = work[j]
                metrics.array_accesses += 1
                metrics.comparisons += 1

                yield SortStep(
                    array=work.copy(),
                    comparing=(min_idx, j),
                    sorted_indices=sorted_set,
                    description=(
                        f"Поиск минимума: сравнение [{min_idx}]={min_val} и [{j}]={curr_val}"
                    ),
                    metrics=metrics.snapshot(),
                )

                if curr_val < min_val:
                    min_idx = j
                    min_val = curr_val

            sorted_set = sorted_set | {i}
            if min_idx != i:
                work[i] = min_val
                work[min_idx] = first_val
                metrics.array_accesses += 2
                metrics.swaps += 1

                yield SortStep(
                    array=work.copy(),
                    swapping=(i, min_idx),
                    sorted_indices=sorted_set,
                    description=(
                        f"Перестановка найденного минимума {min_val} на позицию [{i}]"
                    ),
                    metrics=metrics.snapshot(),
                )

        yield SortStep(
            array=work.copy(),
            sorted_indices=frozenset(range(n)),
            description="Сортировка завершена",
            metrics=metrics.snapshot(),
        )


_INSTANCE = SelectionSort()


def run(arr: Sequence[int]) -> SortResult:
    """Функциональная обёртка для запуска ``SelectionSort.run``."""
    return _INSTANCE.run(arr)


def steps(arr: Sequence[int]) -> Iterator[SortStep]:
    """Функциональная обёртка для запуска ``SelectionSort.steps``."""
    return _INSTANCE.steps(arr)
