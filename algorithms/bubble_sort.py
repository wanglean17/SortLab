"""Реализация пузырьковой сортировки (Bubble Sort) с ранним выходом."""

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

METADATA: AlgorithmMetadata = ALGORITHM_METADATA["bubble"]


class BubbleSort(SortAlgorithm):
    """Пузырьковая сортировка с флагом раннего завершения при отсутствии обменов."""

    metadata: ClassVar[AlgorithmMetadata] = METADATA

    def run(self, arr: Sequence[int]) -> SortResult:
        """Сортирует копию ``arr`` пузырьковым методом и собирает точные метрики."""
        work = list(arr)
        n = len(work)
        comparisons = 0
        swaps = 0
        iterations = 0
        array_accesses = 0

        start_time = time.perf_counter()

        for i in range(n - 1):
            iterations += 1
            swapped = False
            limit = n - 1 - i
            for j in range(limit):
                left = work[j]
                right = work[j + 1]
                array_accesses += 2
                comparisons += 1
                if left > right:
                    work[j] = right
                    work[j + 1] = left
                    array_accesses += 2
                    swaps += 1
                    swapped = True
            if not swapped:
                break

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
        """Генерирует пошаговое выполнение пузырьковой сортировки."""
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
            swapped = False
            limit = n - 1 - i

            for j in range(limit):
                left = work[j]
                right = work[j + 1]
                metrics.array_accesses += 2
                metrics.comparisons += 1

                yield SortStep(
                    array=work.copy(),
                    comparing=(j, j + 1),
                    sorted_indices=sorted_set,
                    description=f"Сравнение элементов [{j}]={left} и [{j + 1}]={right}",
                    metrics=metrics.snapshot(),
                )

                if left > right:
                    work[j] = right
                    work[j + 1] = left
                    metrics.array_accesses += 2
                    metrics.swaps += 1
                    swapped = True

                    yield SortStep(
                        array=work.copy(),
                        swapping=(j, j + 1),
                        sorted_indices=sorted_set,
                        description=f"Обмен элементов [{j}] и [{j + 1}] ({right} <-> {left})",
                        metrics=metrics.snapshot(),
                    )

            sorted_set = sorted_set | {n - 1 - i}
            if not swapped:
                break

        yield SortStep(
            array=work.copy(),
            sorted_indices=frozenset(range(n)),
            description="Сортировка завершена",
            metrics=metrics.snapshot(),
        )


_INSTANCE = BubbleSort()


def run(arr: Sequence[int]) -> SortResult:
    """Функциональная обёртка для запуска ``BubbleSort.run``."""
    return _INSTANCE.run(arr)


def steps(arr: Sequence[int]) -> Iterator[SortStep]:
    """Функциональная обёртка для запуска ``BubbleSort.steps``."""
    return _INSTANCE.steps(arr)
