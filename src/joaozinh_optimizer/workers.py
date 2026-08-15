from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QThread, Signal

from .system_info import overview


class ActionWorker(QThread):
    progress_changed = Signal(int, str)
    output = Signal(str)
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, task: Callable[[Callable[[int, str], None], Callable[[str], None]], str]) -> None:
        super().__init__()
        self.task = task

    def run(self) -> None:
        try:
            result = self.task(self.progress_changed.emit, self.output.emit)
            self.completed.emit(result)
        except Exception as exc:  # surfaced in the GUI and retained in local logs by actions
            self.failed.emit(str(exc))


class TelemetryWorker(QThread):
    """Collects system data away from the GUI event loop."""

    snapshot_ready = Signal(dict)
    failed = Signal(str)

    def __init__(self, include_static: bool = False) -> None:
        super().__init__()
        self.include_static = include_static

    def run(self) -> None:
        try:
            self.snapshot_ready.emit(overview(include_static=self.include_static))
        except Exception as exc:
            self.failed.emit(str(exc))
