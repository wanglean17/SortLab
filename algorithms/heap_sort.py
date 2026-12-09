"""Реализация пирамидальной сортировки (Heap Sort)."""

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

METADATA: AlgorithmMetadata = ALGORITHM_METADATA["heap"]


class HeapSort(SortAlgorithm):
    """Пирамидальная сортировка (Heap Sort) на базе двоичной max-кучи."""

    metadata: ClassVar[AlgorithmMetadata] = METADATA

    def run(self, arr: Sequence[int]) -> SortResult:
        """Сортирует копию ``arr`` пирамидальным методом и собирает точные метрики."""
        work = list(arr)
        n = len(work)
        comparisons = 0
        swaps = 0
        iterations = 0
        array_accesses = 0

        def _sift_down(root: int, heap_size: int) -> None:
            nonlocal comparisons, swaps, array_accesses
            while (left := 2 * root + 1) < heap_size:
                root_val = work[root]
                largest = root
                largest_val = root_val

                left_val = work[left]
                array_accesses += 2
                comparisons += 1
                if left_val > largest_val:
                    largest = left
                    largest_val = left_val

                right = left + 1
                if right < heap_size:
                    right_val = work[right]
                    array_accesses += 1
                    comparisons += 1
                    if right_val > largest_val:
                        largest = right
                        largest_val = right_val

                if largest == root:
                    break

                work[root] = largest_val
                work[largest] = root_val
                array_accesses += 2
                swaps += 1
                root = largest

        start_time = time.perf_counter()

        if n > 1:
            # 1. Построение max-кучи
            for start in range(n // 2 - 1, -1, -1):
                iterations += 1
                _sift_down(start, n)

            # 2. Поочерёдное извлечение максимума в конец массива
            for end in range(n - 1, 0, -1):
                iterations += 1
                max_val = work[0]
                end_val = work[end]
                work[0] = end_val
                work[end] = max_val
                array_accesses += 4
                swaps += 1
                _sift_down(0, end)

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
        """Генерирует пошаговое выполнение пирамидальной сортировки."""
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

        sorted_set: set[int] = set()
        sorted_frozen: frozenset[int] = frozenset()

        def _sift_down_steps(root: int, heap_size: int) -> Iterator[SortStep]:
            while (left := 2 * root + 1) < heap_size:
                root_val = work[root]
                largest = root
                largest_val = root_val

                left_val = work[left]
                metrics.array_accesses += 2
                metrics.comparisons += 1

                yield SortStep(
                    array=work.copy(),
                    comparing=(root, left),
                    sorted_indices=sorted_frozen,
                    description=(
                        f"Просеивание кучи: сравнение узла [{root}]={root_val} "
                        f"с левым потомком [{left}]={left_val}"
                    ),
                    metrics=metrics.snapshot(),
                )

                if left_val > largest_val:
                    largest = left
                    largest_val = left_val

                right = left + 1
                if right < heap_size:
                    right_val = work[right]
                    metrics.array_accesses += 1
                    metrics.comparisons += 1

                    yield SortStep(
                        array=work.copy(),
                        comparing=(largest, right),
                        sorted_indices=sorted_frozen,
                        description=(
                            f"Просеивание кучи: сравнение [{largest}]={largest_val} "
                            f"с правым потомком [{right}]={right_val}"
                        ),
                        metrics=metrics.snapshot(),
                    )

                    if right_val > largest_val:
                        largest = right
                        largest_val = right_val

                if largest == root:
                    break

                work[root] = largest_val
                work[largest] = root_val
                metrics.array_accesses += 2
                metrics.swaps += 1

                yield SortStep(
                    array=work.copy(),
                    swapping=(root, largest),
                    sorted_indices=sorted_frozen,
                    description=(
                        f"Восстановление кучи: обмен [{root}] и [{largest}] "
                        f"({largest_val} <-> {root_val})"
                    ),
                    metrics=metrics.snapshot(),
                )
                root = largest

        for start in range(n // 2 - 1, -1, -1):
            metrics.iterations += 1
            yield from _sift_down_steps(start, n)

        for end in range(n - 1, 0, -1):
            metrics.iterations += 1
            max_val = work[0]
            end_val = work[end]
            work[0] = end_val
            work[end] = max_val
            metrics.array_accesses += 4
            metrics.swaps += 1

            sorted_set.add(end)
            sorted_frozen = frozenset(sorted_set)

            yield SortStep(
                array=work.copy(),
                swapping=(0, end),
                sorted_indices=sorted_frozen,
                description=f"Перенос максимума {max_val} из корня кучи в позицию [{end}]",
                metrics=metrics.snapshot(),
            )
            yield from _sift_down_steps(0, end)

        yield SortStep(
            array=work.copy(),
            sorted_indices=frozenset(range(n)),
            description="Сортировка завершена",
            metrics=metrics.snapshot(),
        )


_INSTANCE = HeapSort()


def run(arr: Sequence[int]) -> SortResult:
    """Функциональная обёртка для запуска ``HeapSort.run``."""
    return _INSTANCE.run(arr)


def steps(arr: Sequence[int]) -> Iterator[SortStep]:
    """Функциональная обёртка для запуска ``HeapSort.steps``."""
    return _INSTANCE.steps(arr)
