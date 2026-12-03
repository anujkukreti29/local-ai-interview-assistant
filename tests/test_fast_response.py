"""Offline regression checks for fast introductions and interruption filtering."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from prompting import build_messages, load_context
from question_processing import (
    clean_interviewer_text, is_meta_only, prepared_introduction,
)

CTX = load_context(ROOT / "context")


class InterviewInterruptionTests(unittest.TestCase):
    def test_interviewer_backchannels_do_not_trigger_new_answer(self):
        for phrase in (
            "Yeah, great, keep going", "Ya great keep going", "Okay, go ahead",
            "you can continue",
            "Yeah great keep going!", "Good, carry on", "Right, perfect, go on",
            "Yeah, nice job, thank you", "Great", "Hi", "Thanks",
        ):
            with self.subTest(phrase=phrase):
                self.assertTrue(is_meta_only(phrase))
                self.assertEqual(clean_interviewer_text(phrase), "")

    def test_genuine_new_questions_still_work(self):
        cases = {
            "Great, what is polymorphism?": "what is polymorphism?",
            "Yeah, tell me about your Mayabu project": "tell me about your Mayabu project",
            "Sure, how do Harbor verifiers work?": "how do Harbor verifiers work?",
        }
        for phrase, cleaned in cases.items():
            with self.subTest(phrase=phrase):
                self.assertFalse(is_meta_only(phrase))
                self.assertEqual(clean_interviewer_text(phrase), cleaned)

    def test_not_mistake_explicit_requests_for_backchannels(self):
        for phrase in (
            "Go ahead and explain polymorphism", "Can you continue explaining recursion?",
            "Keep going with the Python examples", "What do you mean by that?",
        ):
            with self.subTest(phrase=phrase):
                self.assertFalse(is_meta_only(phrase))
                self.assertNotEqual(clean_interviewer_text(phrase), "")


class FastIntroTests(unittest.TestCase):
    def test_intro_wording_correctly_classified(self):
        for phrase in (
            "Hi give me a brief intro", "Please give me a short introduction",
            "Tell me about yourself", "Briefly introduce yourself",
        ):
            with self.subTest(phrase=phrase):
                msgs, cat = build_messages(CTX, phrase)
                self.assertEqual(cat, "introduction")
                self.assertTrue(msgs)
                self.assertIsNotNone(prepared_introduction(phrase, CTX))

    def test_intro_uses_verified_student_facts(self):
        result = prepared_introduction("Hi, give me a brief intro", CTX)
        self.assertIn("Anuj Kukreti", result)
        self.assertIn("Computer Science and Design", result)
        self.assertIn("2027", result)
        self.assertIn("AI evaluation", result)
        self.assertNotIn("recent graduate", result)

    def test_missing_facts_disables_fast_path(self):
        self.assertIsNone(prepared_introduction("Tell me about yourself", {}))
        invalid = {"profile": "NAME: Test Person\nEDUCATION: Unknown"}
        self.assertIsNone(prepared_introduction("Give me a brief intro", invalid))

    def test_tailored_intro_keeps_model_generation(self):
        for phrase in (
            "Tell me about yourself and your most challenging project",
            "Give me a short intro specifically for this role",
            "Walk me through your resume",
            "Tell me about yourself in one minute",
        ):
            with self.subTest(phrase=phrase):
                self.assertIsNone(prepared_introduction(phrase, CTX))

    def test_unrelated_question_never_returns_intro(self):
        self.assertIsNone(prepared_introduction("What is Python?", CTX))


if __name__ == "__main__":
    unittest.main()
