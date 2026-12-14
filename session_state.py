"""Small thread-safe request epoch to discard superseded answers."""
from __future__ import annotations

import threading
import math
import re


class AnswerHistory:
    """Bounded RAM-only display history. Navigation never changes requests."""
    def __init__(self, limit=32):
        self.limit = limit
        self.entries = []
        self.view_id = None

    def accept(self, request_id, question):
        for entry in self.entries:
            if entry['status'] == 'generating': entry['status'] = 'superseded'
        self.entries.append(dict(id=request_id, question=question, answer='', status='generating'))
        self.entries[:] = self.entries[-self.limit:]
        if self.view_id is not None and not any(e['id'] == self.view_id for e in self.entries):
            self.view_id = self.entries[0]['id']

    def append(self, request_id, token):
        for entry in self.entries:
            if entry['id'] == request_id and entry['status'] == 'generating':
                entry['answer'] = (entry['answer'] + token)[:32000]

    def finish(self, request_id, status='complete'):
        for entry in self.entries:
            if entry['id'] == request_id: entry['status'] = status

    @property
    def latest_complete(self):
        return next((e for e in reversed(self.entries) if e['status'] == 'complete'), None)

    @property
    def selected(self):
        return next((e for e in self.entries if e['id'] == self.view_id), self.entries[-1] if self.entries else None)

    def navigate(self, direction):
        if not self.entries: return
        index = self.entries.index(self.selected)
        if direction == 'current': self.view_id = None
        elif direction == 'previous': self.view_id = self.entries[max(0, index-1)]['id']
        elif direction == 'next':
            index = min(len(self.entries)-1, index+1)
            self.view_id = None if index == len(self.entries)-1 else self.entries[index]['id']

    def state(self):
        index = self.entries.index(self.selected) if self.entries else -1
        count = len(self.entries)
        return dict(position=index+1, count=count, newer=count-index-1,
                    previous=index > 0, next=index < count-1,
                    label=f'{index+1}/{count}' + (f' · {count-index-1} newer' if index < count-1 else ''))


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

    def clear(self, *names):
        with self._lock:
            for name in names: self._values.pop(name, None)

    def snapshot(self):
        with self._lock:
            return dict(self._values)

