"""Regressions found by the fixed evaluation set and synthetic session."""
import threading
import unittest
from unittest.mock import patch

import test_overlay
from question_processing import looks_incomplete


class CompletionTests(unittest.TestCase):
    def test_benchmark_theory_and_personal_grounding(self):
        from prompting import build_messages
        context = {'internships': 'INTERNSHIP: Example firm. Reviewed verifier design.'}
        messages, category = build_messages(context, 'What is an environment failure versus an agent failure?')
        self.assertEqual(category, 'technical')
        self.assertNotIn('Example firm', messages[-1]['content'])
        messages, _ = build_messages(context, 'Tell me about your verifier work')
        self.assertIn('Example firm', messages[-1]['content'])

    def test_speech_intents(self):
        from question_processing import speech_intent
        groups = {
            'question': ['Explain polymorphism.', 'Tell me about your project.',
                         'What was your biggest challenge?', 'How would you debug a failed evaluation task?',
                         'Can you explain database indexing?', 'Great, explain your project.',
                         'Okay, what was the hardest part?', 'Can you explain that again?',
                         'What would you improve?', 'And how do Python tuples work?',
                         'Write code to find an element with binary search.'],
            'checkin': ['Are you there?', 'Are you writing?', 'Can you hear me?',
                        'Can you see my screen?', 'Are you ready?', 'Are you following?'],
            'acknowledgement': ['Okay, great.', 'Yeah, continue.', 'Take your time.',
                                'All right.', 'One second.', 'Just checking.'],
            'background': ['The room is quiet.', 'I am opening the window.'],
            'incomplete': ['Explain the difference between'],
        }
        for expected, phrases in groups.items():
            for phrase in phrases:
                with self.subTest(phrase=phrase):
                    self.assertEqual(speech_intent(phrase), expected)

    def test_warmup_primes_instructions_without_changing_model_options(self):
        from ollama_client import OllamaClient
        with patch('ollama_client.requests.post') as post:
            OllamaClient('existing-model').warmup('Shared instructions')
        payload=post.call_args.kwargs['json']
        self.assertEqual(payload['messages'][0],dict(role='system',content='Shared instructions'))
        self.assertEqual(payload['model'],'existing-model')
        self.assertEqual(payload['keep_alive'],'60m')
        self.assertEqual(payload['options']['num_predict'],3)

    def test_conversational_education_uses_profile(self):
        from prompting import build_messages
        messages, category = build_messages({'profile': 'EDUCATION: Example College, graduating in 2027'},
                                            'Which college are you studying in?')
        self.assertEqual(category, 'profile')
        self.assertIn('2027', messages[-1]['content'])

    def test_project_stack_choice_retains_project_context(self):
        from prompting import build_messages
        history = [dict(question='Tell me about your Alpha project', category='project', answer='Previous answer.',
                        retrieval_question='Tell me about your Alpha project')]
        messages, category = build_messages({'projects': 'PROJECT: Alpha\nTech: Python'},
                                            'Why did you choose that stack?', history)
        self.assertEqual(category,'project')
        self.assertIn('Tech: Python',messages[-1]['content'])

    def test_subjectless_questions_stay_incomplete_despite_punctuation(self):
        for text in ('What is?', 'Tell me about?', 'Can you explain the difference between?',
                     'Tell me about your project and'):
            with self.subTest(text=text): self.assertTrue(looks_incomplete(text))

    def test_short_complete_requests_and_followups(self):
        for text in ('Explain polymorphism.', 'Define encapsulation.', 'Why?', 'How?', 'What is SQL?',
                     'Briefly introduce yourself.', 'Which year are you in?'):
            with self.subTest(text=text): self.assertFalse(looks_incomplete(text))


class WorkerTests(unittest.TestCase):
    setUp = test_overlay.AppIntegrationTests.setUp
    tearDown = test_overlay.AppIntegrationTests.tearDown
    drain = test_overlay.AppIntegrationTests.drain

    def test_fragment_is_held_without_model_request_then_completed(self):
        app = self.app
        app.pending_segments=['Can you explain the difference between?']
        app._finalize_question(app.pending_version)
        self.drain()
        self.assertTrue(app.question_queue.empty())
        self.assertTrue(app.pending_segments)
        app._append_final_segment('a list and a tuple?')
        app._finalize_question(app.pending_version)
        self.drain()
        self.assertEqual(app.question_queue.qsize(),1)
        self.assertIn('a list and a tuple',app.question_queue.get_nowait()[1])

    def test_complete_imperative_has_same_grace_as_complete_question(self):
        self.app.pending_segments=['Explain polymorphism.']
        with patch('app.threading.Timer') as timer:
            self.app._schedule_question_finalize()
        self.assertEqual(timer.call_args.args[0],.2)

    def test_idle_workers_exit_after_close_flag(self):
        app = self.app
        workers=[threading.Thread(target=target) for target in (app._answer_worker,app._transcription_worker)]
        for worker in workers: worker.start()
        app._closed=True
        for worker in workers:
            worker.join(timeout=1)
            self.assertFalse(worker.is_alive())

    def test_acknowledgements_during_transcription_generation_and_freeze(self):
        app=self.app
        for phase in ('transcription','generation','frozen'):
            app._transcribing.set()
            app._enqueue_question('Explain polymorphism.')
            if phase=='frozen': app.set_answer_frozen(True)
            ident=app.requests.current
            held=len(app.deferred_questions)
            for phrase in ('Yeah, great.','Okay.','Keep going.','Go ahead.','Sure.',"That's good."):
                app._enqueue_question(phrase)
                self.assertEqual(app.requests.current,ident)
                self.assertEqual(len(app.deferred_questions),held)
            app.set_answer_frozen(False); app._transcribing.clear(); app.clear_all()

    def test_overload_notice_survives_following_status_events(self):
        app=self.app
        app.events.put(('audio_overload',app.capture_session))
        app.events.put(('status','Ready'))
        app.answer_in_progress.set()
        self.drain()
        self.assertIn('Generating',app._overlay_status_text())
        self.assertIn('Question missed',app._overlay_status_text())
        self.assertEqual(app.audio_dropped,1)
        app._audio_notice_until=0
        self.assertEqual(app._overlay_status_text(),'Generating')


if __name__=='__main__': unittest.main()
