"""Модуль сравнительного бенчмаркинга и серий экспериментов для SortLab."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias

from algorithms import SortAlgorithm, SortMetrics, SortResult, get_algorithm, list_algorithms
from data.generator import DEFAULT_SEED, DatasetType, generate_array

DEFAULT_BENCHMARK_SIZES: tuple[int, ...] = (10, 100, 500, 1000, 5000, 10_000)

ProgressCallback: TypeAlias = Callable[[int, int, str], None]
CancelCheck: TypeAlias = Callable[[], bool]


@dataclass(slots=True)
class BenchmarkPoint:
    """Результат измерения одного алгоритма на фиксированном размере и типе данных.

    Attributes:
        algorithm_id: Строковый идентификатор алгоритма.
        algorithm_name_ru: Русское название алгоритма.
        algorithm_name_en: Английское название алгоритма.
        size: Размер входного массива ``n``.
        dataset_type: Тип сгенерированного массива.
        repeats: Количество выполненных повторов для усреднения времени.
        avg_time: Среднее чистое время выполнения (сек).
        min_time: Минимальное чистое время выполнения среди повторов (сек).
        max_time: Максимальное чистое время выполнения среди повторов (сек).
        comparisons: Количество сравнений элементов массива.
        swaps: Количество перестановок / записей перемещаемых элементов.
        iterations: Количество основных итераций алгоритма.
        array_accesses: Общее число обращений к массиву.
    """

    algorithm_id: str
    algorithm_name_ru: str
    algorithm_name_en: str
    size: int
    dataset_type: str
    repeats: int
    avg_time: float
    min_time: float
    max_time: float
    comparisons: int
    swaps: int
    iterations: int
    array_accesses: int


@dataclass(slots=True)
class BenchmarkSeriesResult:
    """Сводный результат серии экспериментов по набору размеров массивов.

    Attributes:
        points: Плоский список всех измеренных точек.
        by_algorithm: Словарь ``algorithm_id -> list[BenchmarkPoint]`` для графиков.
        sizes: Список размеров массивов, запрошенных в серии.
        dataset_type: Тип тестовых данных серии.
        repeats: Количество повторов на каждую точку.
        seed: Использованный ``seed`` генератора данных.
        cancelled: ``True``, если выполнение было прервано через ``is_cancelled``.
    """

    points: list[BenchmarkPoint] = field(default_factory=list)
    by_algorithm: dict[str, list[BenchmarkPoint]] = field(default_factory=dict)
    sizes: list[int] = field(default_factory=list)
    dataset_type: str = "random"
    repeats: int = 1
    seed: int | None = DEFAULT_SEED
    cancelled: bool = False


def _resolve_algorithms(
    algorithms: Sequence[str | SortAlgorithm] | None,
) -> list[SortAlgorithm]:
    """Преобразует последовательность идентификаторов или объектов в список ``SortAlgorithm``."""
    if algorithms is None:
        return list_algorithms()

    resolved: list[SortAlgorithm] = []
    for item in algorithms:
        if isinstance(item, SortAlgorithm):
            resolved.append(item)
        elif isinstance(item, str):
            resolved.append(get_algorithm(item))
        else:
            raise TypeError(
                f"Ожидался идентификатор str или SortAlgorithm, получено: {type(item).__name__}"
            )

    if not resolved:
        raise ValueError("Список выбранных алгоритмов не должен быть пустым.")

    return resolved


def benchmark_on_array(
    arr: Sequence[int],
    algorithms: Sequence[str | SortAlgorithm] | None = None,
    repeats: int = 1,
    progress_callback: ProgressCallback | None = None,
    is_cancelled: CancelCheck | None = None,
) -> dict[str, SortResult]:
    """Запускает выбранные алгоритмы на независимых копиях ``arr.copy()`` одного массива.

    Args:
        arr: Исходный массив, который остаётся неизменным.
        algorithms: Список алгоритмов (идентификаторы или экземпляры); ``None`` — все 6.
        repeats: Число запусков каждого алгоритма для усреднения времени (``>= 1``).
        progress_callback: Колбэк ``(completed_steps, total_steps, status_text)``.
        is_cancelled: Функция проверки запроса отмены (возвращает ``True`` для остановки).

    Returns:
        Словарь ``algorithm_id -> SortResult`` со средним временем выполнения за ``repeats``
        прогонов на независимых копиях исходного массива.

    Raises:
        ValueError: Если ``repeats < 1`` или список алгоритмов пуст.
    """
    if repeats < 1:
        raise ValueError(f"Параметр repeats должен быть >= 1, получено: {repeats}")

    resolved = _resolve_algorithms(algorithms)
    base_array = list(arr)
    total_steps = len(resolved) * repeats
    completed = 0
    results: dict[str, SortResult] = {}

    for algo in resolved:
        if is_cancelled is not None and is_cancelled():
            break

        times: list[float] = []
        last_result: SortResult | None = None

        for repeat_idx in range(repeats):
            if is_cancelled is not None and is_cancelled():
                break

            independent_copy = base_array.copy()
            run_result = algo.run(independent_copy)
            times.append(run_result.metrics.execution_time)
            last_result = run_result
            completed += 1

            if progress_callback is not None:
                progress_callback(
                    completed,
                    total_steps,
                    f"{algo.name_ru}: запуск {repeat_idx + 1}/{repeats}",
                )

        if last_result is not None and len(times) == repeats:
            avg_time = sum(times) / len(times)
            averaged_metrics = SortMetrics(
                comparisons=last_result.metrics.comparisons,
                swaps=last_result.metrics.swaps,
                iterations=last_result.metrics.iterations,
                array_accesses=last_result.metrics.array_accesses,
                execution_time=avg_time,
            )
            results[algo.id] = SortResult(
                sorted_array=last_result.sorted_array,
                metrics=averaged_metrics,
            )

    return results


def run_benchmark_series(
    sizes: Sequence[int] = DEFAULT_BENCHMARK_SIZES,
    dataset_type: DatasetType | str = "random",
    algorithms: Sequence[str | SortAlgorithm] | None = None,
    repeats: int = 3,
    seed: int | None = DEFAULT_SEED,
    progress_callback: ProgressCallback | None = None,
    is_cancelled: CancelCheck | None = None,
    on_start: ProgressCallback | None = None,
) -> BenchmarkSeriesResult:
    """Проводит серию экспериментов по списку размеров массивов с усреднением времени.

    Для каждого размера из ``sizes`` генерируется один эталонный массив с заданным
    ``seed``, после чего каждый алгоритм запускается ``repeats`` раз на независимой
    копии ``base_arr.copy()``. Поддерживаются колбэки прогресса и отмены для работы
    в фоновом потоке ``QThread``.

    Args:
        sizes: Последовательность размеров массивов (например, ``[10, 100, 500, ...]``).
        dataset_type: Тип данных (``"random"``, ``"sorted"``, ``"reversed"``,
            ``"nearly_sorted"``, ``"duplicates"``).
        algorithms: Выбранные алгоритмы (``None`` — все 6 алгоритмов).
        repeats: Количество повторов для усреднения ``execution_time`` (``>= 1``).
        seed: Зерно генератора данных (по умолчанию ``4517``).
        progress_callback: Колбэк ``(completed_steps, total_steps, status_text)``.
        is_cancelled: Колбэк проверки отмены ``() -> bool``.
        on_start: Необязательный колбэк, вызываемый ПЕРЕД каждым запуском
            (``(completed_steps, total_steps, status_text)``): показывает, что считается сейчас.

    Returns:
        Объект ``BenchmarkSeriesResult`` с точками измерений и группировкой по алгоритмам.

    Raises:
        ValueError: Если ``sizes`` пуст, содержит отрицательный размер или ``repeats < 1``.
    """
    if repeats < 1:
        raise ValueError(f"Параметр repeats должен быть >= 1, получено: {repeats}")

    size_list = list(sizes)
    if not size_list:
        raise ValueError("Список размеров sizes не должен быть пустым.")
    if any(s < 0 for s in size_list):
        raise ValueError(f"Размеры массивов должны быть неотрицательными: {size_list}")

    resolved = _resolve_algorithms(algorithms)
    by_algorithm: dict[str, list[BenchmarkPoint]] = {algo.id: [] for algo in resolved}
    points: list[BenchmarkPoint] = []

    total_ops = len(size_list) * len(resolved) * repeats
    completed_ops = 0
    cancelled = False

    for size in size_list:
        if is_cancelled is not None and is_cancelled():
            cancelled = True
            break

        base_arr = generate_array(size=size, dataset_type=dataset_type, seed=seed)

        for algo in resolved:
            if is_cancelled is not None and is_cancelled():
                cancelled = True
                break

            times: list[float] = []
            sample_metrics: SortMetrics | None = None

            for repeat_idx in range(repeats):
                if is_cancelled is not None and is_cancelled():
                    cancelled = True
                    break

                if on_start is not None:
                    on_start(
                        completed_ops,
                        total_ops,
                        f"Считается: {algo.name_ru} | n={size} | повтор {repeat_idx + 1}/{repeats}",
                    )
                run_res = algo.run(base_arr.copy())
                times.append(run_res.metrics.execution_time)
                sample_metrics = run_res.metrics
                completed_ops += 1

                if progress_callback is not None:
                    progress_callback(
                        completed_ops,
                        total_ops,
                        (
                            f"{algo.name_ru} | n={size} | "
                            f"повтор {repeat_idx + 1}/{repeats}"
                        ),
                    )

            if cancelled:
                break

            assert sample_metrics is not None
            point = BenchmarkPoint(
                algorithm_id=algo.id,
                algorithm_name_ru=algo.name_ru,
                algorithm_name_en=algo.name_en,
                size=size,
                dataset_type=str(dataset_type),
                repeats=repeats,
                avg_time=sum(times) / len(times),
                min_time=min(times),
                max_time=max(times),
                comparisons=sample_metrics.comparisons,
                swaps=sample_metrics.swaps,
                iterations=sample_metrics.iterations,
                array_accesses=sample_metrics.array_accesses,
            )
            points.append(point)
            by_algorithm[algo.id].append(point)

        if cancelled:
            break

    return BenchmarkSeriesResult(
        points=points,
        by_algorithm=by_algorithm,
        sizes=size_list,
        dataset_type=str(dataset_type),
        repeats=repeats,
        seed=seed,
        cancelled=cancelled,
    )
