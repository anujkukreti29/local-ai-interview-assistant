"""Optional Qt presentation process. No models, sockets or content on disk."""
import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path


class OverlayBridge:
    def __init__(self):
        self.process = None
        self.events = queue.Queue()
        self.outgoing = None
        self.last = None
        self.threads = []

    def start(self):
        if self.process and self.process.poll() is None:
            return
        self.close()
        self.last = None
        outgoing = self.outgoing = queue.Queue(maxsize=1)
        process = self.process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name('overlay_window.py'))],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding='utf-8', bufsize=1,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )

        def write():
            try:
                while True:
                    item = outgoing.get()
                    if item is None:
                        return
                    process.stdin.write(json.dumps(item) + '\n')
                    process.stdin.flush()
            except (OSError, ValueError) as exc:
                self.events.put((process, {'error': f'Overlay IPC write failed: {exc}',
                                           'exited': True}))

        def read():
            try:
                with process.stdout:
                    for line in process.stdout:
                        self.events.put((process, json.loads(line)))
            except (OSError, ValueError) as exc:
                self.events.put((process, {'error': f'Overlay IPC: {exc}'}))
            finally:
                self.events.put((process, {'exited': True}))

        def errors():
            with process.stderr:
                for line in process.stderr:
                    self.events.put((process, {'error': line.strip()}))

        self.threads = []
        for target in (write, read, errors):
            thread = threading.Thread(target=target, daemon=True)
            thread.start()
            self.threads.append(thread)

    def publish(self, state):
        if not self.process or self.process.poll() is not None or state == self.last:
            return
        self.last = state
        self._replace(dict(state, published_at=time.perf_counter()))

    def _replace(self, item):
        try:
            self.outgoing.get_nowait()
        except queue.Empty:
            pass
        self.outgoing.put_nowait(item)

    def poll(self):
        result = []
        while True:
            try:
                process, event = self.events.get_nowait()
                if process is self.process:
                    result.append(event)
            except queue.Empty:
                return result

    def close(self):
        process, self.process = self.process, None
        if not process:
            return
        self._replace(None)
        # Closing stdin signals EOF; do it outside Tk, as a pipe writer may block.
        def stop():
            try:
                process.stdin.close()
            except (OSError, ValueError):
                pass
        closer = threading.Thread(target=stop, daemon=True)
        closer.start()
        try:
            process.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=2)
        closer.join(timeout=.2)
        for thread in self.threads:
            thread.join(timeout=.2)
        self.threads = []


DEFAULTS = dict(auto_start=True, enabled=False, opacity=0.88, width=820, height=540,
                x=80, y=80, font_size=16, always_on_top=True, capture_privacy=True,
                show_question=True, compact_mode=False)


def preferences(values):
    """Whitelist harmless settings; never serialize interview content."""
    result = dict(DEFAULTS)
    if not isinstance(values, dict):
        return result
    for key in ('auto_start', 'enabled', 'always_on_top', 'show_question', 'compact_mode'):
        if isinstance(values.get(key), bool):
            result[key] = values[key]
    for key, low, high in (('opacity', .35, 1), ('width', 360, 2400),
                           ('height', 220, 1600), ('font_size', 11, 32),
                           ('x', -30000, 30000), ('y', -30000, 30000)):
        try:
            value = float(values.get(key, result[key]))
            if not low <= value <= high:
                continue
            result[key] = value if key == 'opacity' else int(value)
        except (ValueError, TypeError, OverflowError):
            pass
    return result
