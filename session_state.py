"""Small thread-safe request epoch to discard superseded answers."""
from __future__ import annotations

import threading
import math
import re


def turn_state(question, facts, entity, previous=None):
    """Compact topic metadata; callers retain at most four RAM-only turns."""
    text = question + '\n' + facts
    return {
        'active_entity': entity,
        'topic_changed': bool(previous and previous.get('active_entity') != entity),
        'referenced_files': list(dict.fromkeys(re.findall(r'[\w./\\-]+\.(?:py|cpp|md|txt|json|csv|sql)', text)))[:12],
        'recent_technologies': list(dict.fromkeys(re.findall(r'(?:Tools|Technologies|Tech):\s*([^\n]+)', facts, re.I)))[:6],
        'current_task': question[:300],
        'named_entities': [entity] if entity else [],
    }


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

