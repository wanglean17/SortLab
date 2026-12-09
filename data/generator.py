"""Генератор тестовых массивов и загрузчик данных из файлов (.txt, .csv)."""

from __future__ import annotations

import random
import re
from pathlib import Path
from typing import Literal, TypeAlias

DatasetType: TypeAlias = Literal[
    "random",
    "sorted",
    "reversed",
    "nearly_sorted",
    "duplicates",
]

DEFAULT_SEED: int = 4517
MIN_SIZE: int = 10
MAX_SIZE: int = 10_000

DATASET_TYPES: tuple[DatasetType, ...] = (
    "random",
    "sorted",
    "reversed",
    "nearly_sorted",
    "duplicates",
)

DATASET_LABELS_RU: dict[DatasetType, str] = {
    "random": "Случайный массив",
    "sorted": "Отсортированный массив",
    "reversed": "Обратно отсортированный",
    "nearly_sorted": "Почти отсортированный",
    "duplicates": "Много дубликатов (0..4)",
}

_SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".txt", ".csv"})
_TOKEN_SPLIT_RE: re.Pattern[str] = re.compile(r"[\s,;]+")


def generate_array(
    size: int,
    dataset_type: DatasetType | str = "random",
    seed: int | None = DEFAULT_SEED,
    value_range: tuple[int, int] | None = None,
    strict_bounds: bool = False,
) -> list[int]:
    """Генерирует массив целых чисел заданного размера и типа.

    Использует изолированный генератор ``random.Random(seed)`` для полной
    воспроизводимости экспериментов без влияния на глобальное состояние ``random``.

    Args:
        size: Количество элементов массива (рекомендуемый диапазон 10..10 000;
            граничные размеры 0..9 также поддерживаются при ``strict_bounds=False``).
        dataset_type: Тип набора данных:
            - ``"random"`` — случайные числа в диапазоне ``[-size, size]`` (или ``value_range``);
            - ``"sorted"`` — возрастающая последовательность ``[1, 2, ..., size]``;
            - ``"reversed"`` — убывающая последовательность ``[size, size - 1, ..., 1]``;
            - ``"nearly_sorted"`` — отсортированный массив с обменом небольшого числа
              элементов (~5%), обязательно включая крайние элементы;
            - ``"duplicates"`` — массив с большим числом повторов (значения ``0..4``).
        seed: Зерно генератора случайных чисел (по умолчанию ``4517``).
        value_range: Необязательный кортеж ``(min_val, max_val)`` включительно.
        strict_bounds: Если ``True``, проверяет принадлежность ``size`` диапазону
            ``[MIN_SIZE, MAX_SIZE]`` (10..10 000).

    Returns:
        Новый список целых чисел длины ``size``.

    Raises:
        TypeError: Если ``size`` не является целым числом.
        ValueError: Если ``size < 0``, нарушен ``strict_bounds``, передан неизвестный
            ``dataset_type`` или некорректный ``value_range``.
    """
    if isinstance(size, bool) or not isinstance(size, int):
        raise TypeError(f"Размер массива должен быть int, получено: {type(size).__name__}")

    if size < 0:
        raise ValueError(f"Размер массива не может быть отрицательным: {size}")

    if strict_bounds and not (MIN_SIZE <= size <= MAX_SIZE):
        raise ValueError(
            f"Размер массива должен быть в диапазоне [{MIN_SIZE}, {MAX_SIZE}], получено: {size}"
        )

    if dataset_type not in DATASET_TYPES:
        allowed = ", ".join(DATASET_TYPES)
        raise ValueError(
            f"Неизвестный тип данных {dataset_type!r}. Допустимые типы: {allowed}"
        )

    if value_range is not None:
        low, high = value_range
        if low > high:
            raise ValueError(
                f"Нижняя граница диапазона ({low}) больше верхней ({high})"
            )

    if size == 0:
        return []

    rng = random.Random(seed)

    if dataset_type == "random":
        low, high = value_range if value_range is not None else (-size, size)
        return [rng.randint(low, high) for _ in range(size)]

    if dataset_type == "sorted":
        if value_range is None:
            return list(range(1, size + 1))
        low, high = value_range
        if size == 1:
            return [low]
        span = high - low
        return [low + (span * idx) // (size - 1) for idx in range(size)]

    if dataset_type == "reversed":
        if value_range is None:
            return list(range(size, 0, -1))
        low, high = value_range
        if size == 1:
            return [high]
        span = high - low
        return [high - (span * idx) // (size - 1) for idx in range(size)]

    if dataset_type == "nearly_sorted":
        if value_range is None:
            arr = list(range(1, size + 1))
        else:
            low, high = value_range
            span = high - low
            arr = (
                [low]
                if size == 1
                else [low + (span * idx) // (size - 1) for idx in range(size)]
            )

        if size >= 2:
            # Обязательный обмен крайних элементов массива
            arr[0], arr[-1] = arr[-1], arr[0]

        if size >= 4:
            # Небольшое число дополнительных обменов (~5% внутренних элементов)
            extra_swaps = max(1, size // 20)
            interior_count = size - 2
            for _ in range(extra_swaps):
                idx_a = rng.randint(1, size - 2)
                idx_b = rng.randint(1, size - 2)
                if idx_a == idx_b:
                    idx_b = 1 + ((idx_a - 1 + 1) % interior_count)
                arr[idx_a], arr[idx_b] = arr[idx_b], arr[idx_a]
        return arr

    # dataset_type == "duplicates"
    low, high = value_range if value_range is not None else (0, 4)
    return [rng.randint(low, high) for _ in range(size)]


def load_array_from_file(
    file_path: str | Path,
    max_size: int | None = MAX_SIZE,
) -> list[int]:
    """Загружает массив целых чисел из текстового файла ``.txt`` или ``.csv``.

    Поддерживаются разделители: пробелы, табуляции, переводы строк, запятые ``,``
    и точки с запятой ``;``. Пустые строки и строки-комментарии, начинающиеся с ``#``,
    игнорируются.

    Args:
        file_path: Путь к файлу ``.txt`` или ``.csv``.
        max_size: Максимально допустимое количество элементов (по умолчанию ``10_000``,
            ``None`` — без ограничения).

    Returns:
        Список целых чисел, прочитанных из файла.

    Raises:
        FileNotFoundError: Если файл не существует.
        ValueError: Если расширение файла не поддерживается, обнаружено нечисловое
            значение или превышен ``max_size``.
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Файл не найден: {path}")

    suffix = path.suffix.lower()
    if suffix not in _SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(_SUPPORTED_EXTENSIONS))
        raise ValueError(
            f"Неподдерживаемый формат файла {suffix!r}. Ожидается: {allowed}"
        )

    content = path.read_text(encoding="utf-8-sig")
    numbers: list[int] = []

    for line_num, raw_line in enumerate(content.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        tokens = _TOKEN_SPLIT_RE.split(stripped)
        for token in tokens:
            if not token:
                continue
            try:
                numbers.append(int(token))
            except ValueError as exc:
                raise ValueError(
                    f"Некорректное целое число {token!r} в строке {line_num} файла {path.name}"
                ) from exc

    if max_size is not None and len(numbers) > max_size:
        raise ValueError(
            f"Количество элементов в файле ({len(numbers)}) превышает максимум ({max_size})"
        )

    return numbers
