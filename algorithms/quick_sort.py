"""Реализация быстрой сортировки (Quick Sort) с 3-частным разбиением и средним опорным."""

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

METADATA: AlgorithmMetadata = ALGORITHM_METADATA["quick"]


class QuickSort(SortAlgorithm):
    """Быстрая сортировка с трёхчастным разбиением Дейкстры (3-way partition).

    Опорный элемент выбирается из середины подмассива ``(low + high) // 2``,
    а управление подзадачами ведётся через явный стек. Это исключает деградацию
    до ``O(n^2)`` на отсортированных, обратных и содержащих дубликаты массивах
    и полностью предотвращает ``RecursionError`` на любых размерах данных.
    """

    metadata: ClassVar[AlgorithmMetadata] = METADATA

    def run(self, arr: Sequence[int]) -> SortResult:
        """Сортирует копию ``arr`` методом 3-way Quick Sort и собирает метрики."""
        work = list(arr)
        n = len(work)
        comparisons = 0
        swaps = 0
        iterations = 0
        array_accesses = 0

        start_time = time.perf_counter()

        if n > 1:
            stack: list[tuple[int, int]] = [(0, n - 1)]
            while stack:
                low, high = stack.pop()
                if low >= high:
                    continue

                iterations += 1
                mid = (low + high) // 2
                pivot_val = work[mid]
                array_accesses += 1

                lt = low
                i = low
                gt = high

                while i <= gt:
                    curr = work[i]
                    array_accesses += 1
                    comparisons += 1

                    if curr < pivot_val:
                        if lt != i:
                            lt_val = work[lt]
                            work[lt] = curr
                            work[i] = lt_val
                            array_accesses += 3
                            swaps += 1
                        lt += 1
                        i += 1
                    else:
                        comparisons += 1
                        if curr > pivot_val:
                            if i != gt:
                                gt_val = work[gt]
                                work[i] = gt_val
                                work[gt] = curr
                                array_accesses += 3
                                swaps += 1
                            gt -= 1
                        else:
                            i += 1

                # Сначала кладём правую часть, затем левую, чтобы левая обрабатывалась первой
                if gt + 1 < high:
                    stack.append((gt + 1, high))
                if low < lt - 1:
                    stack.append((low, lt - 1))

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
        """Генерирует пошаговое выполнение 3-way Quick Sort."""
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
        stack: list[tuple[int, int]] = [(0, n - 1)]

        while stack:
            low, high = stack.pop()
            if low > high:
                continue
            if low == high:
                if low not in sorted_set:
                    sorted_set.add(low)
                    sorted_frozen = frozenset(sorted_set)
                continue

            metrics.iterations += 1
            mid = (low + high) // 2
            pivot_val = work[mid]
            metrics.array_accesses += 1
            pivot_idx = mid

            yield SortStep(
                array=work.copy(),
                pivot=pivot_idx,
                sorted_indices=sorted_frozen,
                description=(
                    f"Выбор опорного элемента [{pivot_idx}]={pivot_val} "
                    f"для участка [{low}..{high}]"
                ),
                metrics=metrics.snapshot(),
            )

            lt = low
            i = low
            gt = high

            while i <= gt:
                curr = work[i]
                metrics.array_accesses += 1
                metrics.comparisons += 1

                yield SortStep(
                    array=work.copy(),
                    comparing=(i, pivot_idx),
                    pivot=pivot_idx,
                    sorted_indices=sorted_frozen,
                    description=(
                        f"Сравнение [{i}]={curr} с опорным элементом {pivot_val} (<)"
                    ),
                    metrics=metrics.snapshot(),
                )

                if curr < pivot_val:
                    if lt != i:
                        lt_val = work[lt]
                        work[lt] = curr
                        work[i] = lt_val
                        metrics.array_accesses += 3
                        metrics.swaps += 1

                        if pivot_idx == lt:
                            pivot_idx = i
                        elif pivot_idx == i:
                            pivot_idx = lt

                        yield SortStep(
                            array=work.copy(),
                            swapping=(lt, i),
                            pivot=pivot_idx,
                            sorted_indices=sorted_frozen,
                            description=(
                                f"Элемент {curr} < {pivot_val}: обмен [{lt}] и [{i}]"
                            ),
                            metrics=metrics.snapshot(),
                        )
                    lt += 1
                    i += 1
                else:
                    metrics.comparisons += 1

                    yield SortStep(
                        array=work.copy(),
                        comparing=(i, pivot_idx),
                        pivot=pivot_idx,
                        sorted_indices=sorted_frozen,
                        description=(
                            f"Сравнение [{i}]={curr} с опорным элементом {pivot_val} (>)"
                        ),
                        metrics=metrics.snapshot(),
                    )

                    if curr > pivot_val:
                        if i != gt:
                            gt_val = work[gt]
                            work[i] = gt_val
                            work[gt] = curr
                            metrics.array_accesses += 3
                            metrics.swaps += 1

                            if pivot_idx == i:
                                pivot_idx = gt
                            elif pivot_idx == gt:
                                pivot_idx = i

                            yield SortStep(
                                array=work.copy(),
                                swapping=(i, gt),
                                pivot=pivot_idx,
                                sorted_indices=sorted_frozen,
                                description=(
                                    f"Элемент {curr} > {pivot_val}: обмен [{i}] и [{gt}]"
                                ),
                                metrics=metrics.snapshot(),
                            )
                        gt -= 1
                    else:
                        i += 1

            # Все элементы в диапазоне [lt..gt] равны pivot_val и стоят на финальных местах
            sorted_set.update(range(lt, gt + 1))
            sorted_frozen = frozenset(sorted_set)

            if gt + 1 <= high:
                stack.append((gt + 1, high))
            if low <= lt - 1:
                stack.append((low, lt - 1))

        yield SortStep(
            array=work.copy(),
            sorted_indices=frozenset(range(n)),
            description="Сортировка завершена",
            metrics=metrics.snapshot(),
        )


_INSTANCE = QuickSort()


def run(arr: Sequence[int]) -> SortResult:
    """Функциональная обёртка для запуска ``QuickSort.run``."""
    return _INSTANCE.run(arr)


def steps(arr: Sequence[int]) -> Iterator[SortStep]:
    """Функциональная обёртка для запуска ``QuickSort.steps``."""
    return _INSTANCE.steps(arr)
