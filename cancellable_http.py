"""One synchronous HTTP request; cancellation closes its socket, never detaches inference."""
import http.client
import json
import socket
import threading
from urllib.parse import urlsplit


class StreamResponse:
    def __init__(self, url, payload, cancel, timeout):
        self.url, self.payload, self.cancel, self.timeout = url, payload, cancel, timeout
        self.done = threading.Event()
        self.connection = None

    def __enter__(self):
        parsed = urlsplit(self.url)
        if parsed.scheme != 'http':
            raise ValueError('Local inference requires an HTTP endpoint')
        self.connection = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=5)
        try:
            self.connection.connect()
            self.sock = self.connection.sock
            self.sock.settimeout(self.timeout)
        except BaseException:
            self.connection.close()
            raise
        def watch():
            while not self.done.wait(.05):
                if self.cancel():
                    try:
                        self.sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    return
        self.watcher = threading.Thread(target=watch, daemon=True)
        self.watcher.start()
        try:
            body = json.dumps(self.payload, ensure_ascii=False).encode('utf-8')
            self.connection.request('POST', parsed.path or '/', body, {'Content-Type': 'application/json; charset=utf-8'})
            self.response = self.connection.getresponse()
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def raise_for_status(self):
        if self.response.status >= 400:
            detail = self.response.read(8192).decode('utf-8', errors='replace')
            raise RuntimeError(f'Local model HTTP {self.response.status} {self.response.reason}: {detail}')

    def iter_lines(self, chunk_size=1):
        while True:
            line = self.response.readline()
            if not line:
                break
            yield line

    def __exit__(self, *args):
        self.done.set()
        if hasattr(self, 'response'):
            self.response.close()
        if self.connection:
            self.connection.close()
        if hasattr(self, 'watcher'):
            self.watcher.join(timeout=.2)
