"""Базовые структуры данных, метаданные и абстрактный интерфейс алгоритмов сортировки."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import ClassVar


@dataclass(slots=True)
class SortMetrics:
    """Метрики выполнения алгоритма сортировки.

    Attributes:
        comparisons: Количество сравнений значений элементов массива между собой.
            Проверки индексов и границ циклов не учитываются.
        swaps: Количество перестановок или записей перемещаемых элементов массива.
        iterations: Количество основных итераций (проходов, слияний, разбиений).
        array_accesses: Суммарное количество чтений и записей элементов массива.
        execution_time: Чистое время сортировки в секундах (``time.perf_counter()``).
    """

    comparisons: int = 0
    swaps: int = 0
    iterations: int = 0
    array_accesses: int = 0
    execution_time: float = 0.0

    def snapshot(self) -> SortMetrics:
        """Возвращает независимую копию текущих счётчиков для пошагового режима."""
        return SortMetrics(
            comparisons=self.comparisons,
            swaps=self.swaps,
            iterations=self.iterations,
            array_accesses=self.array_accesses,
            execution_time=self.execution_time,
        )


@dataclass(slots=True)
class SortStep:
    """Снимок одного шага алгоритма сортировки для визуализации.

    Attributes:
        array: Независимая копия текущего состояния массива.
        comparing: Индексы сравниваемых на данном шаге элементов.
        swapping: Индексы переставляемых или перезаписываемых элементов.
        pivot: Индекс текущего опорного элемента (для Quick Sort) либо ``None``.
        sorted_indices: Набор индексов элементов, занявших финальные позиции.
        description: Краткое пояснение текущего действия на русском языке.
        metrics: Снимок счётчиков метрик на момент данного шага.
    """

    array: list[int]
    comparing: tuple[int, ...] = ()
    swapping: tuple[int, ...] = ()
    pivot: int | None = None
    sorted_indices: frozenset[int] = field(default_factory=frozenset)
    description: str = ""
    metrics: SortMetrics = field(default_factory=SortMetrics)


@dataclass(slots=True)
class SortResult:
    """Итоговый результат запуска алгоритма в режиме анализа.

    Attributes:
        sorted_array: Отсортированная копия исходного массива.
        metrics: Собранные метрики и чистое время выполнения.
    """

    sorted_array: list[int]
    metrics: SortMetrics


@dataclass(frozen=True, slots=True)
class AlgorithmMetadata:
    """Справочные метаданные алгоритма сортировки.

    Attributes:
        id: Уникальный строковый идентификатор алгоритма.
        name_ru: Название алгоритма на русском языке.
        name_en: Название алгоритма на английском языке.
        best_time: Асимптотика времени в лучшем случае.
        average_time: Асимптотика времени в среднем случае.
        worst_time: Асимптотика времени в худшем случае.
        space_complexity: Сложность по дополнительной памяти.
        stable: Является ли алгоритм устойчивым (stable).
    """

    id: str
    name_ru: str
    name_en: str
    best_time: str
    average_time: str
    worst_time: str
    space_complexity: str
    stable: bool


ALGORITHM_METADATA: dict[str, AlgorithmMetadata] = {
    "bubble": AlgorithmMetadata(
        id="bubble",
        name_ru="Пузырьковая сортировка",
        name_en="Bubble Sort",
        best_time="O(n)",
        average_time="O(n²)",
        worst_time="O(n²)",
        space_complexity="O(1)",
        stable=True,
    ),
    "selection": AlgorithmMetadata(
        id="selection",
        name_ru="Сортировка выбором",
        name_en="Selection Sort",
        best_time="O(n²)",
        average_time="O(n²)",
        worst_time="O(n²)",
        space_complexity="O(1)",
        stable=False,
    ),
    "insertion": AlgorithmMetadata(
        id="insertion",
        name_ru="Сортировка вставками",
        name_en="Insertion Sort",
        best_time="O(n)",
        average_time="O(n²)",
        worst_time="O(n²)",
        space_complexity="O(1)",
        stable=True,
    ),
    "merge": AlgorithmMetadata(
        id="merge",
        name_ru="Сортировка слиянием",
        name_en="Merge Sort",
        best_time="O(n log n)",
        average_time="O(n log n)",
        worst_time="O(n log n)",
        space_complexity="O(n)",
        stable=True,
    ),
    "quick": AlgorithmMetadata(
        id="quick",
        name_ru="Быстрая сортировка",
        name_en="Quick Sort",
        best_time="O(n log n)",
        average_time="O(n log n)",
        worst_time="O(n²)",
        space_complexity="O(log n)",
        stable=False,
    ),
    "heap": AlgorithmMetadata(
        id="heap",
        name_ru="Пирамидальная сортировка",
        name_en="Heap Sort",
        best_time="O(n log n)",
        average_time="O(n log n)",
        worst_time="O(n log n)",
        space_complexity="O(1)",
        stable=False,
    ),
}


class SortAlgorithm(ABC):
    """Абстрактный базовый класс для всех алгоритмов сортировки SortLab."""

    metadata: ClassVar[AlgorithmMetadata]

    @property
    def id(self) -> str:
        """Короткий идентификатор алгоритма."""
        return self.metadata.id

    @property
    def name_ru(self) -> str:
        """Название алгоритма на русском языке."""
        return self.metadata.name_ru

    @property
    def name_en(self) -> str:
        """Название алгоритма на английском языке."""
        return self.metadata.name_en

    @abstractmethod
    def run(self, arr: Sequence[int]) -> SortResult:
        """Выполняет сортировку на независимой копии массива без накладных расходов анимации.

        Args:
            arr: Исходная последовательность чисел (не мутируется).

        Returns:
            ``SortResult`` с отсортированным списком и метриками выполнения.
        """

    @abstractmethod
    def steps(self, arr: Sequence[int]) -> Iterator[SortStep]:
        """Пошагово выполняет сортировку на копии массива, генерируя ``SortStep``.

        Args:
            arr: Исходная последовательность чисел (не мутируется).

        Yields:
            Объекты ``SortStep``, отражающие каждый шаг сравнения и перестановки.
        """
