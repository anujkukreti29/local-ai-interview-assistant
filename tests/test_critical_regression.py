import unittest
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
import test_overlay
from prompting import build_messages
from ollama_client import OllamaClient, OllamaError
from audio_capture import AudioStreamCapture, CaptureSettings
import numpy as np


class DiagnosticDeliveryTests(unittest.TestCase):
    setUp = test_overlay.AppIntegrationTests.setUp
    tearDown = test_overlay.AppIntegrationTests.tearDown
    drain = test_overlay.AppIntegrationTests.drain

    def test_real_diagnostics_do_not_stop_token_delivery(self):
        app = self.app
        app.practice_enabled = True
        diagnostics = {}
        messages, category = build_messages({}, 'What is Python?', diagnostics=diagnostics)
        ident = app.requests.current
        app.events.put(('practice_request', (ident, 'What is Python?', str(messages), category, diagnostics)))
        app.events.put(('answer_token', (ident, 'Python is a programming language.')))
        self.drain()
        self.assertIn('Python is', app.answer.get('1.0', 'end'))
        self.assertEqual(app.practice_data['category'], category)
        self.assertEqual(app.last_error, '')

    def test_bad_event_does_not_kill_future_polling(self):
        app = self.app
        app.events.put(('practice_request', ()))
        with patch.object(app, 'after') as after:
            app._drain_events()
            after.assert_called()
        self.assertIn('ValueError', app.last_error)
        app.events.put(('answer_token', (app.requests.current, 'Recovered.')))
        self.drain()
        self.assertIn('Recovered.', app._answer_text)

    def test_new_review_request_clears_old_selection_validation(self):
        app = self.app
        app.practice_enabled = True
        app.practice_data.update(selection_valid=True, used_fact_ids=['F1'], missing_detail=True)
        ident = app.requests.current
        app.events.put(('practice_request', (ident, 'What is TCP?', 'prompt', 'technical', {'grounding_mode':'stream'})))
        self.drain()
        self.assertNotIn('used_fact_ids', app.practice_data)
        self.assertNotIn('selection_valid', app.practice_data)
        app.events.put(('practice_validation', (ident, [], {'selection_valid':False})))
        self.drain()
        self.assertFalse(app.practice_data['selection_valid'])

    def test_non_network_error_has_correct_status(self):
        app = self.app
        app.events.put(('error', 'RuntimeError: synthetic transcription failure'))
        self.drain()
        self.assertEqual(app._activity_status_text(), 'Transcription issue')
        self.assertIn('RuntimeError', app.last_error)

    def test_audio_gap_invalidates_pending_fragments(self):
        app = self.app
        app.pending_segments = ['potentially damaged speech']
        before = app.audio_reset_epoch
        app.events.put(('audio_gap', app.capture_session))
        self.drain()
        self.assertGreater(app.audio_reset_epoch, before)
        self.assertFalse(app.pending_segments)

    def test_clear_allows_the_same_spoken_question_again(self):
        app = self.app
        question = 'What is a process?'
        app._enqueue_question(question)
        app.clear_all()
        before = app.requests.current
        app.events.put(('accept_question', (app.audio_reset_epoch, app.manual_question_epoch, question)))
        self.drain()
        self.assertGreater(app.requests.current, before)


class TransportTests(unittest.TestCase):
    def test_readiness_failure_retains_actual_exception(self):
        import requests
        client = OllamaClient('test')
        with patch('ollama_client.requests.get', side_effect=requests.ConnectionError('connection refused')):
            self.assertFalse(client.is_available())
        self.assertIn('ConnectionError: connection refused', client.last_availability_error)

    def test_utf8_chunked_stream_and_http_error_details(self):
        received = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_POST(self):
                raw = self.rfile.read(int(self.headers['Content-Length']))
                received.append(json.loads(raw.decode('utf-8')))
                if len(received) == 2:
                    body = b'{"error":"model unavailable for this test"}'
                    self.send_response(404)
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(200)
                self.send_header('Transfer-Encoding', 'chunked')
                self.end_headers()
                body = (json.dumps({'message': {'content': 'Résumé — café.'}}, ensure_ascii=False) + '\n{"done":true}\n').encode()
                # Deliberately split UTF-8 and JSON lines across HTTP chunks.
                for part in (body[:4], body[4:31], body[31:]):
                    self.wfile.write(f'{len(part):x}\r\n'.encode() + part + b'\r\n')
                self.wfile.write(b'0\r\n\r\n')
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            client = OllamaClient('test', base_url=f'http://127.0.0.1:{server.server_port}')
            messages = [{'role': 'user', 'content': 'Résumé — explain café data.'}]
            answer, _ = client.chat_stream(messages, lambda _: None, should_cancel=lambda: False)
            self.assertEqual(answer, 'Résumé — café.')
            self.assertEqual(received[0], client._payload(messages, True))
            with self.assertRaisesRegex(OllamaError, '404.*model unavailable'):
                client.chat_stream(messages, lambda _: None, should_cancel=lambda: False)
        finally:
            server.shutdown()
            server.server_close()
            worker.join(2)


class AudioIntegrityTests(unittest.TestCase):
    def test_native_gap_is_counted_and_damaged_utterance_is_withheld(self):
        finals, gaps = [], []
        class Recorder:
            _is_first_frame = False
            offset = 0
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def _capture_buffer(self): return None, 1600, 1 if self.offset == 2 else 0
            def record(self, numframes):
                self.offset += 1
                self._capture_buffer()
                return np.full(1600, .2 if self.offset < 3 else 0, dtype=np.float32)
        class Source:
            def recorder(self, **kwargs):
                self.settings = kwargs
                return Recorder()
        source = Source()
        capture = AudioStreamCapture(CaptureSettings(end_silence_seconds=.1, partial_interval_seconds=50),
            lambda audio, final, uid: (finals.append(audio), capture._stop.set()),
            on_discontinuity=lambda: gaps.append(True))
        with patch.object(capture, '_get_source', return_value=source):
            capture._run()
        self.assertEqual(source.settings['blocksize'], 8000)
        self.assertEqual(capture.metrics['audio_discontinuities'], 1)
        self.assertEqual(capture.metrics['audio_damaged_utterances'], 1)
        self.assertEqual(len(finals[0]), 0)
        self.assertEqual(len(gaps), 1)


if __name__ == '__main__':
    unittest.main()
