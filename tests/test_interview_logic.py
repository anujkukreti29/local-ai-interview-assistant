"""Fast offline regression tests; no GUI, audio device, model or network needed."""
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from question_processing import (
    clean_interviewer_text, looks_incomplete, merge_segments,
)
from prompting import build_messages, classify_question, is_followup_question, load_context
from session_state import RequestEpoch
from ollama_client import OllamaClient, OllamaError

CTX = load_context(ROOT / "context")


class QuestionProcessingTests(unittest.TestCase):
    def test_filler_is_ignored(self):
        for text in ("Sure", "Okay!", "Got it", "Did you hear me?", "Thanks"):
            with self.subTest(text=text):
                self.assertEqual(clean_interviewer_text(text), "")

    def test_filler_with_real_question(self):
        self.assertEqual(clean_interviewer_text("Okay, what is Python?"), "what is Python?")
        self.assertEqual(clean_interviewer_text("Can you hear me? Explain polymorphism."), "Explain polymorphism.")

    def test_question_is_not_thrown_away_after_meta(self):
        self.assertEqual(clean_interviewer_text("Did you hear me? How do verifiers work?"),
                         "How do verifiers work?")

    def test_question_completeness(self):
        self.assertTrue(looks_incomplete("Tell me about"))
        self.assertTrue(looks_incomplete("How would you"))
        self.assertFalse(looks_incomplete("What is polymorphism?"))

    def test_merge_duplicate_chunks(self):
        self.assertEqual(merge_segments(["What is polymorphism"], "What is polymorphism"),
                         ["What is polymorphism"])
        self.assertEqual(merge_segments(["Can you explain how"], "explain how stacks work?"),
                         ["Can you explain how", "stacks work?"])


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.ctx = {'profile': 'NAME: Sample Candidate\nEDUCATION: Physics, graduating in 2028',
                    'projects': 'PROJECT: Lantern\nTools: Python\nChallenge: Broken sensors\n\nPROJECT: Quartz\nTools: SQL\nChallenge: Slow joins',
                    'internships': 'INTERNSHIP: Cedar Labs\nTools: Docker\nWork: Built test environments'}

    def test_education_uses_facts(self):
        messages, category = build_messages(self.ctx, 'Tell me about your education')
        self.assertEqual(category, 'profile')
        self.assertIn('2028', messages[-1]['content'])

    def test_personal_work_is_not_theory(self):
        messages, category = build_messages(self.ctx, 'How did you use Docker at Cedar Labs?')
        self.assertEqual(category, 'internship')
        self.assertIn('Built test environments', messages[-1]['content'])
        messages, category = build_messages(self.ctx, 'What is Docker?')
        self.assertEqual(category, 'technical')
        self.assertNotIn('Built test environments', messages[-1]['content'])

    def test_hypothetical_is_not_past_experience(self):
        messages, category = build_messages(self.ctx, 'How would you use Docker?')
        self.assertEqual(category, 'hypothetical')
        self.assertNotIn('Built test environments', messages[-1]['content'])

    def test_named_project(self):
        messages, category = build_messages(self.ctx, 'Tell me about Lantern')
        self.assertEqual(category, 'project')
        self.assertIn('Broken sensors', messages[-1]['content'])
        self.assertNotIn('Slow joins', messages[-1]['content'])

    def test_followup_during_streaming(self):
        history = [dict(question='Tell me about Lantern', category='project', answer='', active_entity='Lantern')]
        messages, category = build_messages(self.ctx, 'How did you handle it?', history)
        self.assertEqual(category, 'project')
        self.assertIn('Broken sensors', messages[-1]['content'])

    def test_new_technical_topic(self):
        history = [dict(question='Tell me about Lantern', category='project', answer='', active_entity='Lantern')]
        messages, category = build_messages(self.ctx, 'What is polymorphism?', history)
        self.assertEqual(category, 'technical')
        self.assertNotIn('Lantern', messages[-1]['content'])

    def test_missing_company_stays_missing(self):
        import json
        messages, category = build_messages({}, 'Why this company?')
        self.assertEqual(category, 'company')
        self.assertEqual(json.loads(messages[-1]['content'])['candidate_facts'], [])

    def test_unknown_project_not_substituted(self):
        import json
        messages, _ = build_messages(self.ctx, 'Tell me about the weather app project you built')
        self.assertEqual(json.loads(messages[-1]['content'])['candidate_facts'], [])

    def test_unrelated_subject_is_not_reference(self):
        self.assertFalse(is_followup_question('How does inheritance work?'))


class RequestEpochTests(unittest.TestCase):
    def test_old_request_invalid_after_new_question(self):
        r = RequestEpoch()
        first = r.advance()
        self.assertTrue(r.is_current(first))
        second = r.advance()
        self.assertFalse(r.is_current(first))
        self.assertTrue(r.is_current(second))

    def test_clear_invalidate(self):
        r = RequestEpoch()
        old = r.advance()
        r.advance()
        self.assertFalse(r.is_current(old))


class OllamaStreamTests(unittest.TestCase):
    def test_cancel_before_network(self):
        c = OllamaClient("fake-model")
        with patch("ollama_client.requests.post") as post:
            answer, metrics = c.chat_stream([], lambda _token: None, should_cancel=lambda: True)
            self.assertEqual(answer, "")
            post.assert_not_called()

    def test_streaming_and_expanded_token_limit(self):
        c = OllamaClient("fake-model", max_tokens=100)
        response = MagicMock()
        response.__enter__.return_value = response
        response.iter_lines.return_value = [
            b'{"message":{"content":"Hello "}}',
            b'{"message":{"content":"world."},"done":true}',
        ]
        tokens = []
        with patch("ollama_client.requests.post", return_value=response) as post:
            answer, metrics = c.chat_stream([], tokens.append, max_tokens=300)
            self.assertGreaterEqual(metrics["first_sentence_seconds"], metrics["first_token_seconds"])
            self.assertLessEqual(metrics["first_sentence_seconds"], metrics["generation_seconds"])
            self.assertEqual(answer, "Hello world.")
            self.assertEqual(tokens, ["Hello ", "world."])
            self.assertEqual(post.call_args.kwargs["json"]["options"]["num_predict"], 300)

    def test_server_error_is_reported(self):
        c = OllamaClient("fake-model")
        response = MagicMock()
        response.__enter__.return_value = response
        response.iter_lines.return_value = [b'{"error":"model not found"}']
        with patch("ollama_client.requests.post", return_value=response):
            with self.assertRaises(OllamaError):
                c.chat_stream([], lambda _token: None)


if __name__ == "__main__":
    unittest.main()
