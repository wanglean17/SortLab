"""Реализация сортировки слиянием (Merge Sort)."""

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

METADATA: AlgorithmMetadata = ALGORITHM_METADATA["merge"]


class MergeSort(SortAlgorithm):
    """Нисходящая рекурсивная сортировка слиянием (Merge Sort)."""

    metadata: ClassVar[AlgorithmMetadata] = METADATA

    def run(self, arr: Sequence[int]) -> SortResult:
        """Сортирует копию ``arr`` методом слияния и собирает точные метрики."""
        work = list(arr)
        n = len(work)
        comparisons = 0
        swaps = 0
        iterations = 0
        array_accesses = 0

        def _merge_sort(left: int, right: int) -> None:
            nonlocal comparisons, swaps, iterations, array_accesses
            if left >= right:
                return

            mid = (left + right) // 2
            _merge_sort(left, mid)
            _merge_sort(mid + 1, right)

            iterations += 1
            left_part = work[left : mid + 1]
            right_part = work[mid + 1 : right + 1]
            array_accesses += right - left + 1

            li = 0
            ri = 0
            k = left
            left_len = len(left_part)
            right_len = len(right_part)

            while li < left_len and ri < right_len:
                l_val = left_part[li]
                r_val = right_part[ri]
                array_accesses += 2
                comparisons += 1

                if l_val <= r_val:
                    work[k] = l_val
                    li += 1
                else:
                    work[k] = r_val
                    ri += 1
                array_accesses += 1
                swaps += 1
                k += 1

            while li < left_len:
                work[k] = left_part[li]
                array_accesses += 2
                swaps += 1
                li += 1
                k += 1

            while ri < right_len:
                work[k] = right_part[ri]
                array_accesses += 2
                swaps += 1
                ri += 1
                k += 1

        start_time = time.perf_counter()
        if n > 1:
            _merge_sort(0, n - 1)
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
        """Генерирует пошаговое выполнение сортировки слиянием."""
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

        def _merge_sort_steps(left: int, right: int) -> Iterator[SortStep]:
            if left >= right:
                return

            mid = (left + right) // 2
            yield from _merge_sort_steps(left, mid)
            yield from _merge_sort_steps(mid + 1, right)

            metrics.iterations += 1
            left_part = work[left : mid + 1]
            right_part = work[mid + 1 : right + 1]
            metrics.array_accesses += right - left + 1

            li = 0
            ri = 0
            k = left
            left_len = len(left_part)
            right_len = len(right_part)

            while li < left_len and ri < right_len:
                l_val = left_part[li]
                r_val = right_part[ri]
                metrics.array_accesses += 2
                metrics.comparisons += 1

                yield SortStep(
                    array=work.copy(),
                    comparing=(left + li, mid + 1 + ri),
                    sorted_indices=empty_sorted,
                    description=(
                        f"Слияние [{left}..{right}]: сравнение {l_val} и {r_val}"
                    ),
                    metrics=metrics.snapshot(),
                )

                if l_val <= r_val:
                    work[k] = l_val
                    chosen = l_val
                    li += 1
                else:
                    work[k] = r_val
                    chosen = r_val
                    ri += 1

                metrics.array_accesses += 1
                metrics.swaps += 1

                yield SortStep(
                    array=work.copy(),
                    swapping=(k,),
                    sorted_indices=empty_sorted,
                    description=f"Запись элемента {chosen} на позицию [{k}]",
                    metrics=metrics.snapshot(),
                )
                k += 1

            while li < left_len:
                l_val = left_part[li]
                work[k] = l_val
                metrics.array_accesses += 2
                metrics.swaps += 1

                yield SortStep(
                    array=work.copy(),
                    swapping=(k,),
                    sorted_indices=empty_sorted,
                    description=(
                        f"Перенос оставшегося элемента левой половины {l_val} в [{k}]"
                    ),
                    metrics=metrics.snapshot(),
                )
                li += 1
                k += 1

            while ri < right_len:
                r_val = right_part[ri]
                work[k] = r_val
                metrics.array_accesses += 2
                metrics.swaps += 1

                yield SortStep(
                    array=work.copy(),
                    swapping=(k,),
                    sorted_indices=empty_sorted,
                    description=(
                        f"Перенос оставшегося элемента правой половины {r_val} в [{k}]"
                    ),
                    metrics=metrics.snapshot(),
                )
                ri += 1
                k += 1

        yield from _merge_sort_steps(0, n - 1)

        yield SortStep(
            array=work.copy(),
            sorted_indices=frozenset(range(n)),
            description="Сортировка завершена",
            metrics=metrics.snapshot(),
        )


_INSTANCE = MergeSort()


def run(arr: Sequence[int]) -> SortResult:
    """Функциональная обёртка для запуска ``MergeSort.run``."""
    return _INSTANCE.run(arr)


def steps(arr: Sequence[int]) -> Iterator[SortStep]:
    """Функциональная обёртка для запуска ``MergeSort.steps``."""
    return _INSTANCE.steps(arr)
