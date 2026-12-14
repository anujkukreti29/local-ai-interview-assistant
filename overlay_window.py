"""Qt-only child entry point. stdin/stdout are private parent-owned pipes."""
import json
import queue
import sys
import threading
import time

from PySide6.QtCore import Qt, QTimer, QRect, QEvent, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPen, QTextCursor, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QPlainTextEdit, QSizeGrip, QSpinBox, QCheckBox, QFormLayout,
    QScrollArea, QStackedWidget, QFrame,
)

from display_affinity import set_capture_privacy
from overlay_bridge import preferences


class Header(QLabel):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window().windowHandle().startSystemMove()
            event.accept()


class OverlayWindow(QWidget):
    def __init__(self, emit):
        super().__init__()
        self.emit = emit
        self.settings = preferences({})
        self.pass_through = False
        self.pass_toolbar = None
        self.text = ''
        self.initialized = False
        self.visible_requested = False
        self.restore_serial = 0
        self.question_text = ''
        self._pending_paint = None
        self._privacy_scheduled = False
        self._local_preferences_pending = None
        self._status_text = 'Getting ready'
        self._was_frozen = False
        self._hover_hint = ''
        self._feedback = ''
        self.setWindowTitle('Interview Assistant Overlay')
        # A normal unowned window has taskbar restore and does not disappear
        # with a tool-window owner. Topmost never activates the window.
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowMinimizeButtonHint
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setMinimumSize(360, 260)
        self.setMaximumSize(2400, 1600)
        self.setStyleSheet('''
            QWidget { color: #edf2fa; font-family: "Segoe UI"; }
            QPlainTextEdit { background: transparent; border: none; }
            QPushButton { background: #2e3849; border: 1px solid #435069;
                          border-radius: 5px; padding: 4px 7px; font: 12px "Segoe UI"; }
            QPushButton:hover { background: #465166; }
            QPushButton:checked { background: #476289; }
            QSpinBox { background: #202b3d; padding: 3px; border: 1px solid #465166; font: 12px "Segoe UI"; }
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical { width: 8px; background: transparent; }
            QScrollBar::handle:vertical { background: #65748d; min-height: 20px; border-radius: 4px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
        ''')
        self.layout_root = layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 10)
        layout.setSpacing(8)
        header = QHBoxLayout()
        self.title_label = Header('Interview Assistant')
        self.title_label.setStyleSheet('color: #c3d2e8; font-size: 13px; font-weight: 600;')
        self.title_label.setCursor(Qt.CursorShape.SizeAllCursor)
        header.addWidget(self.title_label, 1)
        self.settings_button = QPushButton('Settings')
        self.settings_button.setCheckable(True)
        self.settings_button.clicked.connect(self.open_settings)
        header.addWidget(self.settings_button)
        self.mode_button = QPushButton('Pass-through')
        self.mode_button.clicked.connect(lambda: self.set_pass_through(True))
        header.addWidget(self.mode_button)
        minimize = QPushButton('\u2212')
        minimize.setAccessibleName('Minimize overlay')
        minimize.clicked.connect(self.minimize_overlay)
        header.addWidget(minimize)
        close = QPushButton('\u00d7')
        close.setAccessibleName('Close overlay')
        close.clicked.connect(self.request_close)
        header.addWidget(close)
        layout.addLayout(header)

        self.pages = QStackedWidget()
        layout.addWidget(self.pages, 1)
        self.content = QWidget()
        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(5)
        self.question_section = QWidget()
        qlayout = QVBoxLayout(self.question_section)
        qlayout.setContentsMargins(0, 0, 0, 0)
        qlayout.setSpacing(2)
        self.question_toggle = QPushButton('QUESTION  \u2212')
        self.question_toggle.setStyleSheet('text-align: left; border: none; background: transparent; color: #9db3d3; font-size: 10px;')
        self.question_toggle.clicked.connect(lambda: self.change_setting('show_question', False))
        qlayout.addWidget(self.question_toggle)
        self.question = QPlainTextEdit()
        self.question.setReadOnly(True)
        self.question.setPlaceholderText('The live question appears here.')
        self.question.setFixedHeight(58)
        self.question.setMinimumHeight(32)
        self.question.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        qlayout.addWidget(self.question)
        content_layout.addWidget(self.question_section)
        self.question_expand = QPushButton('Show question +')
        self.question_expand.clicked.connect(lambda: self.change_setting('show_question', True))
        content_layout.addWidget(self.question_expand)
        answer_label = QLabel('ANSWER')
        answer_label.setStyleSheet('color: #9db3d3; font-size: 10px;')
        content_layout.addWidget(answer_label)
        self.follow = QCheckBox('Follow new text')
        self.follow.setToolTip('Follow only while already at the bottom. Uncheck to keep reading in place.')
        content_layout.addWidget(self.follow)
        self.answer = QPlainTextEdit()
        self.answer.setReadOnly(True)
        self.answer.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.answer.setPlaceholderText('Your answer will appear here.')
        content_layout.addWidget(self.answer, 1)
        self.pages.addWidget(self.content)
        self.build_settings_panel()

        self.controls = QWidget()
        controls = QHBoxLayout(self.controls)
        controls.setContentsMargins(0, 0, 0, 0)
        self.freeze = QPushButton('Freeze')
        self.freeze.setCheckable(True)
        self.freeze.clicked.connect(lambda checked: self.emit({'freeze': checked}))
        controls.addWidget(self.freeze)
        self.next_held = QPushButton('Held (0)')
        self.next_held.clicked.connect(lambda: self.emit({'next_held': True}))
        controls.addWidget(self.next_held)
        self.dismiss_held = QPushButton('Dismiss')
        self.dismiss_held.clicked.connect(lambda: self.emit({'dismiss_held': True}))
        controls.addWidget(self.dismiss_held)
        self.copy_button = QPushButton('Copy')
        self.copy_button.clicked.connect(self.copy_answer)
        controls.addWidget(self.copy_button)
        self.clear_button = QPushButton('Clear')
        self.clear_button.clicked.connect(lambda: self.emit({'clear': True}))
        controls.addWidget(self.clear_button)
        controls.addStretch(1)
        self.font_down = QPushButton('A\u2212')
        self.font_up = QPushButton('A+')
        self.font_down.clicked.connect(lambda: self.change_font(-1))
        self.font_up.clicked.connect(lambda: self.change_font(1))
        controls.addWidget(self.font_down)
        controls.addWidget(self.font_up)
        nav = QHBoxLayout()
        self.nav_buttons = {}
        for direction in ('previous', 'next', 'current'):
            button = QPushButton(direction.title())
            button.clicked.connect(lambda checked=False, d=direction: self.emit({'navigate': d}))
            nav.addWidget(button)
            self.nav_buttons[direction] = button
        self.nav_position = QLabel('0/0')
        nav.addWidget(self.nav_position)
        layout.addLayout(nav)
        self.display_entry_id = None
        self.entry_scroll = {}
        layout.addWidget(self.controls)
        footer = QHBoxLayout()
        self.status = QLabel('Ready')
        self.status.setStyleSheet('color: #aebbd0; font-size: 11px;')
        self.status.setWordWrap(True)
        footer.addWidget(self.status, 1)
        self.privacy_badge = QLabel('')
        self.privacy_badge.setStyleSheet('color: #b8cae5; font-size: 10px;')
        footer.addWidget(self.privacy_badge)
        footer.addWidget(QSizeGrip(self), 0, Qt.AlignmentFlag.AlignBottom)
        layout.addLayout(footer)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.timeout.connect(self.save_geometry)
        self.feedback_timer = QTimer(self)
        self.feedback_timer.setSingleShot(True)
        self.feedback_timer.timeout.connect(self.clear_feedback)
        # Keep hints inside the protected window, without a separate tooltip HWND.
        self._hints = {
            self.freeze: 'Keep this answer on screen.',
            self.copy_button: 'Copy the current answer. Ctrl+Shift+C',
            self.clear_button: 'Clear the question and answer.',
            self.next_held: 'Show the next held question.',
            self.settings_button: 'Adjust the overlay. Esc returns to the answer.',
            minimize: 'Minimize. Restore from the taskbar or main window.',
            close: 'Close the overlay. The main window stays open.',
            self.font_up: 'Larger text. Ctrl++', self.font_down: 'Smaller text. Ctrl+-',
        }
        for control, hint in self._hints.items():
            control.setAccessibleDescription(hint)
            control.installEventFilter(self)
        self.shortcuts = []
        for key, action in (('Ctrl+Shift+C', self.copy_answer),
                            ('Ctrl++', lambda: self.change_font(1)),
                            ('Ctrl+=', lambda: self.change_font(1)),
                            ('Ctrl+-', lambda: self.change_font(-1)),
                            ('Esc', self.close_settings)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
            shortcut.activated.connect(action)
            self.shortcuts.append(shortcut)
        self.privacy_message = 'Capture privacy off'
        app = QApplication.instance()
        app.screenRemoved.connect(lambda _: QTimer.singleShot(100, self.recover_position))
        app.screenAdded.connect(self.watch_screen)
        for screen in app.screens():
            self.watch_screen(screen)

    def watch_screen(self, screen):
        screen.availableGeometryChanged.connect(lambda _: self.recover_position())

    def eventFilter(self, watched, event):
        if watched in self._hints:
            if event.type() == QEvent.Type.Enter:
                self._hover_hint = self._hints[watched]
                self.refresh_status()
            elif event.type() == QEvent.Type.Leave:
                self._hover_hint = ''
                self.refresh_status()
        return super().eventFilter(watched, event)

    def refresh_status(self):
        self.status.setText(self._feedback or self._hover_hint or self._status_text)

    def show_feedback(self, text):
        self._feedback = text
        self.refresh_status()
        self.feedback_timer.start(1400)

    def clear_feedback(self):
        self._feedback = ''
        self.refresh_status()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(20, 25, 34, round(self.settings['opacity'] * 255)))
        painter.setPen(QPen(QColor(140, 160, 190, 90), 1))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 12, 12)
        if self._pending_paint is not None:
            stamp, self._pending_paint = self._pending_paint, None
            self.emit({'render_metrics': {'overlay_to_paint': time.perf_counter() - stamp}})

    def event(self, event):
        if event.type() == QEvent.Type.WinIdChange and hasattr(self, '_privacy_scheduled'):
            self.schedule_privacy()
        return super().event(event)

    def schedule_privacy(self):
        if not self._privacy_scheduled:
            self._privacy_scheduled = True
            QTimer.singleShot(0, self.apply_privacy)

    def recover_position(self):
        screens = QApplication.screens()
        if not screens:
            return
        rect = self.geometry()
        screen = max(screens, key=lambda s: (
            s.availableGeometry().intersected(rect).width()
            * s.availableGeometry().intersected(rect).height()))
        area = screen.availableGeometry()
        width, height = min(rect.width(), area.width()), min(rect.height(), area.height())
        x = max(area.left(), min(rect.x(), area.right() - width + 1))
        y = max(area.top(), min(rect.y(), area.bottom() - height + 1))
        self.setGeometry(x, y, width, height)

    def save_geometry(self):
        if self.isMinimized():
            return
        rect = self.geometry()
        self.settings.update(x=rect.x(), y=rect.y(), width=rect.width(), height=rect.height())
        self.send_preferences()

    def moveEvent(self, event):
        if self.initialized:
            self.save_timer.start(350)

    def resizeEvent(self, event):
        if self.initialized:
            self.save_timer.start(350)

    def request_hide(self):
        self.save_geometry()
        self.hide()
        self.sync_pass_toolbar()
        self.emit({'hide': True})

    def minimize_overlay(self):
        self.save_geometry()
        self.showMinimized()
        self.sync_pass_toolbar()
        self.emit({'minimized': True})

    def request_close(self):
        self.save_geometry()
        self.emit({'close': True})

    def closeEvent(self, event):
        event.ignore()
        self.request_close()

    def set_pass_through(self, enabled):
        if enabled == self.pass_through:
            return
        if enabled:
            self.close_settings()
            self.change_setting('always_on_top', True)
            if self.pass_toolbar is None:
                self.pass_toolbar = QWidget(self, Qt.WindowType.Tool |
                    Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint |
                    Qt.WindowType.WindowDoesNotAcceptFocus)
                self.pass_toolbar.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
                self.pass_toolbar.setStyleSheet('background: #202b3d; color: white;')
                row = QHBoxLayout(self.pass_toolbar)
                row.addWidget(QLabel('Pass-through'))
                for label, callback in (
                    ('Interactive', lambda: self.set_pass_through(False)),
                    ('Settings', self.pass_settings),
                    ('Freeze / resume', lambda: self.emit({'freeze': not self.freeze.isChecked()})),
                    ('Minimize', self.minimize_overlay),
                ):
                    button = QPushButton(label)
                    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                    button.clicked.connect(callback)
                    row.addWidget(button)
        minimized = self.isMinimized()
        self.pass_through = enabled
        self.setWindowFlag(Qt.WindowType.WindowTransparentForInput, enabled)
        self.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus, enabled)
        self.mode_button.setText('Pass-through on' if enabled else 'Pass-through')
        if self.visible_requested:
            self.showMinimized() if minimized else self.show()
        self.sync_pass_toolbar()
        self.apply_privacy()

    def pass_settings(self):
        self.set_pass_through(False)
        self.open_settings()

    def sync_pass_toolbar(self):
        if self.pass_toolbar is None:
            return
        visible = self.pass_through and self.isVisible() and not self.isMinimized()
        if visible:
            self.pass_toolbar.adjustSize()
            area = self.screen().availableGeometry()
            x = max(area.left(), min(self.x(), area.right() - self.pass_toolbar.width() + 1))
            y = max(area.top(), min(self.y(), area.bottom() - self.pass_toolbar.height() + 1))
            self.pass_toolbar.move(x, y)
            handle = int(self.pass_toolbar.winId())
            if getattr(self, '_private_toolbar_handle', None) != handle:
                ok, message = set_capture_privacy(handle, True)
                if ok:
                    self._private_toolbar_handle = handle
                else:
                    self.emit({'error': message})
            self.pass_toolbar.show()
        else:
            self.pass_toolbar.hide()

    def apply_privacy(self):
        self._privacy_scheduled = False
        if not self.isVisible():
            return
        ok, self.privacy_message = set_capture_privacy(
            int(self.winId()), self.settings['capture_privacy'])
        if not ok:
            self.emit({'error': self.privacy_message})
        self.privacy_status.setText(self.privacy_message)
        self.privacy_badge.setText('Privacy on' if ok and self.settings['capture_privacy']
                                   else ('Privacy unavailable' if not ok else ''))
        self.emit({'privacy_status': self.privacy_message})

    def apply_settings(self, values):
        old = self.settings
        self.settings = preferences(values)
        if self.pass_through:
            self.settings.update(always_on_top=True)
        changed_top = old['always_on_top'] != self.settings['always_on_top']
        if changed_top:
            minimized = self.isMinimized()
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,
                               self.settings['always_on_top'])
            if self.visible_requested:
                self.showMinimized() if minimized else self.show()
        font = self.answer.font()
        font.setPointSize(self.settings['font_size'])
        self.answer.setFont(font)
        question_font = self.question.font()
        question_font.setPointSize(max(10, self.settings['font_size'] - 3))
        self.question.setFont(question_font)
        self.question_section.setVisible(self.settings['show_question'])
        self.question_expand.setVisible(not self.settings['show_question'])
        compact = self.settings['compact_mode']
        self.layout_root.setContentsMargins(*((10, 8, 10, 8) if compact else (16, 12, 16, 10)))
        self.question.setFixedHeight(42 if compact else 58)
        for button in (self.copy_button, self.clear_button, self.font_down, self.font_up):
            button.setVisible(not compact or self.pages.currentIndex() == 1)
        self.sync_settings_controls()
        if not self.initialized:
            self.setGeometry(QRect(self.settings['x'], self.settings['y'],
                                   self.settings['width'], self.settings['height']))
            self.recover_position()
        if (not self.initialized or changed_top
                or old['capture_privacy'] != self.settings['capture_privacy']):
            self.schedule_privacy()
        self.update()

    def update_state(self, state):
        started = time.perf_counter()
        self.visible_requested = bool(state['visible'])
        incoming = preferences(state['preferences'])
        # Do not roll back a local control while its acknowledgement is in flight.
        if (self._local_preferences_pending is not None
                and all(self._local_preferences_pending[k] == incoming[k]
                        for k in incoming if k != 'enabled')):
            self._local_preferences_pending = None
        if self._local_preferences_pending is None and (incoming != self.settings or not self.initialized):
            self.apply_settings(incoming)
        self.initialized = True
        restore = state.get('restore_serial', 0)
        if restore != self.restore_serial and self.visible_requested:
            self.showNormal()
        self.restore_serial = restore
        if self.visible_requested and not self.isVisible():
            self.recover_position()
            self.show()
            self.schedule_privacy()
        elif not self.visible_requested:
            self.hide()
        if state.get('interactive_serial', 0) != getattr(self, '_interactive_serial', 0):
            self.set_pass_through(False)
        self._interactive_serial = state.get('interactive_serial', 0)
        self.sync_pass_toolbar()
        self.freeze.setChecked(state['frozen'])
        self.freeze.setText('Unfreeze' if state['frozen'] else 'Freeze')
        navigation = state.get('navigation', {})
        self.nav_position.setText(navigation.get('label', '0/0'))
        for direction in ('previous', 'next'):
            self.nav_buttons[direction].setEnabled(bool(navigation.get(direction)) and not state.get('frozen'))
        held = state.get('held_count', 0)
        self.next_held.setText(f'Held ({held})')
        self.next_held.setEnabled(held > 0)
        self.dismiss_held.setVisible(held > 0)
        question = state.get('question', '')
        if question != self.question_text:
            self.question.setPlainText(question)
            self.question_text = question
        self.question_toggle.setText('QUESTION  \u2212' + ('  Listening\u2026' if state.get('question_partial') else ''))
        text = state['answer']
        if text != self.text or state.get('display_entry_id') != self.display_entry_id:
            bar = self.answer.verticalScrollBar()
            at_end = bar.value() >= bar.maximum() - 4
            position = bar.value()
            self.entry_scroll[self.display_entry_id] = position
            while len(self.entry_scroll) > 32:
                self.entry_scroll.pop(next(iter(self.entry_scroll)))
            extending = state.get('display_entry_id') == self.display_entry_id and bool(self.text) and text.startswith(self.text)
            if extending:
                cursor = self.answer.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.End)
                cursor.insertText(text[len(self.text):])
            else:
                self.answer.setPlainText(text)
            self.text = text
            self.display_entry_id = state.get('display_entry_id')
            bar.setValue((bar.maximum() if at_end and self.follow.isChecked() else position) if extending else self.entry_scroll.get(self.display_entry_id, 0))
        self._status_text = state['status']
        if state['frozen'] and not self._was_frozen:
            self.show_feedback('Answer frozen')
        elif not state['frozen'] and self._was_frozen and self._feedback == 'Answer frozen':
            self.clear_feedback()
        self._was_frozen = state['frozen']
        self.refresh_status()
        self._pending_paint = state.get('published_at')
        self.emit({'render_metrics': {'overlay_apply': time.perf_counter() - started}})
        self.update()

    def change_setting(self, key, value):
        settings = dict(self.settings, **{key: value})
        self.apply_settings(settings)
        if key in ('width', 'height'):
            self.resize(settings['width'], settings['height'])
            self.recover_position()
        self.send_preferences()

    def open_settings(self):
        opened = self.pages.currentIndex() == 0
        self.pages.setCurrentIndex(1 if opened else 0)
        self.settings_button.setChecked(opened)
        self.apply_settings(self.settings)

    def close_settings(self):
        if self.pages.currentIndex() == 1:
            self.open_settings()

    def build_settings_panel(self):
        self.settings_panel = QScrollArea()
        self.settings_panel.setWidgetResizable(True)
        self.settings_panel.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        body.setStyleSheet('background: transparent;')
        form = QFormLayout(body)
        form.setContentsMargins(0, 4, 8, 4)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.setting_controls = {}
        for label, key, low, high in (
            ('Background opacity %', 'opacity', 35, 100),
            ('Font size', 'font_size', 11, 32), ('Width', 'width', 360, 2400),
            ('Height', 'height', 260, 1600),
        ):
            control = QSpinBox()
            control.setRange(low, high)
            control.setKeyboardTracking(False)
            control.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            control.lineEdit().setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
            control.valueChanged.connect(lambda value, k=key: self.change_setting(
                k, value / 100 if k == 'opacity' else value))
            form.addRow(label, control)
            self.setting_controls[key] = control
        for label, key in (('Open overlay at startup', 'auto_start'), ('Always on top', 'always_on_top'),
                           ('Show question', 'show_question'), ('Compact mode', 'compact_mode')):
            control = QCheckBox(label)
            control.toggled.connect(lambda value, k=key: self.change_setting(k, value))
            form.addRow(control)
            self.setting_controls[key] = control
        self.privacy_status = QLabel('Capture privacy off')
        self.privacy_status.setWordWrap(True)
        form.addRow(self.privacy_status)
        note = QLabel('Best effort only. Verify with your capture app. For permitted assistance and privacy use.')
        note.setWordWrap(True)
        note.setStyleSheet('color: #aebbd0; font-size: 11px;')
        form.addRow(note)
        done = QPushButton('Back to answer')
        done.clicked.connect(self.open_settings)
        form.addRow(done)
        self.settings_panel.setWidget(body)
        self.pages.addWidget(self.settings_panel)

    def sync_settings_controls(self):
        for key, control in self.setting_controls.items():
            blocker = QSignalBlocker(control)
            if isinstance(control, QCheckBox):
                control.setChecked(self.settings[key])
            else:
                control.setValue(round(self.settings[key] * 100) if key == 'opacity' else self.settings[key])
            del blocker

    def send_preferences(self):
        self._local_preferences_pending = self.settings.copy()
        self.emit({'preferences': self.settings.copy()})

    def change_font(self, delta):
        self.change_setting('font_size', max(11, min(32, self.settings['font_size'] + delta)))

    def copy_answer(self):
        QApplication.clipboard().setText(self.answer.toPlainText())
        self.show_feedback('Copied')


def main():
    incoming = queue.Queue(maxsize=1)
    outgoing = queue.Queue()

    def read():
        try:
            for line in sys.stdin:
                state = json.loads(line)
                try:
                    incoming.get_nowait()
                except queue.Empty:
                    pass
                incoming.put_nowait(state)
        finally:
            outgoing.put(None)
            # EOF must close the UI even when its incoming queue is full.
            stopped.set()

    def write():
        try:
            while True:
                event = outgoing.get()
                if event is None:
                    return
                sys.stdout.write(json.dumps(event) + '\n')
                sys.stdout.flush()
        except (OSError, ValueError):
            stopped.set()

    stopped = threading.Event()
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    window = OverlayWindow(outgoing.put)
    outgoing.put({'ready': True})
    threading.Thread(target=read, daemon=True).start()
    threading.Thread(target=write, daemon=True).start()

    def tick():
        if stopped.is_set():
            app.quit()
            return
        try:
            window.update_state(incoming.get_nowait())
        except queue.Empty:
            pass

    timer = QTimer()
    timer.timeout.connect(tick)
    timer.start(40)
    app.exec()


if __name__ == '__main__':
    main()
