"""Реализация сортировки вставками (Insertion Sort)."""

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

METADATA: AlgorithmMetadata = ALGORITHM_METADATA["insertion"]


class InsertionSort(SortAlgorithm):
    """Сортировка вставками со сдвигом элементов отсортированного префикса."""

    metadata: ClassVar[AlgorithmMetadata] = METADATA

    def run(self, arr: Sequence[int]) -> SortResult:
        """Сортирует копию ``arr`` методом вставок и собирает точные метрики."""
        work = list(arr)
        n = len(work)
        comparisons = 0
        swaps = 0
        iterations = 0
        array_accesses = 0

        start_time = time.perf_counter()

        for i in range(1, n):
            iterations += 1
            key = work[i]
            array_accesses += 1
            j = i - 1

            while j >= 0:
                curr = work[j]
                array_accesses += 1
                comparisons += 1
                if curr > key:
                    work[j + 1] = curr
                    array_accesses += 1
                    swaps += 1
                    j -= 1
                else:
                    break

            if j + 1 != i:
                work[j + 1] = key
                array_accesses += 1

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
        """Генерирует пошаговое выполнение сортировки вставками."""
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

        empty_sorted: frozenset[int] = frozenset()

        for i in range(1, n):
            metrics.iterations += 1
            key = work[i]
            metrics.array_accesses += 1
            j = i - 1

            while j >= 0:
                curr = work[j]
                metrics.array_accesses += 1
                metrics.comparisons += 1

                yield SortStep(
                    array=work.copy(),
                    comparing=(j, j + 1),
                    sorted_indices=empty_sorted,
                    description=(
                        f"Сравнение элемента [{j}]={curr} со вставляемым значением {key}"
                    ),
                    metrics=metrics.snapshot(),
                )

                if curr > key:
                    work[j + 1] = curr
                    metrics.array_accesses += 1
                    metrics.swaps += 1

                    yield SortStep(
                        array=work.copy(),
                        swapping=(j, j + 1),
                        sorted_indices=empty_sorted,
                        description=f"Сдвиг элемента {curr} вправо на позицию [{j + 1}]",
                        metrics=metrics.snapshot(),
                    )
                    j -= 1
                else:
                    break

            if j + 1 != i:
                work[j + 1] = key
                metrics.array_accesses += 1

                yield SortStep(
                    array=work.copy(),
                    swapping=(j + 1,),
                    sorted_indices=empty_sorted,
                    description=f"Вставка элемента {key} на позицию [{j + 1}]",
                    metrics=metrics.snapshot(),
                )

        yield SortStep(
            array=work.copy(),
            sorted_indices=frozenset(range(n)),
            description="Сортировка завершена",
            metrics=metrics.snapshot(),
        )


_INSTANCE = InsertionSort()


def run(arr: Sequence[int]) -> SortResult:
    """Функциональная обёртка для запуска ``InsertionSort.run``."""
    return _INSTANCE.run(arr)


def steps(arr: Sequence[int]) -> Iterator[SortStep]:
    """Функциональная обёртка для запуска ``InsertionSort.steps``."""
    return _INSTANCE.steps(arr)
