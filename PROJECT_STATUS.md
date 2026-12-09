# SortLab — Статус проекта и контракты модулей

## Выполненные этапы

### Этап 1 из 3 — Алгоритмическое ядро, генератор данных, бенчмаркинг и автотесты (ЗАВЕРШЁН)

- **Окружение**: Python `3.15.2`, виртуальное окружение `.venv`
  - `PySide6 == 6.12.1` (установлен и проверен импорт)
  - `matplotlib == 3.11.2` (установлен и проверен импорт)
  - `pytest == 9.2.0`
- **Структура проекта**: созданы пакеты `algorithms/`, `data/`, `analysis/`, `tests/`, CLI-точка входа `main.py`, `requirements.txt`.
- **Результаты тестирования (`pytest -v`)**: **328 passed (100%)** за ~3.3 с:
  - 156 параметризованных проверок режима анализа `run(arr)` (6 алгоритмов × 26 наборов данных, эталон — `sorted()`).
  - 156 параметризованных проверок пошагового режима `steps(arr)` (неизменность исходного массива, совпадение отсортированного результата и полное совпадение счётчиков метрик с `run(arr)`).
  - Проверка точной формулы `n * (n - 1) // 2` для Bubble Sort на обратном массиве и коэффициента роста сравнений `n=200 -> n=400` (`~4.01` для квадратичных алгоритмов, `< 2.6` для `O(n log n)`).
  - Стресс-тест 3-way Quick Sort на массивах `n = 10 000` всех 5 типов (отсутствие `RecursionError` и деградации до `O(n²)`).
  - Статическая AST-проверка отсутствия вызовов `sort()` / `sorted()` внутри `algorithms/`.
  - Тесты воспроизводимости генератора (`seed=4517`), загрузки `.txt`/`.csv`, серий бенчмарков, колбэка прогресса и отмены.

---

## Контракты модулей для Этапов 2 и 3 (GUI и аналитика)

### 1. Пакет `algorithms`

#### Структуры данных (`algorithms/base.py`)

- `SortMetrics`:
  - `comparisons: int = 0` — только сравнения значений элементов массива между собой.
  - `swaps: int = 0` — количество перестановок / записей перемещаемых элементов.
  - `iterations: int = 0` — количество основных проходов / слияний / разбиений.
  - `array_accesses: int = 0` — суммарное число чтений и записей элементов массива.
  - `execution_time: float = 0.0` — чистое время сортировки в секундах (`time.perf_counter()`).
  - `snapshot() -> SortMetrics` — независимая копия счётчиков.
- `SortStep`:
  - `array: list[int]` — снимок текущего состояния массива.
  - `comparing: tuple[int, ...] = ()` — индексы сравниваемых элементов.
  - `swapping: tuple[int, ...] = ()` — индексы переставляемых/записываемых элементов.
  - `pivot: int | None = None` — индекс опорного элемента (Quick Sort) или `None`.
  - `sorted_indices: frozenset[int]` — индексы элементов на финальных позициях.
  - `description: str = ""` — краткое пояснение шага на русском языке.
  - `metrics: SortMetrics` — снимок метрик на текущем шаге.
- `SortResult`:
  - `sorted_array: list[int]`
  - `metrics: SortMetrics`
- `AlgorithmMetadata` (`frozen=True`):
  - `id: str` (`"bubble"`, `"selection"`, `"insertion"`, `"merge"`, `"quick"`, `"heap"`)
  - `name_ru: str`, `name_en: str`
  - `best_time: str`, `average_time: str`, `worst_time: str`, `space_complexity: str`
  - `stable: bool`

#### Интерфейс алгоритмов и реестр (`algorithms/__init__.py`)

- Базовый класс `SortAlgorithm`:
  - `algo.metadata -> AlgorithmMetadata`, `algo.id -> str`, `algo.name_ru -> str`, `algo.name_en -> str`
  - `algo.run(arr: Sequence[int]) -> SortResult` — режим анализа (на независимой копии `arr`).
  - `algo.steps(arr: Sequence[int]) -> Iterator[SortStep]` — пошаговый генератор для анимации (всегда выдаёт хотя бы финальный шаг, в том числе для `n <= 1`).
