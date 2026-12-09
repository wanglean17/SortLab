"""Пакет алгоритмического ядра SortLab: реестр и реализации 6 алгоритмов сортировки."""

from __future__ import annotations

from algorithms.base import (
    ALGORITHM_METADATA,
    AlgorithmMetadata,
    SortAlgorithm,
    SortMetrics,
    SortResult,
    SortStep,
)
from algorithms.bubble_sort import BubbleSort
from algorithms.heap_sort import HeapSort
from algorithms.insertion_sort import InsertionSort
from algorithms.merge_sort import MergeSort
from algorithms.quick_sort import QuickSort
from algorithms.selection_sort import SelectionSort

ALGORITHMS: dict[str, SortAlgorithm] = {
    "bubble": BubbleSort(),
    "selection": SelectionSort(),
    "insertion": InsertionSort(),
    "merge": MergeSort(),
    "quick": QuickSort(),
    "heap": HeapSort(),
}


def get_algorithm(algorithm_id: str) -> SortAlgorithm:
    """Возвращает экземпляр алгоритма по его строковому идентификатору.

    Args:
        algorithm_id: Один из ключей ``"bubble"``, ``"selection"``, ``"insertion"``,
            ``"merge"``, ``"quick"``, ``"heap"``.

    Returns:
        Экземпляр соответствующего подкласса ``SortAlgorithm``.

    Raises:
        KeyError: Если идентификатор неизвестен.
    """
    if algorithm_id not in ALGORITHMS:
        available = ", ".join(ALGORITHMS)
        raise KeyError(
            f"Неизвестный алгоритм {algorithm_id!r}. Доступные: {available}"
        )
    return ALGORITHMS[algorithm_id]


def list_algorithms() -> list[SortAlgorithm]:
    """Возвращает упорядоченный список всех зарегистрированных алгоритмов."""
    return list(ALGORITHMS.values())


__all__ = [
    "ALGORITHMS",
    "ALGORITHM_METADATA",
    "AlgorithmMetadata",
    "BubbleSort",
    "HeapSort",
    "InsertionSort",
    "MergeSort",
    "QuickSort",
    "SelectionSort",
    "SortAlgorithm",
    "SortMetrics",
    "SortResult",
    "SortStep",
    "get_algorithm",
    "list_algorithms",
]
