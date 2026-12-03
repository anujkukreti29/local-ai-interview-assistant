"""Small thread-safe request epoch to discard superseded answers."""
from __future__ import annotations

import threading
import math


class RequestEpoch:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._current = 0

    def advance(self) -> int:
        with self._lock:
            self._current += 1
            return self._current

    def is_current(self, request_id: int) -> bool:
        with self._lock:
            return self._current == request_id

    @property
    def current(self) -> int:
        with self._lock:
            return self._current


class StageTimings:
    """Latest stage durations in seconds, held in RAM without interview content."""
    def __init__(self):
        self._lock = threading.Lock()
        self._values = {}

    def record(self, **seconds):
        with self._lock:
            for key, value in seconds.items():
                if isinstance(value, (int, float)) and math.isfinite(value) and value >= 0:
                    self._values[key] = float(value)

    def snapshot(self):
        with self._lock:
            return dict(self._values)

