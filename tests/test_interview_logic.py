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
    def test_actual_student_context(self):
        msg, category = build_messages(CTX, "Tell me about your education")
        self.assertEqual(category, "profile")
        self.assertIn("2027", msg[0]["content"])
        self.assertNotIn("PERSONAL PROJECTS", msg[0]["content"])

    def test_terminal_bench_context(self):
        msgs, cat = build_messages(CTX, "Tell me about your Terminal-Bench work")
        self.assertEqual(cat, "benchmark")
        self.assertIn("Harbor", msgs[0]["content"])
        self.assertNotIn("Movie Recommendation", msgs[0]["content"])

    def test_debug_evaluation_context(self):
        msgs, cat = build_messages(CTX, "How would you debug an AI evaluation environment?")
        self.assertEqual(cat, "benchmark")
        self.assertIn("EVALUATION / BENCHMARK EXPERIENCE", msgs[0]["content"])

    def test_ai_interest_context(self):
        _, cat = build_messages(CTX, "Why are you interested in AI evaluation?")
        self.assertEqual(cat, "benchmark")

    def test_role_in_ai_is_not_role_fit_project(self):
        _, cat = build_messages(CTX, "What was your role in AI evaluation?")
        self.assertEqual(cat, "benchmark")

    def test_project_name(self):
        msgs, cat = build_messages(CTX, "Tell me about Mayabu")
        self.assertEqual(cat, "project")
        self.assertIn("Product Matching", msgs[0]["content"])
        self.assertNotIn("HANDSHAKE AI", msgs[0]["content"].upper())

    def test_projects_do_not_become_academic(self):
        msgs, cat = build_messages(CTX, "Tell me about your college project")
        self.assertEqual(cat, "project")
        self.assertIn("No verified matching project facts", msgs[0]["content"])
        self.assertNotIn("PROJECT: Mayabu", msgs[0]["content"])

    def test_internship_separate(self):
        msgs, cat = build_messages(CTX, "Tell me about your internship")
        self.assertEqual(cat, "internship")
        self.assertIn("Caudal AI", msgs[0]["content"])
        self.assertNotIn("PROJECT: Mayabu", msgs[0]["content"])

    def test_project_followup_anchor(self):
        h = [{"question": "Tell me about Mayabu", "answer": "It matches products.",
              "category": "project", "retrieval_question": "Tell me about Mayabu"}]
        msgs, cat = build_messages(CTX, "What was the most difficult part?", h)
        self.assertEqual(cat, "project")
        self.assertIn("Different retailers use different naming", msgs[0]["content"])
        self.assertEqual(msgs[-1]["content"], "What was the most difficult part?")

    def test_followup_while_previous_answer_streams(self):
        h = [{"question": "Tell me about Mayabu", "answer": "", "category": "project"}]
        msgs, cat = build_messages(CTX, "How did you handle it?", h)
        self.assertEqual(cat, "project")
        self.assertIn("PROJECT CONTEXT", msgs[0]["content"])
        self.assertEqual(len(msgs), 2)  # no empty/unfinished prior assistant message

    def test_new_technical_topic_resets_context(self):
        h = [{"question": "Tell me about Mayabu", "answer": "It matches products.",
              "category": "project"}]
        msgs, cat = build_messages(CTX, "What is polymorphism?", h)
        self.assertEqual(cat, "technical")
        self.assertEqual(len(msgs), 2)
        self.assertNotIn("Mayabu", msgs[0]["content"])

    def test_coding_question(self):
        _, cat = build_messages(CTX, "Explain a stack and its time complexity")
        self.assertEqual(cat, "coding")

    def test_unknown_company_is_not_factual_context(self):
        self.assertEqual(CTX["company"], "")
        self.assertEqual(CTX["job"], "")

    def test_unmatched_specific_project_not_first(self):
        m, cat = build_messages(CTX, "Tell me about the weather app project you built")
        self.assertEqual(cat, "project")
        self.assertNotIn("PROJECT: Mayabu", m[0]["content"])

    def test_coding_question_is_not_fake_followup(self):
        h = [{"question": "Tell me about Mayabu", "answer": "A project.",
              "category": "project"}]
        self.assertEqual(classify_question("Why would you use a stack?", CTX, h), "coding")

    def test_unrelated_subject_does_not_use_history(self):
        self.assertFalse(is_followup_question("How does inheritance work?"))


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
            answer, _ = c.chat_stream([], tokens.append, max_tokens=300)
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
