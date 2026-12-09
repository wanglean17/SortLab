"""Точка входа проекта SortLab (Этап 1: CLI-проверка алгоритмического ядра)."""

from __future__ import annotations

import argparse
import sys

from algorithms import list_algorithms
from analysis.benchmark import benchmark_on_array
from data.generator import DATASET_TYPES, DEFAULT_SEED, generate_array


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="SortLab",
        description="SortLab (Этап 1) — CLI-проверка алгоритмического ядра и бенчмаркинга.",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=500,
        help="Размер тестового массива (по умолчанию: 500).",
    )
    parser.add_argument(
        "--type",
        dest="dataset_type",
        choices=DATASET_TYPES,
        default="random",
        help="Тип генерируемого массива (по умолчанию: random).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"Зерно генератора случайных чисел (по умолчанию: {DEFAULT_SEED}).",
    )
    parser.add_argument(
        "--repeats",
        type=int,
        default=3,
        help="Количество повторов для усреднения времени (по умолчанию: 3).",
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Запустить CLI-проверку ядра вместо графического интерфейса.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Запускает GUI; с флагом ``--cli`` — CLI-проверку всех 6 алгоритмов."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--cli" not in argv:
        from ui.main_window import run_gui

        return run_gui([sys.argv[0], *argv])
    argv.remove("--cli")
    args = _build_parser().parse_args(argv)

    source = generate_array(
        size=args.size,
        dataset_type=args.dataset_type,
        seed=args.seed,
    )
    expected = sorted(source)
    results = benchmark_on_array(source, repeats=args.repeats)

    print(
        f"SortLab — Этап 1 (CLI-проверка ядра)\n"
        f"Параметры: size={args.size}, type={args.dataset_type}, "
        f"seed={args.seed}, repeats={args.repeats}\n"
    )
    header = (
        f"{'Алгоритм':<26} | {'Сравнения':>11} | {'Перестановки':>12} | "
        f"{'Обращения':>11} | {'Время (мс)':>10} | {'Статус':>6}"
    )
    print(header)
    print("-" * len(header))

    all_ok = True
    for algo in list_algorithms():
        res = results[algo.id]
        m = res.metrics
        is_ok = res.sorted_array == expected
        all_ok = all_ok and is_ok
        status = "OK" if is_ok else "FAIL"
        print(
            f"{algo.name_en:<26} | {m.comparisons:>11} | {m.swaps:>12} | "
            f"{m.array_accesses:>11} | {m.execution_time * 1000:>10.4f} | {status:>6}"
        )

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