- Классы реализаций: `BubbleSort`, `SelectionSort`, `InsertionSort`, `MergeSort`, `QuickSort`, `HeapSort` (в каждом модуле также доступны обёртки `run(arr)` и `steps(arr)`).
- Реестр:
  - `ALGORITHMS: dict[str, SortAlgorithm]`
  - `ALGORITHM_METADATA: dict[str, AlgorithmMetadata]`
  - `get_algorithm(algorithm_id: str) -> SortAlgorithm`
  - `list_algorithms() -> list[SortAlgorithm]`

---

### 2. Пакет `data` (`data/generator.py`)

- Константы:
  - `DEFAULT_SEED: int = 4517`
  - `MIN_SIZE: int = 10`, `MAX_SIZE: int = 10_000`
  - `DATASET_TYPES: tuple[DatasetType, ...] = ("random", "sorted", "reversed", "nearly_sorted", "duplicates")`
  - `DATASET_LABELS_RU: dict[DatasetType, str]` — русские названия типов массивов для `QComboBox`.
- Функции:
  - `generate_array(size: int, dataset_type: DatasetType | str = "random", seed: int | None = 4517, value_range: tuple[int, int] | None = None, strict_bounds: bool = False) -> list[int]`
  - `load_array_from_file(file_path: str | Path, max_size: int | None = 10_000) -> list[int]` — загрузка целых чисел из `.txt` и `.csv` (разделители: пробелы, переводы строк, `,`, `;`; поддержка комментариев `#` и UTF-8 BOM).

---

### 3. Пакет `analysis` (`analysis/benchmark.py`)

- Константы и типы колбэков (для интеграции с `QThread`):
  - `DEFAULT_BENCHMARK_SIZES: tuple[int, ...] = (10, 100, 500, 1000, 5000, 10_000)`
  - `ProgressCallback = Callable[[int, int, str], None]` — `(completed_steps, total_steps, status_text)`
  - `CancelCheck = Callable[[], bool]` — возвращает `True` при запросе отмены пользователем.
- Структуры результатов:
  - `BenchmarkPoint` — `algorithm_id`, `algorithm_name_ru`, `algorithm_name_en`, `size`, `dataset_type`, `repeats`, `avg_time`, `min_time`, `max_time`, `comparisons`, `swaps`, `iterations`, `array_accesses`.
  - `BenchmarkSeriesResult` — `points: list[BenchmarkPoint]`, `by_algorithm: dict[str, list[BenchmarkPoint]]`, `sizes`, `dataset_type`, `repeats`, `seed`, `cancelled: bool`.
- Функции:
  - `benchmark_on_array(arr: Sequence[int], algorithms: Sequence[str | SortAlgorithm] | None = None, repeats: int = 1, progress_callback: ProgressCallback | None = None, is_cancelled: CancelCheck | None = None) -> dict[str, SortResult]`
  - `run_benchmark_series(sizes: Sequence[int] = DEFAULT_BENCHMARK_SIZES, dataset_type: DatasetType | str = "random", algorithms: Sequence[str | SortAlgorithm] | None = None, repeats: int = 3, seed: int | None = 4517, progress_callback: ProgressCallback | None = None, is_cancelled: CancelCheck | None = None) -> BenchmarkSeriesResult`

---

### Этап 2 из 3 — GUI на PySide6 и вкладка «Визуализация» (ЗАВЕРШЁН)

