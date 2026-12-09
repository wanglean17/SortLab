"""Пакет генерации и загрузки тестовых массивов для SortLab."""

from data.generator import (
    DATASET_LABELS_RU,
    DATASET_TYPES,
    DEFAULT_SEED,
    MAX_SIZE,
    MIN_SIZE,
    DatasetType,
    generate_array,
    load_array_from_file,
)

__all__ = [
    "DATASET_LABELS_RU",
    "DATASET_TYPES",
    "DEFAULT_SEED",
    "MAX_SIZE",
    "MIN_SIZE",
    "DatasetType",
    "generate_array",
    "load_array_from_file",
]
