"""Offline tests; native Qt checks run only when optional Qt is available."""
import importlib.util
from pathlib import Path
import sys
import time
import tempfile
import json
import unittest
from unittest.mock import patch

from overlay_bridge import OverlayBridge, preferences
from display_affinity import set_capture_privacy
from question_processing import clean_interviewer_text


class PreferenceTests(unittest.TestCase):
    def test_validate_and_whitelist(self):
        result = preferences(dict(answer='private', opacity=float('nan'), width=-10,
                                  font_size='18', capture_privacy='false'))
        self.assertNotIn('answer', result)
        self.assertEqual(result['opacity'], .88)
        self.assertEqual(result['width'], 820)
        self.assertEqual(result['font_size'], 18)
        self.assertTrue(result['capture_privacy'])

    def test_apostrophe_backchannels(self):
        for phrase in ("That's good", "That's great!", "Yeah, that's good, keep going",
                       'That\u2019s good'):
            self.assertEqual(clean_interviewer_text(phrase), '')
        self.assertEqual(clean_interviewer_text('Great, tell me about your project.'),
                         'tell me about your project.')

    def test_unsupported_platform(self):
        with patch('display_affinity.sys.platform', 'linux'):
            self.assertFalse(set_capture_privacy(0, True)[0])

    @unittest.skipUnless(sys.platform == 'win32', 'Windows only')
    def test_api_failure_is_reported_without_exception(self):
        with patch('display_affinity.ctypes.WinDLL', side_effect=OSError('API failed')):
            success, message = set_capture_privacy(123, True)
        self.assertFalse(success)
        self.assertIn('API failed', message)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows only')
    def test_invalid_hwnd_and_old_windows(self):
        self.assertFalse(set_capture_privacy(0, True)[0])
        with patch('display_affinity.sys.getwindowsversion') as version:
            version.return_value.build = 18363
            self.assertIn('2004', set_capture_privacy(0, True)[1])


