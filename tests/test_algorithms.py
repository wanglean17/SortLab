"""Автотесты алгоритмического ядра, генератора данных и бенчмаркинга SortLab (Этап 1)."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest

from algorithms import (
    ALGORITHMS,
    ALGORITHM_METADATA,
    BubbleSort,
    SortAlgorithm,
    get_algorithm,
    list_algorithms,
)
from analysis.benchmark import benchmark_on_array, run_benchmark_series
from data.generator import (
    DATASET_TYPES,
    DEFAULT_SEED,
    generate_array,
    load_array_from_file,
)

TEST_SIZES: tuple[int, ...] = (10, 100, 200, 400)

BOUNDARY_CASES: dict[str, list[int]] = {
    "empty": [],
    "single": [1],
    "two_reversed": [2, 1],
    "negatives": [-3, -1, -2],
    "all_equal_10": [4] * 10,
    "mixed_duplicates": [3, -2, 3, 0, -2],
}


def _build_26_datasets() -> list[tuple[str, list[int]]]:
    """Формирует 26 тестовых наборов: 4 размера × 5 типов (seed=4517) + 6 граничных."""
    datasets: list[tuple[str, list[int]]] = []
    for size in TEST_SIZES:
        for dtype in DATASET_TYPES:
            label = f"{dtype}_n{size}"
            datasets.append(
                (label, generate_array(size=size, dataset_type=dtype, seed=DEFAULT_SEED))
            )
    for name, arr in BOUNDARY_CASES.items():
        datasets.append((f"edge_{name}", arr.copy()))
    return datasets


DATASETS_26: list[tuple[str, list[int]]] = _build_26_datasets()
ALL_ALGORITHM_IDS: tuple[str, ...] = tuple(ALGORITHMS.keys())


def test_dataset_matrix_counts() -> None:
    """Гарантирует, что матрица проверки состоит ровно из 6 × 26 = 156 комбинаций."""
    assert len(ALL_ALGORITHM_IDS) == 6
    assert len(DATASETS_26) == 26
    assert len(ALL_ALGORITHM_IDS) * len(DATASETS_26) == 156


@pytest.mark.parametrize("algo_id", ALL_ALGORITHM_IDS)
@pytest.mark.parametrize(
    ("dataset_name", "sample_array"),
    DATASETS_26,
    ids=[name for name, _ in DATASETS_26],
)
def test_algorithm_run_156_cases(
    algo_id: str,
    dataset_name: str,
    sample_array: list[int],
) -> None:
    """Проверяет все 6 алгоритмов на 26 наборах (156 проверок) против встроенной sorted()."""
    algo: SortAlgorithm = get_algorithm(algo_id)
    input_arr = sample_array.copy()
    original_snapshot = sample_array.copy()
    expected = sorted(original_snapshot)

    result = algo.run(input_arr)

    assert result.sorted_array == expected, (
        f"{algo.name_en} неверно отсортировал набор {dataset_name}"
    )
    assert input_arr == original_snapshot, (
        f"{algo.name_en}.run() мутировал входной массив на наборе {dataset_name}"
    )
    assert result.sorted_array is not input_arr
    assert result.metrics.comparisons >= 0
    assert result.metrics.swaps >= 0
    assert result.metrics.iterations >= 0
    assert result.metrics.array_accesses >= 0
    assert result.metrics.execution_time >= 0.0


@pytest.mark.parametrize("algo_id", ALL_ALGORITHM_IDS)
@pytest.mark.parametrize(
    ("dataset_name", "sample_array"),
    DATASETS_26,
    ids=[name for name, _ in DATASETS_26],
)
def test_algorithm_steps_parity_and_immutability(
    algo_id: str,
    dataset_name: str,
    sample_array: list[int],
) -> None:
    """Проверяет пошаговый генератор steps(): неизменность входа, результат и счётчики."""
    algo = get_algorithm(algo_id)
    input_arr = sample_array.copy()
    original_snapshot = sample_array.copy()
    expected = sorted(original_snapshot)

    step_iter = algo.steps(input_arr)
    first_step = next(step_iter, None)
    assert first_step is not None, f"{algo.name_en}.steps() не выдал ни одного шага"

    first_array_copy = first_step.array.copy()
    first_comparisons = first_step.metrics.comparisons

    last_step = first_step
    for step in step_iter:
        last_step = step

    assert input_arr == original_snapshot, (
        f"{algo.name_en}.steps() мутировал исходный массив ({dataset_name})"
    )
    assert last_step.array == expected, (
        f"{algo.name_en}.steps() дал неверный итоговый массив ({dataset_name})"
    )
    assert last_step.sorted_indices == frozenset(range(len(expected)))
    assert isinstance(last_step.description, str) and len(last_step.description) > 0

    # Проверка, что ранние снимки SortStep не мутировались последующими шагами
    assert first_step.array == first_array_copy
    assert first_step.metrics.comparisons == first_comparisons

    # Счётчики в режиме анализа и в финальном шаге генератора должны совпадать
    run_metrics = algo.run(original_snapshot).metrics
    assert last_step.metrics.comparisons == run_metrics.comparisons
    assert last_step.metrics.swaps == run_metrics.swaps
    assert last_step.metrics.iterations == run_metrics.iterations
    assert last_step.metrics.array_accesses == run_metrics.array_accesses


@pytest.mark.parametrize("n", [10, 50, 200, 400])
def test_bubble_sort_exact_reversed_comparisons(n: int) -> None:
    """На обратно отсортированном массиве число сравнений Bubble Sort равно n*(n-1)/2."""
    rev = generate_array(size=n, dataset_type="reversed", seed=DEFAULT_SEED)
    res = BubbleSort().run(rev)
    assert res.metrics.comparisons == n * (n - 1) // 2


def test_comparison_growth_ratio_on_reversed_200_vs_400() -> None:
    """Проверяет рост числа сравнений на обратном массиве при увеличении n с 200 до 400.

    У квадратичных алгоритмов (Bubble, Selection, Insertion) отношение ~4.0,
    у O(n log n) алгоритмов (Merge, Quick, Heap) — существенно ниже (< 2.6).
    """
    rev_200 = generate_array(size=200, dataset_type="reversed", seed=DEFAULT_SEED)
    rev_400 = generate_array(size=400, dataset_type="reversed", seed=DEFAULT_SEED)

    quadratic_ids = ("bubble", "selection", "insertion")
    loglinear_ids = ("merge", "quick", "heap")

    for algo_id in quadratic_ids:
        algo = get_algorithm(algo_id)
        c_200 = algo.run(rev_200).metrics.comparisons
        c_400 = algo.run(rev_400).metrics.comparisons
        ratio = c_400 / c_200
        assert 3.85 <= ratio <= 4.15, (
            f"Ожидался квадратичный рост ~4.0 для {algo.name_en}, получено {ratio:.3f}"
        )

    for algo_id in loglinear_ids:
        algo = get_algorithm(algo_id)
        c_200 = algo.run(rev_200).metrics.comparisons
        c_400 = algo.run(rev_400).metrics.comparisons
        ratio = c_400 / c_200
        assert ratio < 2.6, (
            f"Ожидался субквадратичный рост O(n log n) для {algo.name_en}, получено {ratio:.3f}"
        )


@pytest.mark.parametrize("dtype", DATASET_TYPES)
def test_quick_sort_10000_no_degradation_or_recursion_error(dtype: str) -> None:
    """Проверяет 3-way Quick Sort на массивах размером 10 000 всех 5 типов."""
    arr = generate_array(size=10_000, dataset_type=dtype, seed=DEFAULT_SEED)
    expected = sorted(arr)
    quick = get_algorithm("quick")

    result = quick.run(arr)

    assert result.sorted_array == expected
    # Квадратичная деградация дала бы ~50 000 000 сравнений; O(n log n) — < 400 000
    assert result.metrics.comparisons < 500_000


def test_no_builtin_sort_used_in_algorithms() -> None:
    """Статическая AST-проверка: внутри пакета algorithms нет вызовов sort() и sorted()."""
    algo_dir = Path(__file__).resolve().parent.parent / "algorithms"
    py_files = list(algo_dir.glob("*.py"))
    assert len(py_files) >= 8

    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id == "sorted":
                    pytest.fail(f"Обнаружен запрещённый вызов sorted() в {py_file.name}")
                if isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                    pytest.fail(f"Обнаружен запрещённый вызов .sort() в {py_file.name}")


def test_algorithm_metadata_completeness() -> None:
    """Проверяет наличие русских/английских названий и сложностей у всех 6 алгоритмов."""
    assert len(list_algorithms()) == 6
    for algo in list_algorithms():
        meta = algo.metadata
        assert meta == ALGORITHM_METADATA[algo.id]
        assert meta.name_ru.strip()
        assert meta.name_en.strip()
        assert meta.best_time.startswith("O(")
        assert meta.average_time.startswith("O(")
        assert meta.worst_time.startswith("O(")
        assert meta.space_complexity.startswith("O(")


def test_generator_reproducibility_and_shapes() -> None:
    """Проверяет воспроизводимость по seed=4517 и свойства всех 5 типов массивов."""
    for dtype in DATASET_TYPES:
        a1 = generate_array(100, dtype, seed=4517)
        a2 = generate_array(100, dtype, seed=4517)
        assert a1 == a2
        assert len(a1) == 100

    assert generate_array(50, "random", seed=4517) != generate_array(50, "random", seed=9999)
    assert generate_array(10, "sorted") == list(range(1, 11))
    assert generate_array(10, "reversed") == list(range(10, 0, -1))

    dups = generate_array(200, "duplicates", seed=4517)
    assert set(dups).issubset({0, 1, 2, 3, 4})

    nearly = generate_array(50, "nearly_sorted", seed=4517)
    assert nearly[0] == 50 and nearly[-1] == 1
    assert sorted(nearly) == list(range(1, 51))


def test_load_array_from_txt_and_csv(tmp_path: Path) -> None:
    """Проверяет загрузку массивов чисел из .txt и .csv, а также обработку ошибок."""
    txt_file = tmp_path / "sample.txt"
    txt_file.write_text("# Тестовый набор\n10 -5 3\n42, 0; -12\n", encoding="utf-8")
    assert load_array_from_file(txt_file) == [10, -5, 3, 42, 0, -12]

    csv_file = tmp_path / "sample.csv"
    csv_file.write_text("7, -2, 15\n8;9;1\n", encoding="utf-8-sig")
    assert load_array_from_file(csv_file) == [7, -2, 15, 8, 9, 1]

    bad_ext = tmp_path / "sample.json"
    bad_ext.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(ValueError, match="Неподдерживаемый формат"):
        load_array_from_file(bad_ext)

    bad_val = tmp_path / "broken.txt"
    bad_val.write_text("1 2 abc 4", encoding="utf-8")
    with pytest.raises(ValueError, match="Некорректное целое число"):
        load_array_from_file(bad_val)


def test_benchmark_series_and_cancellation() -> None:
    """Проверяет запуск бенчмарков, независимость копий, колбэк прогресса и отмену."""
    source = [9, -1, 4, 4, 0, 2, -5, 8, 3, 1]
    snapshot = source.copy()
    single_res = benchmark_on_array(source, algorithms=["bubble", "quick"], repeats=2)
    assert source == snapshot
    assert set(single_res.keys()) == {"bubble", "quick"}
    assert single_res["bubble"].sorted_array == sorted(snapshot)
    assert single_res["quick"].sorted_array == sorted(snapshot)

    progress_events: list[tuple[int, int, str]] = []
    series = run_benchmark_series(
        sizes=[10, 30],
        dataset_type="random",
        algorithms=["insertion", "merge"],
        repeats=2,
        seed=DEFAULT_SEED,
        progress_callback=lambda done, total, msg: progress_events.append((done, total, msg)),
    )
    assert not series.cancelled
    assert len(series.points) == 4
    assert len(progress_events) == 8
    assert progress_events[-1][0] == progress_events[-1][1] == 8

    # Проверка отмены посреди серии экспериментов
    calls = 0

    def cancel_after_two() -> bool:
        nonlocal calls
        calls += 1
        return calls > 3

    cancelled_series = run_benchmark_series(
        sizes=[10, 50, 100],
        algorithms=["bubble", "heap"],
        repeats=2,
        is_cancelled=cancel_after_two,
    )
    assert cancelled_series.cancelled is True
    assert len(cancelled_series.points) < 6
