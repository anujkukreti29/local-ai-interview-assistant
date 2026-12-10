import json
import unittest
from unittest.mock import MagicMock, patch

from ollama_client import OllamaClient, OllamaError
from prompting import build_messages
from session_state import StageTimings
from audio_capture import AudioStreamCapture, CaptureSettings
import numpy as np


class RelevanceTests(unittest.TestCase):
    def setUp(self):
        self.context = {'projects': 'PROJECT: Alpha\nBuilt a search engine. Challenge: indexing.\n\n'
                        'PROJECT: Beta\nBuilt a calendar. Challenge: time zones.'}
        self.history = [{'question': 'Tell me about your Alpha project', 'answer': 'I built search.',
                         'category': 'project', 'retrieval_question': 'Tell me about your Alpha project'}]

    def test_named_project_change_does_not_inherit_old_project(self):
        messages, category = build_messages(self.context, 'What about your Beta project?', self.history)
        self.assertEqual(category, 'project')
        self.assertIn('time zones', messages[-1]['content'])
        self.assertNotIn('indexing', messages[-1]['content'])
        self.assertEqual(len(messages), 2)

    def test_pronoun_followup_keeps_anchor(self):
        for question in ('What was the biggest challenge?', 'How did you implement it?'):
            messages, category = build_messages(self.context, question, self.history)
            self.assertEqual(category, 'project')
            self.assertIn('indexing', messages[-1]['content'])
            self.assertNotIn('time zones', messages[-1]['content'])

    def test_explicit_technical_subject_resets_personal_context(self):
        for question in ('And what is Python?', 'How does a database store those records?',
                         'What about Python lists?'):
            messages, category = build_messages(self.context, question, self.history)
            self.assertEqual(category, 'technical')
            self.assertNotIn('PROJECT:', messages[-1]['content'])
            self.assertEqual(len(messages), 2)

    def test_profile_status_is_not_hardcoded(self):
        messages, _ = build_messages({'profile': 'NAME: Example\nEDUCATION: Graduated in 2020'}, 'Tell me about your education')
        self.assertNotIn('2027', messages[-1]['content'])
        self.assertIn('2020', messages[-1]['content'])


class StreamMetricsTests(unittest.TestCase):
    def test_server_metrics_and_incomplete_stream(self):
        client = OllamaClient('test')
        response = MagicMock()
        response.__enter__.return_value = response
        packets = [{'message': {'content': 'Complete.'}}, {'done': True, 'done_reason': 'stop',
                    'load_duration': 500000000, 'prompt_eval_duration': 250000000,
                    'eval_duration': 1000000000}]
        response.iter_lines.return_value = [json.dumps(p).encode() for p in packets]
        with patch('ollama_client.requests.post', return_value=response):
            answer, metrics = client.chat_stream([], lambda _: None)
            self.assertEqual(metrics['prompt_seconds'], .25)
            self.assertEqual(metrics['load_seconds'], .5)
            self.assertEqual(metrics['decode_seconds'], 1.)
            self.assertEqual(answer, 'Complete.')
            response.iter_lines.return_value = [json.dumps(packets[0]).encode()]
            with self.assertRaisesRegex(OllamaError, 'stopped early'):
                client.chat_stream([], lambda _: None)

    def test_metrics_keep_only_valid_durations(self):
        timings = StageTimings()
        timings.record(stt=.2, question='private', invalid=float('nan'), negative=-1)
        self.assertEqual(timings.snapshot(), {'stt': .2})

    def test_warmup_does_not_overlap_active_answer(self):
        client = OllamaClient('test')
        client._request_lock.acquire()
        try:
            with patch('ollama_client.requests.post') as post:
                client.warmup()
                post.assert_not_called()
        finally:
            client._request_lock.release()

    def test_capture_silence_metrics_and_final_audio(self):
        recorded, metrics = [], []
        settings = CaptureSettings(end_silence_seconds=.3, partial_interval_seconds=50,
                                   min_utterance_seconds=.1)
        capture = AudioStreamCapture(settings, lambda *args: (recorded.append(args), capture._stop.set()),
                                     on_metrics=metrics.append)
        clock = [0.]
        frames = iter([np.ones(1600, dtype=np.float32) * .1] * 2 + [np.zeros(1600)] * 3)
        recorder = MagicMock()
        def record(**kwargs):
            clock[0] += .1
            return next(frames)
        recorder.record.side_effect = record
        source = MagicMock()
        source.recorder.return_value.__enter__.return_value = recorder
        with patch.object(capture, '_get_source', return_value=source), \
                patch('audio_capture.time.perf_counter', side_effect=lambda: clock[0]):
            capture._run()
        self.assertEqual(len(recorded), 1)
        self.assertTrue(recorded[0][1])
        self.assertAlmostEqual(metrics[0]['speech_end'], .3)
        self.assertAlmostEqual(metrics[0]['capture'], .4)


if __name__ == '__main__':
    unittest.main()
