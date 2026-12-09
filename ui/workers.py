"""Фоновые потоки (QThread) для тяжёлых вычислений."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QThread, Signal

# task(progress_emit, is_cancelled) -> результат
Task = Callable[[Callable[[int, int, str], None], Callable[[], bool]], Any]


class TaskWorker(QThread):
    """Выполняет ``task`` в отдельном потоке; сигналы доставляются в GUI-поток."""

    progress = Signal(int, int, str)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, task: Task, parent=None) -> None:
        super().__init__(parent)
        self._task = task
        self._cancel = False

    def cancel(self) -> None:
        """Запрашивает отмену (кооперативно: проверяется между запусками алгоритмов)."""
        self._cancel = True

    def is_cancelled(self) -> bool:
        return self._cancel

    def run(self) -> None:  # noqa: D401 — вызывается Qt в рабочем потоке
        try:
            result = self._task(self.progress.emit, self.is_cancelled)
        except Exception as exc:  # noqa: BLE001 — передаём любую ошибку в GUI
            self.failed.emit(f"{type(exc).__name__}: {exc}")
            return
        self.succeeded.emit(result)


def shutdown_worker(worker: TaskWorker | None, timeout_ms: int = 2000) -> None:
    """Корректно останавливает поток при закрытии окна."""
    if worker is None or not worker.isRunning():
        return
    worker.cancel()
    if not worker.wait(timeout_ms):
        worker.terminate()
        worker.wait(1000)
