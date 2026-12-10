"""State/configuration regressions; real Tk widgets, mocked backend workers."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from app import load_configuration
from prompting import build_messages
from question_processing import normalize_phrase
import test_overlay


class ConfigurationTests(unittest.TestCase):
    def read(self, value, raw=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.json'
            path.write_text(value if raw else json.dumps(value), encoding='utf-8')
            return load_configuration(path)

    def test_existing_and_minimal_config(self):
        self.assertTrue(load_configuration(Path('config.json'))['ollama_model'])
        self.assertEqual(self.read({'ollama_model': 'installed'})['ollama_model'], 'installed')
        self.assertEqual(self.read({'ollama_model': 'installed', 'num_ctx': '3072'})['num_ctx'], 3072)

    def test_invalid_json_and_shape_have_actionable_errors(self):
        for value in ('{bad', '[]', '{}', '{"ollama_model": 42}'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'config.json'):
                self.read(value, raw=True)

    def test_invalid_numeric_and_boolean_settings(self):
        for key, value in (('sample_rate', 0), ('chunk_ms', True), ('temperature', float('nan')),
                           ('max_answer_tokens', 2.5), ('num_ctx', None),
                           ('enable_live_preview', 'false'), ('history_turns', -1)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                self.read({'ollama_model': 'installed', key: value})

    def test_utterance_bounds(self):
        with self.assertRaisesRegex(ValueError, 'must not exceed'):
            self.read({'ollama_model': 'installed', 'min_utterance_seconds': 5,
                       'max_utterance_seconds': 2})


class StateTests(unittest.TestCase):
    setUp = test_overlay.AppIntegrationTests.setUp
    tearDown = test_overlay.AppIntegrationTests.tearDown
    drain = test_overlay.AppIntegrationTests.drain

    def test_ready_event_cannot_hide_busy_workers(self):
        app = self.app
        for flag, expected in ((app._services_loading, 'Getting ready'),
                               (app._transcribing, 'Transcribing'),
                               (app.answer_in_progress, 'Generating')):
            flag.set()
            app.events.put(('status', 'Ready'))
            self.drain()
            self.assertEqual(app._overlay_status_text(), expected)
            flag.clear()

    def test_reload_discards_pending_and_inflight_audio(self):
        app = self.app
        old_epoch, old_manual = app.audio_reset_epoch, app.manual_question_epoch
        app.pending_segments = ['obsolete question']
        app._handle_audio(np.zeros(1600), True, (app.capture_session, 1))
        app.events.put(('accept_question', (old_epoch, old_manual, 'obsolete question')))
        app.reload_context()
        self.drain()
        self.assertEqual(app.pending_segments, [])
        self.assertTrue(app.audio_queue.empty())
        self.assertTrue(app.question_queue.empty())
        self.assertGreater(app.audio_reset_epoch, old_epoch)

    def test_acknowledgement_does_not_claim_audio_is_listening(self):
        self.app._answer_text = 'Existing answer'
        self.app.question.insert('1.0', 'Thanks')
        self.app.answer_typed_question()
        self.assertEqual(self.app._overlay_status_text(), 'Answer ready')

    def test_reload_failure_preserves_current_context(self):
        app = self.app
        original = app.context_data
        with patch('app.load_context', side_effect=PermissionError('denied')):
            app.reload_context()
        self.assertIs(app.context_data, original)
        self.assertIn("Couldn't read", app.status.get())
        self.assertEqual(app.last_error, 'denied')

    def test_audio_backlog_is_bounded_and_reports_lost_final(self):
        app = self.app
        for index in range(10):
            app._handle_audio(np.zeros(1600), True, (app.capture_session, index))
        self.assertEqual(app.audio_queue.qsize(), 8)
        self.drain()
        self.assertIn('question was missed', app.status.get())
        app.clear_all()
        self.assertTrue(app.audio_queue.empty())
        self.assertEqual(app.audio_queue.unfinished_tasks, 0)

    def test_full_preview_queue_releases_deduplication_key(self):
        app = self.app
        for index in range(9):
            app._handle_audio(np.zeros(1600), False, (app.capture_session, index))
        self.assertNotIn((app.capture_session, 8), app._preview_queued)
        app.clear_all()
        self.assertEqual(app._preview_queued, set())

    def test_cplusplus_and_csharp_are_distinct_questions(self):
        questions = ['What is C?', 'What is C++?', 'What is C#?']
        self.assertEqual(len({normalize_phrase(q) for q in questions}), 3)
        for question in questions:
            previous = self.app.requests.current
            self.app._enqueue_question(question)
            self.assertGreater(self.app.requests.current, previous)
        self.assertEqual(self.app.question_queue.qsize(), 1)
        self.assertEqual(self.app.question_queue.get_nowait()[1], questions[-1])

    def test_technical_language_followup_does_not_reuse_project(self):
        history = [{'question': 'Tell me about your project', 'category': 'project',
                    'answer': 'Project detail', 'retrieval_question': 'Tell me about your project'}]
        for language in ('C++', 'C#'):
            messages, category = build_messages({'projects': 'Unrelated private project'},
                                                 f'What is {language}?', history)
            self.assertEqual(category, 'technical')
            self.assertNotIn('Unrelated private project', messages[0]['content'])

    def test_answer_error_is_short_and_details_stay_in_memory(self):
        app = self.app
        request = app.requests.advance()
        app.events.put(('answer_error', (request, 'synthetic technical detail')))
        self.drain()
        self.assertEqual(app._overlay_status_text(), 'Answer issue')
        self.assertIn('Practice review', app.status.get())
        self.assertNotIn('synthetic', app.status.get())
        self.assertEqual(app.last_error, 'synthetic technical detail')


if __name__ == '__main__':
    unittest.main()