- **Новые модули**:
  - `visualization/visualizer_widget.py` — `VisualizerWidget` (QPainter): столбцы с поддержкой отрицательных значений (пунктирная нулевая линия), легенда цветов (обычный / сравнение / перестановка / pivot / отсортировано), числа на столбцах при `n <= 35`, строка комментария шага. API: `set_array(arr, description)`, `set_step(SortStep)`, `set_palette(LIGHT_PALETTE | DARK_PALETTE)`.
  - `ui/styles.py` — `get_stylesheet(dark: bool)`: светлая и тёмная QSS-темы (Segoe UI, скругления 8px, индиго-акцент).
  - `ui/visualization_tab.py` — `VisualizationTab`: слева данные (алгоритм, тип, размер 10..200 по умолчанию 30, seed 4517 + «Случайный seed», генерация, загрузка .txt/.csv до 200 чисел) и воспроизведение (Старт/Пауза/Шаг/Сброс, слайдер скорости 1000..2 мс через `QTimer`); в центре визуализатор; справа живая статистика, теоретическая сложность и «Чистое время сортировки (без анимации)» (`run()` на копии массива).
  - `ui/main_window.py` — `MainWindow` (`QTabWidget`): «Визуализация», «Сравнение»/«Эксперимент»/«Обучение» (заглушки «Будет добавлено на этапе 3»), «О проекте» (описание, архитектура, команда 4517); кнопка переключения темы; `run_gui()`.
  - `main.py` — по умолчанию запускает GUI; `python main.py --cli` — прежняя CLI-проверка ядра.
- **Проверки**: `pytest` — 328 passed (тесты этапа 1 не затронуты); `smoke_test_gui.py` (offscreen) — создание `MainWindow` на 1366×768, прогон всех 6 алгоритмов до конца, переключение тем и вкладок без ошибок.
- **Для Этапа 3**: вкладки «Сравнение», «Эксперимент», «Обучение» — заглушки в `MainWindow.__init__` (`_placeholder`), заменить на реальные виджеты; тяжёлые бенчмарки запускать в `QThread` с `progress_callback`/`is_cancelled`; `VisualizationTab.set_dark()` / `ui.styles.get_stylesheet()` — общая тема.

---

### Этап 3 из 3 — Аналитические вкладки, обучение, экспорт, документация (ЗАВЕРШЁН)

**ВСЕ ЭТАПЫ (1, 2, 3) ЗАВЕРШЕНЫ.**

- **Новые модули**:
  - `analysis/export.py` — `build_comparison_rows`, `compute_growth_rows` (коэффициенты роста между соседними n), `write_comparison_csv`, `write_series_csv` (CSV: UTF-8 BOM, разделитель `;`).
  - `analysis/benchmark.py` — в `run_benchmark_series` добавлен необязательный `on_start` (колбэк ПЕРЕД каждым запуском: «Считается: алгоритм | n | повтор»); обратная совместимость сохранена.
  - `ui/workers.py` — `TaskWorker(QThread)` (сигналы `progress/succeeded/failed`, `cancel()`), `shutdown_worker`.
  - `ui/plot_canvas.py` — `MplCanvas` (`FigureCanvasQTAgg`, темы, `save_png`), `ALGO_COLORS`; `ui/widgets.py` — `AlgorithmChecklist`, seed-поле.
  - `ui/comparison_tab.py` — «Сравнение»: чекбоксы 6 алгоритмов, n 10..10 000 (1000), 5 типов, seed 4517, QThread + прогресс + отмена, таблица из 7 колонок, график (время/сравнения/перестановки, лог. Y), экспорт CSV/PNG.
  - `ui/experiment_tab.py` — «Эксперимент»: пресеты (Быстрый/Стандартный/Полный/Свой), повторы 1..5, QThread с отображением текущего алгоритма и n, графики время/сравнения/перестановки (комбобокс + лог. Y), таблица коэффициентов роста, экспорт CSV/PNG.
  - `ui/learning_tab.py` + `ui/learning_content.py` — «Обучение»: справочник, мини-тест (10 вопросов, балл в %), игра «Угадай алгоритм».
  - `ui/main_window.py` — подключены все три вкладки, тема передаётся в них, `closeEvent` останавливает потоки.
  - `README.md` — документация на русском.
- **Проверки**: `pytest -v` — **335 passed** (328 прежних + 7 новых в `tests/test_analysis_export.py`: CSV, коэффициенты роста, `on_start`, вкладки в offscreen, PNG-экспорт, отмена, тест, игра); `smoke_test_gui.py` (offscreen) — все вкладки в светлой и тёмной темах, фоновые расчёты и экспорт без ошибок.
- **Ограничение**: отмена кооперативная — срабатывает после завершения текущего запуска алгоритма (на n = 10 000 для O(n²) это может занять десятки секунд).