class AppIntegrationTests(unittest.TestCase):
    def setUp(self):
        from app import InterviewAssistantApp
        # Construct real Tk widgets, but no audio/model/network worker starts.
        with patch('app.threading.Thread.start'):
            self.app = InterviewAssistantApp()
        self.app.withdraw()
        self.app.overlay.publish = lambda _: None

    def tearDown(self):
        # Cancel scheduled Tk callbacks before destroying each test root.
        for ident in self.app.tk.call('after', 'info'):
            self.app.after_cancel(ident)
        self.app._on_close()

    def drain(self):
        self.app._drain_events()

    def test_history_navigation_does_not_block_or_redirect_generation(self):
        app = self.app
        def accept(q, text):
            app._enqueue_question(q, confirmed=True)
            request = app.requests.current
            app.events.put(('answer_token', (request, text)))
            self.drain()
            return request
        first = accept('What is a stack?', 'First answer')
        second = accept('What is a queue?', 'Second prefix')
        app.navigate_answer('previous')
        self.assertEqual(app.answer.get('1.0','end-1c'), 'First answer')
        third = accept('What is a heap?', 'Third prefix')
        self.assertEqual(app.answer.get('1.0','end-1c'), 'First answer')
        self.assertEqual(app.question.get('1.0','end-1c'), 'What is a stack?')
        self.assertEqual(app.question_queue.qsize(), 1)
        self.assertEqual(app.answer_history.state()['newer'], 2)
        app.events.put(('answer_token', (second, ' stale')))
        app.events.put(('answer_token', (third, ' tail')))
        self.drain()
        app.navigate_answer('next')
        self.assertEqual(app.answer.get('1.0','end-1c'), 'Second prefix')
        app.navigate_answer('current')
        self.assertEqual(app.answer.get('1.0','end-1c'), 'Third prefix tail')
        self.assertEqual(app.requests.current, third)
        app.events.put(('answer_token', (third, ' live')))
        self.drain()
        self.assertEqual(app.answer.get('1.0','end-1c'), 'Third prefix tail live')
        app.clear_all()
        app.events.put(('answer_token', (third, ' stale')))
        self.drain()
        self.assertIsNone(app.answer_history.selected)
        self.assertEqual(app.answer.get('1.0','end-1c'), '')

    def test_accepted_project_state_exists_before_worker_starts(self):
        app = self.app
        app._enqueue_question('Tell me about Mayabu.', confirmed=True)
        app._enqueue_question('What was the biggest challenge?', confirmed=True)
        self.assertEqual(app.history[-1]['active_entity'], 'Mayabu')
        self.assertEqual(app.history[-1]['category'], 'project')

    def test_acknowledgements_preserve_active_request(self):
        app = self.app
        request = app.requests.advance()
        app.events.put(('answer_token', (request, 'Keep this answer')))
        self.drain()
        for phrase in ("That's good", 'Yeah, great, keep going', 'Okay', 'Go ahead'):
            app._enqueue_question(phrase)
        self.drain()
        self.assertTrue(app.requests.is_current(request))
        self.assertEqual(app._answer_text, 'Keep this answer')
        self.assertTrue(app.question_queue.empty())

    def test_freeze_buffers_stream_and_preserves_questions(self):
        app = self.app
        request = app.requests.advance()
        app.events.put(('answer_token', (request, 'First')))
        self.drain()
        app.set_answer_frozen(True)
        app.events.put(('answer_token', (request, ' complete')))
        app._enqueue_question('What was the biggest challenge?')
        app._enqueue_question('How did you solve it?')
        self.drain()
        self.assertEqual(app.answer.get('1.0', 'end-1c'), 'First')
        self.assertEqual(app._answer_text, 'First complete')
        self.assertTrue(app.requests.is_current(request))
        self.assertEqual(len(app.deferred_questions), 2)
        self.assertTrue(app.question_queue.empty())
        app.set_answer_frozen(False)
        self.assertEqual(app.question_queue.get_nowait()[1], 'What was the biggest challenge?')
        self.assertEqual(app.deferred_questions, ['How did you solve it?'])

    def test_stale_tokens_and_clear(self):
        app = self.app
        old = app.requests.advance()
        app._enqueue_question('What is Python?')
        new = app.question_queue.get_nowait()[0]
        app.events.put(('answer_token', (old, 'OLD')))
        app.events.put(('answer_token', (new, 'New')))
        app.events.put(('answer_token', (new, ' answer')))
        self.drain()
        self.assertEqual(app._answer_text, 'New answer')
        app.clear_all()
        app.events.put(('answer_token', (new, ' stale')))
        self.drain()
        self.assertEqual(app._answer_text, '')

    def test_finalized_audio_is_serialized_and_invalidated_by_clear(self):
        app = self.app
        app.pending_segments = ['What is Python?']
        app._finalize_question(app.pending_version)
        self.assertTrue(app.question_queue.empty())
        app.clear_all()
        self.drain()
        self.assertTrue(app.question_queue.empty())

    def test_actual_generation_callbacks_reach_display_and_history(self):
        app = self.app
        def stream(messages, on_token, on_first_token, **kwargs):
            on_first_token(.01)
            on_token('A stack ')
            on_token('is LIFO.')
            return 'A stack is LIFO.', dict(first_token_seconds=.01, generation_seconds=.02)
        with patch.object(app.ollama, 'chat_stream', side_effect=stream) as call:
            app._enqueue_question('What is a stack?')
            request, question, queued = app.question_queue.get_nowait()
            app._generate_answer(request, question, queued)
            self.drain()
        self.assertEqual(call.call_count, 1)
        self.assertEqual(app._answer_text, 'A stack is LIFO.')
        self.assertEqual(app.history[-1]['answer'], 'A stack is LIFO.')

    def test_typed_question_supersedes_queued_audio_acceptance(self):
        app = self.app
        app.pending_segments = ['What is Python?']
        app._finalize_question(app.pending_version)
        app.question.insert('1.0', 'Explain a stack')
        app.answer_typed_question()
        self.drain()
        self.assertEqual(app.question_queue.get_nowait()[1], 'Explain a stack')
        self.assertTrue(app.question_queue.empty())

    def test_practice_review_opt_in_and_clear(self):
        app = self.app
        self.assertFalse(app.practice_enabled)
        app.events.put(('practice_request', (app.requests.current, 'Synthetic', 'Synthetic context', 'technical')))
        self.drain()
        self.assertEqual(app.practice_data, {})
        app.show_practice_review()
        app.events.put(('practice_request', (app.requests.current, 'Synthetic', 'Synthetic context', 'technical')))
        self.drain()
        self.assertEqual(app.practice_data['question'], 'Synthetic')
        app.practice_window.event_generate('<<unused>>')
        app.practice_window.tk.call(app.practice_window.protocol('WM_DELETE_WINDOW'))
        self.assertFalse(app.practice_enabled)
        self.assertEqual(app.practice_data, {})

    def test_audio_intent_protects_answer_and_bounds_candidates(self):
        app = self.app
        app._enqueue_question('Explain polymorphism.')
        self.drain()
        request = app.requests.current
        for text in ['Are you writing?', 'Can you hear me?', 'The room is quiet.', 'Okay, great.']:
            app.events.put(('accept_question', (app.audio_reset_epoch, app.manual_question_epoch, text)))
        self.drain()
        self.assertEqual(app.requests.current, request)
        self.assertEqual(app._question_text, 'Explain polymorphism.')
        self.assertEqual(len(app.deferred_questions), 2)
        for i in range(20):
            app.events.put(('accept_question', (app.audio_reset_epoch, app.manual_question_epoch, f'Possible candidate {i}?')))
        self.drain()
        self.assertEqual(len(app.deferred_questions), 8)
        app.answer_next_held()
        self.assertGreater(app.requests.current, request)

    def test_live_question_final_and_freeze(self):
        app = self.app
        app.events.put(('question_partial', (app.input_epoch, 'Explain the difference between')))
        self.drain()
        self.assertTrue(app._question_partial)
        self.assertEqual(app._question_text, 'Explain the difference between')
        self.assertTrue(app.question_queue.empty())
        app._enqueue_question('Explain the difference between a list and a tuple?')
        self.drain()
        self.assertFalse(app._question_partial)
        app.set_answer_frozen(True)
        app.events.put(('question_partial', (app.input_epoch, 'Another question')))
        self.drain()
        self.assertEqual(app._question_text, app._frozen_question)
        app._enqueue_question('What was the biggest challenge?')
        app.answer_next_held()
        self.assertFalse(app.answer_frozen)
        self.assertEqual(app._question_text, 'What was the biggest challenge?')

    def test_preview_overlap_and_duplicate_active_question(self):
        app = self.app
        app.pending_segments = ['Can you explain how']
        app._show_live_partial('explain how stacks work?')
        self.drain()
        self.assertEqual(app._question_text, 'Can you explain how stacks work?')
        app._enqueue_question('What is Python?')
        request = app.requests.current
        app._enqueue_question('What is Python?')
        self.assertEqual(app.requests.current, request)
        self.assertEqual(app.question_queue.qsize(), 1)

    def test_complete_question_wait_preserves_incomplete_grace(self):
        app = self.app
        with patch('app.threading.Timer') as timer:
            app.pending_segments = ['What is Python?']
            app._schedule_question_finalize()
            self.assertEqual(timer.call_args.args[0], .2)
            app.pending_segments = ['Tell me about']
            app._schedule_question_finalize()
            self.assertEqual(timer.call_args.args[0], app.question_finalize_seconds + app.incomplete_extra_wait_seconds)

    def test_retry_reuses_whisper(self):
        app = self.app
        from types import SimpleNamespace
        app.transcriber = SimpleNamespace(vocabulary='')
        with patch.object(app.ollama, 'is_available', return_value=True), \
                patch.object(app.ollama, 'warmup'), patch('app.LocalTranscriber') as whisper:
            app._warmup()
            whisper.assert_not_called()

    def test_preferences_persist_without_interview_content(self):
        app = self.app
        Path('test-artifacts').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir='test-artifacts') as directory:
            root = Path(directory)
            (root / 'config.json').write_text(json.dumps({'ollama_model': 'keep-me', 'other': 42}), encoding='utf-8')
            app.overlay_preferences.update(font_size=19, show_question=False, compact_mode=True,
                                           answer='do not persist', question='do not persist')
            with patch('app.ROOT', root):
                app._save_overlay_preferences()
            saved = json.loads((root / 'config.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['ollama_model'], 'keep-me')
            self.assertEqual(saved['other'], 42)
            self.assertEqual(preferences(saved['overlay'])['font_size'], 19)
            self.assertNotIn('do not persist', json.dumps(saved))


HAS_QT = importlib.util.find_spec('PySide6') is not None


@unittest.skipUnless(HAS_QT, 'Install requirements-overlay.txt for native Qt tests')
class QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        from overlay_window import OverlayWindow
        self.events = []
        self.window = OverlayWindow(self.events.append)
        self.state = dict(visible=True, preferences=preferences({}), frozen=False,
                          question='What is the difference between a list and a tuple?',
                          answer='A list can be changed after creation. A tuple cannot have its elements replaced.\n\nUse a list for a changing collection and a tuple for a fixed group of values.', status='Answer ready')
        self.window.update_state(self.state)
        self.qt.processEvents()

    def tearDown(self):
        self.window.hide()
        self.window.deleteLater()
        self.qt.processEvents()

    def test_navigation_signals_and_scroll_restore(self):
        w=self.window
        self.state.update(display_entry_id=1,answer='line\n'*150,navigation=dict(label='1/2',previous=False,next=True))
        w.update_state(self.state);self.qt.processEvents()
        bar=w.answer.verticalScrollBar();bar.setValue(30)
        w.nav_buttons['next'].click()
        self.assertIn({'navigate':'next'},self.events)
        self.state.update(display_entry_id=2,answer='another\n'*150)
        w.update_state(self.state);self.qt.processEvents()
        self.assertEqual(bar.value(),0)
        self.state.update(display_entry_id=1,answer='line\n'*150)
        w.update_state(self.state);self.qt.processEvents()
        self.assertEqual(bar.value(),30)
        self.state['answer']+='tail'
        w.update_state(self.state);self.qt.processEvents()
        self.assertEqual(bar.value(),30)

    def test_native_flags_transparency_geometry_and_stream(self):
        from PySide6.QtCore import Qt
        w = self.window
        self.assertTrue(w.isVisible())
        self.assertTrue(w.windowFlags() & Qt.WindowType.FramelessWindowHint)
        self.assertTrue(w.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        self.assertTrue(w.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
        self.assertTrue(w.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating))
        self.assertEqual(w.windowOpacity(), 1.0)
        self.assertLess(w.grab().toImage().pixelColor(20, 80).alpha(), 255)
        w.move(120, 120)
        w.resize(600, 380)
        self.qt.processEvents()
        self.assertEqual((w.x(), w.y(), w.width(), w.height()), (120, 120, 600, 380))
        for text in ('Hello', 'Hello world', 'Hello world', 'New answer'):
            self.state['answer'] = text
            w.update_state(self.state)
            self.assertEqual(w.answer.toPlainText(), text)
        w.move(-29000, -29000)
        w.recover_position()
        self.assertTrue(any(s.availableGeometry().contains(w.geometry().topLeft())
                            for s in self.qt.screens()))
        w.change_setting('always_on_top', False)
        self.assertFalse(w.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        self.state['preferences'] = w.settings.copy()
        for _ in range(3):
            self.state['visible'] = False
            w.update_state(self.state)
            self.assertFalse(w.isVisible())
            self.state['visible'] = True
            w.update_state(self.state)
            self.assertTrue(w.isVisible())

    def test_pass_through_recovery_and_capture_visibility(self):
        from PySide6.QtCore import Qt
        w = self.window
        w.set_pass_through(True)
        self.qt.processEvents()
        self.assertTrue(w.pass_through)
        self.assertTrue(w.windowFlags() & Qt.WindowType.WindowTransparentForInput)
        self.assertTrue(w.windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus)
        self.assertTrue(w.pass_toolbar.isVisible())
        self.assertTrue(w.settings['capture_privacy'])
        self.assertTrue(w.settings['always_on_top'])
        w.change_setting('capture_privacy', False)
        self.assertTrue(w.settings['capture_privacy'])
        w.minimize_overlay()
        self.qt.processEvents()
        self.assertFalse(w.pass_toolbar.isVisible())
        self.state['restore_serial'] = 1
        w.update_state(self.state)
        self.qt.processEvents()
        self.assertTrue(w.pass_toolbar.isVisible())
        self.state['interactive_serial'] = 1
        w.update_state(self.state)
        self.assertFalse(w.pass_through)
        self.assertFalse(w.windowFlags() & Qt.WindowType.WindowTransparentForInput)
        self.assertFalse(w.pass_toolbar.isVisible())

    @unittest.skipUnless(sys.platform == 'win32', 'Windows hit testing')
    def test_native_pass_through_hit_target(self):
        import ctypes
        from ctypes import wintypes
        from PySide6.QtWidgets import QWidget
        from PySide6.QtCore import QPoint
        user = ctypes.WinDLL('user32', use_last_error=True)
        user.WindowFromPoint.argtypes = [wintypes.POINT]
        user.WindowFromPoint.restype = wintypes.HWND
        user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user.GetAncestor.restype = wintypes.HWND
        below = QWidget()
        below.setGeometry(self.window.geometry())
        below.show()
        self.window.raise_()
        self.qt.processEvents()
        point = self.window.answer.mapToGlobal(QPoint(40, 40))
        def target():
            handle = user.WindowFromPoint(wintypes.POINT(point.x(), point.y()))
            return user.GetAncestor(handle, 2)
        try:
            self.assertEqual(target(), int(self.window.winId()))
            self.window.set_pass_through(True)
            self.qt.processEvents()
            self.assertEqual(target(), int(below.winId()))
            self.window.set_pass_through(False)
            self.qt.processEvents()
            self.assertEqual(target(), int(self.window.winId()))
        finally:
            below.hide()
            below.deleteLater()

    @unittest.skipUnless(sys.platform == 'win32', 'Windows capture affinity')
    def test_privacy_stays_enabled_across_mouse_modes(self):
        import ctypes
        from ctypes import wintypes
        user = ctypes.WinDLL('user32', use_last_error=True)
        user.GetWindowDisplayAffinity.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user.GetWindowDisplayAffinity.restype = wintypes.BOOL
        w = self.window
        for mode in (False, True, False, True):
            w.set_pass_through(mode)
            w.apply_privacy()
            self.qt.processEvents()
            windows = [w] + ([w.pass_toolbar] if mode else [])
            for window in windows:
                value = wintypes.DWORD()
                self.assertTrue(user.GetWindowDisplayAffinity(int(window.winId()), ctypes.byref(value)))
                self.assertEqual(value.value, 0x11)
            self.assertTrue(w.isVisible())

    def test_startup_preference_is_independent_of_visibility(self):
        self.assertTrue(preferences({'enabled': False})['auto_start'])
        self.assertFalse(preferences({'auto_start': False})['auto_start'])

    def test_stationary_stream_and_optional_follow(self):
        w = self.window
        self.state['answer'] = 'Reading line.\n' * 100
        w.update_state(self.state)
        self.qt.processEvents()
        bar = w.answer.verticalScrollBar()
        bar.setValue(12)
        before = bar.value()
        self.state['answer'] += 'More lines.\n' * 100
        w.update_state(self.state)
        self.qt.processEvents()
        self.assertEqual(bar.value(), before)
        w.follow.setChecked(True)
        bar.setValue(bar.maximum())
        self.state['answer'] += 'Last line.\n' * 20
        w.update_state(self.state)
        self.qt.processEvents()
        self.assertEqual(bar.value(), bar.maximum())
        bar.setValue(5)
        self.state['answer'] += 'Still reading.\n' * 20
        w.update_state(self.state)
        self.assertEqual(bar.value(), 5)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows only')
    def test_native_affinity_enable_and_restore(self):
        hwnd = int(self.window.winId())
        try:
            success, message = set_capture_privacy(hwnd, True)
            self.assertTrue(success, message)
        finally:
            success, message = set_capture_privacy(hwnd, False)
            self.assertTrue(success, message)

    def test_render_sample(self):
        path = Path('test-artifacts')
        path.mkdir(exist_ok=True)
        self.assertTrue(self.window.grab().save(str(path / 'overlay.png')))
        self.window.open_settings()
        self.qt.processEvents()
        self.assertTrue(self.window.grab().save(str(path / 'overlay-settings.png')))
        self.window.open_settings()
        self.window.change_setting('compact_mode', True)
        self.window.resize(400, 280)
        self.qt.processEvents()
        self.assertTrue(self.window.grab().save(str(path / 'overlay-compact.png')))

    def test_settings_stay_in_same_native_window(self):
        from PySide6.QtWidgets import QApplication
        w = self.window
        hwnd = int(w.winId())
        before = {int(widget.winId()) for widget in QApplication.topLevelWidgets() if widget.isVisible()}
        for _ in range(3):
            w.open_settings()
            self.qt.processEvents()
            self.assertEqual(w.pages.currentIndex(), 1)
            self.assertIs(w.settings_panel.window(), w)
            self.assertEqual(int(w.settings_panel.effectiveWinId()), hwnd)
            self.assertEqual(before, {int(widget.winId()) for widget in QApplication.topLevelWidgets() if widget.isVisible()})
            w.open_settings()
            self.assertEqual(w.pages.currentIndex(), 0)

    def test_minimize_stays_minimized_during_stream_and_explicit_restore(self):
        w = self.window
        rect = w.geometry()
        w.minimize_overlay()
        self.qt.processEvents()
        self.assertTrue(w.isMinimized())
        self.state['answer'] += ' More text.'
        w.update_state(self.state)
        self.assertTrue(w.isMinimized())
        self.state['restore_serial'] = 1
        w.update_state(self.state)
        self.qt.processEvents()
        self.assertFalse(w.isMinimized())
        self.assertEqual(w.geometry(), rect)

    def test_controls_and_question_updates(self):
        from PySide6.QtWidgets import QApplication
        w = self.window
        self.state.update(question='Can you explain', question_partial=True)
        w.update_state(self.state)
        self.assertEqual(w.question.toPlainText(), 'Can you explain')
        self.state.update(question='Can you explain inheritance?', question_partial=False)
        w.update_state(self.state)
        self.assertEqual(w.question.toPlainText(), 'Can you explain inheritance?')
        # Test the action without overwriting the user's clipboard.
        with patch('overlay_window.QApplication.clipboard') as clipboard_mock:
            w.copy_answer()
            clipboard_mock.return_value.setText.assert_called_once_with(w.answer.toPlainText())
        w.change_setting('show_question', False)
        self.assertFalse(w.question_section.isVisible())
        w.change_setting('compact_mode', True)
        self.assertFalse(w.copy_button.isVisible())
        w.open_settings()
        self.assertTrue(w.copy_button.isVisible())
        w.change_font(1)
        self.assertEqual(w.settings['font_size'], 17)

    def test_old_snapshot_does_not_undo_local_preferences(self):
        w = self.window
        w.change_setting('font_size', 20)
        w.update_state(self.state)
        self.assertEqual(w.settings['font_size'], 20)
        self.state['preferences'] = dict(w.settings, enabled=True)
        w.update_state(self.state)
        self.assertIsNone(w._local_preferences_pending)
        self.state['preferences']['font_size'] = 21
        w.update_state(self.state)
        self.assertEqual(w.settings['font_size'], 21)

    def test_feedback_survives_stream_updates_and_expires(self):
        from PySide6.QtTest import QTest
        w = self.window
        with patch('overlay_window.QApplication.clipboard'):
            w.copy_answer()
        self.state['answer'] += ' Another sentence.'
        w.update_state(self.state)
        self.assertEqual(w.status.text(), 'Copied')
        w.feedback_timer.start(20)
        QTest.qWait(60)
        self.assertEqual(w.status.text(), 'Answer ready')
        self.state.update(frozen=True, status='Frozen')
        w.update_state(self.state)
        self.assertEqual(w.status.text(), 'Answer frozen')
        w.clear_feedback()
        w.update_state(self.state)
        self.assertEqual(w.status.text(), 'Frozen')

    def test_shortcuts_are_local_and_hints_share_the_window(self):
        from PySide6.QtCore import Qt, QEvent
        from PySide6.QtWidgets import QApplication
        w = self.window
        self.assertTrue(all(s.context() == Qt.ShortcutContext.WindowShortcut for s in w.shortcuts))
        w.open_settings()
        w.shortcuts[-1].activated.emit()
        self.assertEqual(w.pages.currentIndex(), 0)
        size = w.settings['font_size']
        w.shortcuts[1].activated.emit()
        self.assertEqual(w.settings['font_size'], size + 1)
        before = {int(widget.winId()) for widget in QApplication.topLevelWidgets() if widget.isVisible()}
        w.eventFilter(w.freeze, QEvent(QEvent.Type.Enter))
        self.assertEqual(w.status.text(), 'Keep this answer on screen.')
        self.assertEqual(before, {int(widget.winId()) for widget in QApplication.topLevelWidgets() if widget.isVisible()})
        w.eventFilter(w.freeze, QEvent(QEvent.Type.Leave))
        self.assertEqual(w.status.text(), 'Answer ready')

    def test_saved_geometry_and_controls_restore_in_new_window(self):
        from overlay_window import OverlayWindow
        w = self.window
        w.resize(610, 390)
        w.move(140, 150)
        w.change_setting('font_size', 18)
        w.change_setting('show_question', False)
        w.change_setting('compact_mode', True)
        w.save_geometry()
        saved = json.loads(json.dumps(w.settings))
        restored = OverlayWindow(lambda _: None)
        try:
            restored.update_state(dict(self.state, preferences=saved))
            self.qt.processEvents()
            self.assertEqual(restored.geometry(), w.geometry())
            self.assertEqual(restored.settings['font_size'], 18)
            self.assertFalse(restored.question_section.isVisible())
            self.assertFalse(restored.copy_button.isVisible())
        finally:
            restored.hide()
            restored.deleteLater()

    @unittest.skipUnless(sys.platform == 'win32', 'Windows only')
    def test_native_topmost_and_no_focus_steal_on_update(self):
        import ctypes
        from ctypes import wintypes
        from PySide6.QtWidgets import QWidget
        from PySide6.QtTest import QTest
        user = ctypes.WinDLL('user32')
        user.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        user.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user.GetForegroundWindow.restype = wintypes.HWND
        w = self.window
        other = QWidget()
        try:
            other.show()
            other.activateWindow()
            QTest.qWait(100)
            foreground = user.GetForegroundWindow()
            self.state['answer'] += ' More.'
            w.update_state(self.state)
            QTest.qWait(50)
            self.assertEqual(user.GetForegroundWindow(), foreground)
            self.assertTrue(user.GetWindowLongPtrW(int(w.winId()), -20) & 0x8)
            w.change_setting('always_on_top', False)
            self.assertFalse(user.GetWindowLongPtrW(int(w.winId()), -20) & 0x8)
        finally:
            other.close()

    def test_bridge_single_instance_restart_and_shutdown(self):
        bridge = OverlayBridge()
        try:
            bridge.start()
            first = bridge.process
            bridge.start()
            self.assertIs(first, bridge.process)
            for i in range(100):
                bridge.publish(dict(self.state, answer=f'Answer {i}'))
            deadline = time.monotonic() + 10
            ready = False
            while time.monotonic() < deadline:
                events = bridge.poll()
                if any(e.get('ready') for e in events):
                    ready = True
                    break
                if first.poll() is not None:
                    self.fail(f'Overlay exited: {events}')
                time.sleep(.02)
            self.assertTrue(ready)
            first.terminate()
            first.wait(timeout=3)
            bridge.start()
            self.assertIsNot(first, bridge.process)
            second = bridge.process
            bridge.publish(self.state)
            deadline = time.monotonic() + 10
            ready = False
            while time.monotonic() < deadline:
                if any(e.get('ready') for e in bridge.poll()):
                    ready = True
                    break
                time.sleep(.02)
            self.assertTrue(ready)
        finally:
            bridge.close()
        self.assertEqual(second.poll(), 0)


if __name__ == '__main__':
    unittest.main()
