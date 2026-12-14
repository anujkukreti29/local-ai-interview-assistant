from __future__ import annotations

import itertools
import json
import queue
import math
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import numpy as np

from audio_capture import AudioStreamCapture, CaptureSettings
from ollama_client import OllamaClient, OllamaError
from prompting import build_messages, load_context, retrieval_anchor
from interview_intelligence import understand, claim_warnings
from answer_engine import generate
from context_index import vocabulary
from context_index import entity_matches
from session_state import turn_state
from question_processing import (
    clean_interviewer_text, is_meta_only, looks_incomplete,
    merge_segments, normalize_phrase, prepared_introduction, speech_intent,
)
from session_state import RequestEpoch, StageTimings, AnswerHistory
from transcriber import LocalTranscriber
from overlay_bridge import OverlayBridge, preferences


ROOT = Path(__file__).resolve().parent


def load_configuration(path):
    """Reject invalid settings with an actionable message, without rewriting them."""
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as exc:
        raise ValueError(f'Fix config.json near line {exc.lineno}, then restart the app.') from exc
    if not isinstance(data, dict) or not isinstance(data.get('ollama_model'), str) or not data['ollama_model'].strip():
        raise ValueError('Set ollama_model to an installed model name in config.json.')
    limits = {
        'sample_rate': (8000, 192000), 'chunk_ms': (10, 1000), 'rms_threshold': (0, 1),
        'end_silence_seconds': (.1, 10), 'min_utterance_seconds': (.01, 10),
        'max_utterance_seconds': (1, 120), 'partial_interval_seconds': (.1, 60),
        'partial_window_seconds': (.1, 60), 'pre_roll_ms': (0, 5000),
        'question_finalize_seconds': (0, 10), 'complete_question_wait_seconds': (0, 10),
        'incomplete_extra_wait_seconds': (0, 10), 'history_turns': (0, 4),
        'temperature': (0, 2), 'max_answer_tokens': (1, 8192), 'num_ctx': (512, 32768),
    }
    integer_keys = {'sample_rate', 'chunk_ms', 'pre_roll_ms', 'history_turns', 'max_answer_tokens', 'num_ctx'}
    for key, (low, high) in limits.items():
        if key not in data:
            continue
        try:
            value = float(data[key])
            valid = not isinstance(data[key], bool) and math.isfinite(value) and low <= value <= high
            if key in integer_keys:
                valid = valid and value.is_integer()
            if not valid:
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError(f'In config.json, {key} must be a number from {low} to {high}.') from None
        data[key] = int(value) if key in integer_keys else value
    for key in ('always_on_top', 'enable_live_preview', 'pause_previews_while_answering', 'enable_context_vocabulary'):
        if key in data and not isinstance(data[key], bool):
            raise ValueError(f'In config.json, {key} must be true or false.')
    if data.get('min_utterance_seconds', .25) > data.get('max_utterance_seconds', 45):
        raise ValueError('min_utterance_seconds must not exceed max_utterance_seconds in config.json.')
    return data


class InterviewAssistantApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Local Interview Assistant — Practice / AI-Permitted Use")
        self.geometry("940x760")
        self.minsize(780, 620)

        try:
            self.config_data = load_configuration(ROOT / 'config.json')
        except (OSError, ValueError) as exc:
            messagebox.showerror('Check your settings', str(exc), parent=self)
            self.destroy()
            raise SystemExit(1) from None

        self.attributes(
            "-topmost",
            bool(self.config_data.get("always_on_top", True)),
        )

        self.events: queue.Queue = queue.Queue()
        self.transcriber = None
        self.capture = None

        # Final utterances get priority over live partial previews.
        # Eight maximum-length chunks cap queued audio at about 23 MiB at 16 kHz.
        self.audio_queue: queue.PriorityQueue = queue.PriorityQueue(maxsize=8)
        self.audio_sequence = itertools.count()
        self.question_queue: queue.Queue = queue.Queue(maxsize=1)
        self.requests = RequestEpoch()
        self.answer_in_progress = threading.Event()
        self.history_lock = threading.Lock()
        self.capture_session = 0
        self.input_epoch = 0
        self.audio_reset_epoch = 0
        self._preview_queued: set[tuple] = set()
        self._preview_lock = threading.Lock()
        self._finalized_utterances: set[tuple] = set()
        self._closed = False
        self.overlay = OverlayBridge()
        self.overlay_preferences = preferences(self.config_data.get('overlay', {}))
        self.interactive_serial = 0
        self.overlay_visible = False
        self.answer_frozen = False
        self.deferred_questions = []
        self._answer_text = ''
        self.answer_history = AnswerHistory()
        self._entry_scroll = {}
        self._frozen_text = ''
        self._preferences_timer = None
        self.manual_question_epoch = 0
        self._question_text = ''
        self._question_partial = False
        self._frozen_question = ''
        self._frozen_question_partial = False
        self._overlay_restore_serial = 0
        self.stage_timings = StageTimings()
        self._finalize_scheduled_at = None
        self._warmup_lock = threading.Lock()
        self.practice_enabled = False
        self.practice_data = {}
        self.practice_window = None
        self._active_question = ''
        self._services_loading = threading.Event()
        self._transcribing = threading.Event()
        self.last_error = ''
        self.audio_dropped = 0
        self._audio_notice_until = 0.0

        self.pending_lock = threading.Lock()
        self.pending_segments: list[str] = []
        self.pending_timer: threading.Timer | None = None
        self.pending_version = 0

        self.current_utterance_id = None

        self.question_finalize_seconds = float(
            self.config_data.get("question_finalize_seconds", 0.55)
        )
        self.incomplete_extra_wait_seconds = float(
            self.config_data.get("incomplete_extra_wait_seconds", 1.15)
        )
        self.history_turns = int(
            self.config_data.get("history_turns", 1)
        )

        self.history: list[dict] = []
        self.context_data = load_context(ROOT / "context")

        self.ollama = OllamaClient(
            model=self.config_data["ollama_model"],
            temperature=float(self.config_data.get("temperature", 0.35)),
            max_tokens=int(self.config_data.get("max_answer_tokens", 180)),
            num_ctx=int(self.config_data.get("num_ctx", 3072)),
        )

        self._build_ui()
        if self.overlay_preferences['auto_start']:
            self.after(0, self.show_overlay)
        self.after(40, self._drain_events)

        threading.Thread(target=self._warmup, daemon=True).start()
        threading.Thread(target=self._transcription_worker, daemon=True).start()
        threading.Thread(target=self._answer_worker, daemon=True).start()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # =============================================================
    # UI
    # =============================================================

    def _build_ui(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")

        ttk.Label(top, text="Audio:").pack(side="left")

        self.mode = tk.StringVar(value="system")

        ttk.Radiobutton(
            top,
            text="System audio",
            variable=self.mode,
            value="system",
        ).pack(side="left", padx=(6, 2))

        ttk.Radiobutton(
            top,
            text="Microphone",
            variable=self.mode,
            value="mic",
        ).pack(side="left", padx=(2, 12))

        self.listen_btn = ttk.Button(
            top,
            text="Start listening",
            command=self.toggle_listening,
        )
        self.listen_btn.pack(side="left")

        ttk.Button(
            top,
            text="Reload context",
            command=self.reload_context,
        ).pack(side="left", padx=8)

        ttk.Button(
            top,
            text="Clear",
            command=self.clear_all,
        ).pack(side="left")

        self.top_var = tk.BooleanVar(
            value=bool(self.config_data.get("always_on_top", True))
        )

        ttk.Checkbutton(
            top,
            text="Always on top",
            variable=self.top_var,
            command=self.toggle_topmost,
        ).pack(side="right")

        ttk.Label(
            self,
            text="For interview practice or interviews where AI assistance is allowed.",
            padding=(10, 0, 10, 6),
        ).pack(fill="x")

        status_row = ttk.Frame(self, padding=(10, 0, 10, 6))
        status_row.pack(fill="x")

        ttk.Label(status_row, text="Status:").pack(side="left")

        self.status = tk.StringVar(value="Starting…")
        self.status_label = tk.StringVar(value='Getting ready')
        ttk.Label(status_row, textvariable=self.status_label).pack(
            side="left",
            padx=(6, 18),
        )

        ttk.Label(status_row, text="Timing:").pack(side="left")

        self.timing = tk.StringVar(value="—")
        ttk.Label(status_row, textvariable=self.timing).pack(
            side="left",
            padx=6,
        )
        ttk.Button(status_row, text='Timing details', command=self.show_timings).pack(side='right')
        ttk.Label(self, textvariable=self.status, padding=(10, 0, 10, 4), wraplength=740).pack(fill='x')

        qf = ttk.LabelFrame(self, text="Detected question", padding=8)
        qf.pack(fill="both", expand=False, padx=10, pady=(0, 8))

        self.question = ScrolledText(
            qf,
            height=6,
            wrap="word",
            font=("Segoe UI", 11),
        )
        self.question.pack(fill="both", expand=True)

        manual = ttk.Frame(qf)
        manual.pack(fill="x", pady=(6, 0))

        ttk.Label(
            manual,
            text="You can type/paste a question here too.",
        ).pack(side="left")

        ttk.Button(
            manual,
            text="Answer typed question",
            command=self.answer_typed_question,
        ).pack(side="right")

        af = ttk.LabelFrame(self, text="Suggested answer", padding=8)
        af.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.answer = ScrolledText(
            af,
            height=16,
            wrap="word",
            font=("Segoe UI", 12),
        )
        self.answer.pack(fill="both", expand=True)

        overlay_row = ttk.Frame(self, padding=(10, 0, 10, 8))
        overlay_row.pack(fill='x')
        ttk.Button(overlay_row, text='Show / restore overlay', command=self.show_overlay).pack(side='left')
        ttk.Button(overlay_row, text='Interactive overlay', command=self.restore_interactive).pack(side='left')
        ttk.Button(overlay_row, text='Hide overlay', command=self.hide_overlay).pack(side='left', padx=6)
        self.freeze_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(overlay_row, text='Freeze answer', variable=self.freeze_var,
                        command=lambda: self.set_answer_frozen(self.freeze_var.get())).pack(side='left')
        self.deferred_button = ttk.Button(overlay_row, text='Next held question (0)',
                                          command=self.answer_next_held)
        self.deferred_button.pack(side='left', padx=6)
        nav = ttk.Frame(self, padding=(10, 0, 10, 4))
        nav.pack(fill='x')
        self.nav_buttons = {}
        for direction in ('previous', 'next', 'current'):
            button = ttk.Button(nav, text=direction.title(), command=lambda d=direction: self.navigate_answer(d))
            button.pack(side='left')
            self.nav_buttons[direction] = button
        self.nav_position = tk.StringVar(value='0/0')
        ttk.Label(nav, textvariable=self.nav_position).pack(side='left', padx=8)
        self.overlay_status = tk.StringVar(value='Overlay optional')
        ttk.Label(self, textvariable=self.overlay_status, padding=(10, 0, 10, 5),
                  wraplength=740).pack(fill='x')
        ttk.Button(overlay_row, text='Practice review', command=self.show_practice_review).pack(side='right')
        ttk.Button(overlay_row, text='Retry services', command=self.retry_services).pack(side='right')

    def navigate_answer(self, direction):
        if self.answer_frozen:
            return
        entry = self.answer_history.selected
        if entry:
            self._entry_scroll[entry['id']] = self.answer.yview()[0]
            self._entry_scroll = {k:v for k,v in self._entry_scroll.items() if any(e['id'] == k for e in self.answer_history.entries)}
        self.answer_history.navigate(direction)
        self._render_history()

    def _render_history(self):
        entry = self.answer_history.selected
        if entry and not self.answer_frozen:
            self.question.delete('1.0', 'end')
            self.question.insert('1.0', entry['question'])
            self.answer.delete('1.0', 'end')
            self.answer.insert('1.0', entry['answer'])
            self.answer.yview_moveto(self._entry_scroll.get(entry['id'], 0))
        state = self.answer_history.state()
        self.nav_position.set(state['label'])
        for direction in ('previous', 'next'):
            self.nav_buttons[direction].configure(state='normal' if state[direction] else 'disabled')

    def restore_interactive(self):
        self.interactive_serial += 1
        self.show_overlay()

    def show_practice_review(self):
        if self.practice_window is not None:
            self.practice_window.lift()
            return
        self.practice_enabled = True
        window = self.practice_window = tk.Toplevel(self)
        window.title('Practice review - RAM only')
        view = ScrolledText(window, width=90, height=28, wrap='word')
        view.pack(fill='both', expand=True)
        timer = [None]
        def refresh():
            if self.practice_window is not window:
                return
            data = dict(self.practice_data)
            data['last_error'] = self.last_error
            data['error_stage'] = getattr(self, '_error_stage', '')
            data['audio_health'] = dict(self.capture.metrics) if self.capture else getattr(self, '_last_audio_health', {})
            data['latest_stage_timings'] = self.stage_timings.snapshot()
            view.delete('1.0', 'end')
            view.insert('1.0', json.dumps(data, indent=2, ensure_ascii=False))
            timer[0] = window.after(500, refresh)
        def copy():
            self.clipboard_clear()
            self.clipboard_append(view.get('1.0', 'end-1c'))
        def close():
            if timer[0] is not None:
                window.after_cancel(timer[0])
            self.practice_enabled = False
            self.practice_data.clear()
            self.practice_window = None
            window.destroy()
        ttk.Label(window, text='Enabled while open. Close to clear. Copy may enter Windows clipboard history.').pack()
        ttk.Button(window, text='Copy review', command=copy).pack()
        window.protocol('WM_DELETE_WINDOW', close)
        refresh()

    def show_timings(self):
        values = self.stage_timings.snapshot()
        labels = {
            'capture': 'Utterance capture', 'speech_end': 'Speech-end detection',
            'stt_queue': 'Transcription queue', 'stt': 'Whisper transcription',
            'validation': 'Question validation', 'finalize_wait': 'Question completion wait',
            'context': 'Context selection', 'generation_queue': 'Answer queue',
            'model_queue_seconds': 'Waiting for model warmup',
            'load_seconds': 'Ollama model load', 'prompt_seconds': 'Ollama prompt processing',
            'first_token_seconds': 'First displayed response',
            'model_first_token_seconds': 'Model first token',
            'first_validated_chunk_seconds': 'First validated personal sentence',
            'classification_seconds': 'Intent classification', 'retrieval_seconds': 'Context retrieval',
            'prompt_build_seconds': 'Prompt construction (includes classification/retrieval)',
            'fact_selection_seconds': 'Fact selection inference (not used)',
            'entity_resolution': 'Entity resolution', 'validation_seconds': 'Answer review checks',
            'decode_seconds': 'Ollama token generation', 'generation_seconds': 'Ollama whole request',
            'overlay_apply': 'Overlay update', 'overlay_to_paint': 'Overlay delivery to paint dispatch',
        }
        lines = [f'{label}: {values[key] * 1000:.1f} ms' for key, label in labels.items() if key in values]
        lines.append(f'Audio questions missed due to overload: {self.audio_dropped}')
        for key, label in (('audio_discontinuities', 'Capture discontinuities'),
                           ('audio_frames', 'Audio frames received'),
                           ('audio_damaged_utterances', 'Damaged utterances withheld')):
            if key in values:
                lines.append(f'{label}: {int(values[key])}')
        if 'audio_buffer_seconds' in values:
            lines.append(f"Capture buffer: {values['audio_buffer_seconds'] * 1000:.0f} ms")
        messagebox.showinfo('Timing details', '\n'.join(lines) +
                            '\n\nLatest measurement per stage; values can come from different turns.\n'
                            'Kept in memory only. Missing stages have not run yet.' +
                            ('\n\nLast error (details):\n' + self.last_error if self.last_error else ''))

    def retry_services(self):
        threading.Thread(target=self._warmup, daemon=True).start()

    def show_overlay(self):
        try:
            self.overlay.start()
            self.overlay_visible = True
            self._overlay_restore_serial += 1
            self.overlay_preferences['enabled'] = True
            self.overlay_status.set('Overlay starting')
            self._save_overlay_preferences_later()
        except Exception as exc:
            self.last_error = str(exc)
            self.overlay_status.set('Could not open the overlay. Check PySide6 and try again.')

    def hide_overlay(self):
        self.overlay_visible = False
        self.overlay_preferences['enabled'] = False
        self._save_overlay_preferences_later()

    def set_answer_frozen(self, frozen):
        if frozen == self.answer_frozen:
            return
        self.answer_frozen = frozen
        self.freeze_var.set(frozen)
        if frozen:
            self._frozen_text = self.answer.get('1.0', 'end-1c')
            self._frozen_question = self.question.get('1.0', 'end-1c')
            self._frozen_question_partial = self._question_partial
        else:
            self.answer.delete('1.0', 'end')
            self.answer.insert('1.0', self._answer_text)
            self._render_history()
            self.answer_next_held()

    def answer_next_held(self):
        if not self.deferred_questions:
            return
        # Next is an explicit request to leave Freeze and accept one held turn.
        if self.answer_frozen:
            self.answer.delete('1.0', 'end')
            self.answer.insert('1.0', self._answer_text)
        self.answer_frozen = False
        self.freeze_var.set(False)
        question = self.deferred_questions.pop(0)
        self.question.delete('1.0', 'end')
        self.question.insert('1.0', question)
        self._enqueue_question(question, confirmed=True)

    def _display_question(self, question, partial=False):
        if self.answer_frozen or self.answer_history.view_id is not None:
            return
        self._question_partial = partial
        if question != self._question_text:
            self._question_text = question
            self.question.delete('1.0', 'end')
            self.question.insert('1.0', question)

    def _save_overlay_preferences_later(self):
        if self._preferences_timer is not None:
            self.after_cancel(self._preferences_timer)
        self._preferences_timer = self.after(700, self._save_overlay_preferences)

    def _save_overlay_preferences(self):
        self._preferences_timer = None
        try:
            path = ROOT / 'config.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            data['overlay'] = preferences(self.overlay_preferences)
            temporary = path.with_suffix('.json.tmp')
            temporary.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
            temporary.replace(path)
        except Exception as exc:
            self.last_error = str(exc)
            self.overlay_status.set('Could not save settings. Check that config.json is writable.')

    def _sync_overlay(self):
        for event in self.overlay.poll():
            if event.get('ready'):
                self.overlay_status.set('Overlay connected')
            if 'privacy_status' in event:
                self.overlay_status.set(event['privacy_status'])
            if 'error' in event:
                self.last_error = event['error']
                self.overlay_status.set('Overlay connection issue. Use Show / restore overlay to retry.')
            if event.get('exited'):
                self.overlay_visible = False
                self.overlay_status.set('Overlay stopped. Use Show / restore overlay to retry; check PySide6 if it keeps stopping.')
                self.overlay.close()
            if 'freeze' in event:
                self.set_answer_frozen(bool(event['freeze']))
            if event.get('clear'):
                self.clear_all()
            if event.get('dismiss_held') and self.deferred_questions:
                self.deferred_questions.pop(0)
            if event.get('navigate'):
                self.navigate_answer(event['navigate'])
            if event.get('next_held'):
                self.answer_next_held()
            if 'render_metrics' in event:
                self.stage_timings.record(**event['render_metrics'])
            if 'preferences' in event:
                self.overlay_preferences = preferences(event['preferences'])
                self.overlay_preferences['enabled'] = self.overlay_visible
                self._save_overlay_preferences_later()
            if event.get('hide') or event.get('close'):
                self.hide_overlay()
            if event.get('close'):
                self.overlay.close()
        self.deferred_button.configure(text=f'Next held question ({len(self.deferred_questions)})')
        self.status_label.set(self._overlay_status_text())
        viewed = self.answer_history.selected
        navigation = self.answer_history.state()
        self.nav_position.set(navigation['label'])
        for direction in ('previous', 'next'):
            self.nav_buttons[direction].configure(state='normal' if navigation[direction] else 'disabled')
        self.overlay.publish(dict(
            navigation=navigation, display_entry_id=viewed['id'] if viewed else None,
            visible=self.overlay_visible, preferences=dict(self.overlay_preferences),
            interactive_serial=self.interactive_serial,
            restore_serial=self._overlay_restore_serial,
            question=self._frozen_question if self.answer_frozen else (viewed['question'] if viewed else self._question_text),
            question_partial=self._frozen_question_partial if self.answer_frozen else self._question_partial,
            answer=self._frozen_text if self.answer_frozen else (viewed['answer'] if viewed else self._answer_text),
            frozen=self.answer_frozen, held_count=len(self.deferred_questions),
            status=self._overlay_status_text(),
        ))

    def _overlay_status_text(self):
        label = self._activity_status_text()
        if time.perf_counter() < self._audio_notice_until:
            return label + ' — Question missed; repeat or type it'
        return label

    def _activity_status_text(self):
        status = self.status.get().lower()
        if self.answer_frozen:
            return 'Frozen'
        if 'token limit' in status:
            return 'Answer limit reached - Ask for the remaining part'
        if any(word in status for word in ('error', 'not running', 'failed', "couldn't", 'too fast')):
            stage = getattr(self, '_error_stage', '')
            return {'audio': 'Audio issue', 'speech': 'Transcription issue',
                    'context': 'Context issue', 'ui': 'Display issue',
                    'answer': 'Answer issue'}.get(stage, 'Connection issue')
        if self.answer_in_progress.is_set():
            return 'Generating'
        if self._transcribing.is_set():
            return 'Transcribing'
        if self._services_loading.is_set() or any(word in status for word in ('loading', 'warming', 'starting')):
            return 'Getting ready'
        if 'transcrib' in status:
            return 'Transcribing'
        if self.capture is not None:
            return 'Listening'
        return 'Answer ready' if self._answer_text else 'Ready'

    # =============================================================
    # STARTUP
    # =============================================================

    def toggle_topmost(self):
        self.attributes("-topmost", self.top_var.get())

    def _warmup(self):
        if not self._warmup_lock.acquire(blocking=False):
            return
        try:
            self._services_loading.set()
            self._load_services()
        finally:
            self._services_loading.clear()
            self._warmup_lock.release()

    def _load_services(self):
        services_started = time.perf_counter()
        if not self.ollama.is_available():
            detail = self.ollama.last_availability_error or 'The local Ollama API did not respond.'
            self.events.put(('service_error', ('connection', detail)))
            return

        self.events.put(("status", "Loading Whisper…"))

        try:
            if self.transcriber is None:
                self.transcriber = LocalTranscriber(
                    model_name=self.config_data.get("whisper_model", "base.en"),
                    language=self.config_data.get("language", "en"),
                )
        except Exception as exc:
            self.events.put(('service_error', ('speech', str(exc))))
            return

        self.transcriber.vocabulary = vocabulary(self.context_data) if self.config_data.get('enable_context_vocabulary', False) else ''
        self.events.put(("status", "Warming up answer model…"))
        self.stage_timings.record(speech_ready=time.perf_counter() - services_started)
        model_started = time.perf_counter()
        try:
            if not self.answer_in_progress.is_set():
                # Prime the shared answer instructions as well as loading the model.
                warm_messages, _ = build_messages(self.context_data, 'What is Python?', [])
                self.ollama.warmup(warm_messages[0]['content'])
        except OllamaError as exc:
            self.events.put(('service_error', ('answer', str(exc))))
            return
        self.stage_timings.record(model_ready=time.perf_counter() - model_started, services_ready=time.perf_counter() - services_started)
        self.events.put(("status", "Ready"))

    # =============================================================
    # AUDIO
    # =============================================================

    def _capture_settings(self):
        c = self.config_data

        return CaptureSettings(
            sample_rate=int(c.get("sample_rate", 16000)),
            chunk_ms=int(c.get("chunk_ms", 100)),
            rms_threshold=float(c.get("rms_threshold", 0.012)),
            end_silence_seconds=float(c.get("end_silence_seconds", 0.60)),
            min_utterance_seconds=float(c.get("min_utterance_seconds", 0.25)),
            max_utterance_seconds=float(c.get("max_utterance_seconds", 45.0)),
            partial_interval_seconds=float(
                c.get("partial_interval_seconds", 1.25)
            ),
            partial_window_seconds=float(c.get("partial_window_seconds", 4.5)),
            pre_roll_ms=int(c.get("pre_roll_ms", 180)),
        )

    def toggle_listening(self):
        if self.capture is not None:
            self.capture.stop()
            self.capture = None
            self.capture_session += 1
            self.audio_reset_epoch += 1
            self._cancel_pending_timer(clear_segments=True)
            self._discard_queued_audio()
            self.listen_btn.configure(text="Start listening")
            self.status.set("Stopped")
            return

        if self.transcriber is None:
            messagebox.showinfo(
                "Still loading",
                "Wait until Status says Ready.",
            )
            return

        self.capture_session += 1
        session = self.capture_session
        self.capture = AudioStreamCapture(
            settings=self._capture_settings(),
            on_audio=lambda audio, final, uid: self._handle_audio(
                audio, final, (session, uid)
            ),
            on_speech_start=lambda uid: self._handle_speech_start((session, uid)),
            on_status=lambda status: (
                self.events.put(("status_audio", (session, status)))
            ),
            on_metrics=lambda metrics: self.events.put(('audio_metrics', (session, metrics))),
            on_discontinuity=lambda: self.events.put(('audio_gap', session)),
        )

        self.capture.start(self.mode.get())
        self.listen_btn.configure(text="Stop listening")

    def _handle_speech_start(self, utterance_id: tuple[int, int]):
        if utterance_id[0] != self.capture_session:
            return
        self.current_utterance_id = utterance_id
        self.input_epoch += 1
        self._cancel_pending_timer(clear_segments=False)
        self.events.put(("status_audio", (utterance_id[0], "Hearing speech…")))

    def _handle_audio(
        self,
        audio: np.ndarray,
        final: bool,
        utterance_id: tuple[int, int],
    ):
        if utterance_id[0] != self.capture_session:
            return
        if not final and not self.config_data.get("enable_live_preview", True):
            return
        # Whisper and a CPU-only Ollama model compete for the same cores.
        # Keep the final transcription (real follow-ups still work), but skip
        # expensive rolling previews while a model answer is streaming.
        if (not final and self.answer_in_progress.is_set()
                and self.config_data.get("pause_previews_while_answering", True)):
            return
        if not final:
            # One preview per utterance at a time: STT can otherwise build a
            # large backlog and delay final, complete-question recognition.
            with self._preview_lock:
                if utterance_id in self._preview_queued:
                    return
                self._preview_queued.add(utterance_id)
        try:
            self.audio_queue.put_nowait((
                0 if final else 1, next(self.audio_sequence),
                utterance_id, final, self.audio_reset_epoch,
                np.asarray(audio, dtype=np.float32).copy(), time.perf_counter(),
            ))
        except queue.Full:
            if not final:
                with self._preview_lock:
                    self._preview_queued.discard(utterance_id)
            else:
                self.events.put(('audio_overload', self.capture_session))
        except Exception as exc:
            if not final:
                with self._preview_lock:
                    self._preview_queued.discard(utterance_id)
            self.events.put(("error", f"Audio queue error: {exc}"))

    def _discard_queued_audio(self):
        while True:
            try:
                item = self.audio_queue.get_nowait()
            except queue.Empty:
                return
            with self._preview_lock:
                self._preview_queued.discard(item[2])
            self.audio_queue.task_done()

    # =============================================================
    # TRANSCRIPTION
    # =============================================================

    def _transcription_worker(self):
        while not self._closed:
            try:
                (
                    _priority, _sequence, utterance_id,
                    final, reset_epoch, audio, queued_at,
                ) = self.audio_queue.get(timeout=.2)
            except queue.Empty:
                continue
            try:
                if (self.transcriber is None
                        or utterance_id[0] != self.capture_session
                        or reset_epoch != self.audio_reset_epoch):
                    continue
                if not final:
                    if (utterance_id in self._finalized_utterances
                            or utterance_id != self.current_utterance_id):
                        continue
                    # Never prioritize a rolling preview over a queued final.
                    with self.audio_queue.mutex:
                        if any(item[3] for item in self.audio_queue.queue):
                            continue
                started = time.perf_counter()
                self._transcribing.set()
                if final:
                    self.stage_timings.record(stt_queue=started - queued_at)
                    self.events.put(('status_audio', (self.capture_session, 'Transcribing')))
                result = (
                    self.transcriber.transcribe(audio, is_final=final)
                    if audio.size else ""
                )
                seconds = time.perf_counter() - started
                validation_started = time.perf_counter()
                if self.practice_enabled and final:
                    self.events.put(('practice_transcript', (self.capture_session, result, speech_intent(result), dict(getattr(self.transcriber, 'last_confidence', {})))))
                cleaned = result.strip() if speech_intent(result) == 'checkin' else clean_interviewer_text(result)
                if (utterance_id[0] != self.capture_session
                        or reset_epoch != self.audio_reset_epoch):
                    continue
                if final:
                    self.stage_timings.record(stt=seconds, validation=time.perf_counter() - validation_started)
                    self._finalized_utterances.add(utterance_id)
                    if len(self._finalized_utterances) > 512:
                        self._finalized_utterances = set(
                            sorted(self._finalized_utterances)[-128:]
                        )
                    intent = speech_intent(result)
                    if intent in ('checkin', 'uncertain'):
                        self.events.put(('accept_question', (reset_epoch, self.manual_question_epoch, result)))
                    elif cleaned and intent not in ('acknowledgement', 'background'):
                        self._append_final_segment(cleaned)
                    self.events.put(("stt_timing", seconds))
                    self._schedule_question_finalize()
                elif cleaned and utterance_id == self.current_utterance_id:
                    self._show_live_partial(cleaned)
            except Exception as exc:
                self.events.put(("error", str(exc)))
            finally:
                self._transcribing.clear()
                if not final:
                    with self._preview_lock:
                        self._preview_queued.discard(utterance_id)
                self.audio_queue.task_done()

    # =============================================================
    # INTERVIEWER TEXT CLEANUP (compatibility wrappers)
    # =============================================================
    @staticmethod
    def _normalize_phrase(text: str) -> str:
        return normalize_phrase(text)

    @staticmethod
    def _is_meta_only(text: str) -> bool:
        return is_meta_only(text)

    @staticmethod
    def _clean_interviewer_text(text: str) -> str:
        return clean_interviewer_text(text)

    # =============================================================
    # QUESTION SEGMENT BUFFER
    # =============================================================

    def _show_live_partial(self, partial: str):
        with self.pending_lock:
            prefix = " ".join(self.pending_segments).strip()

        display = ' '.join(merge_segments([prefix] if prefix else [], partial))

        self.events.put(("question_partial", (self.input_epoch, display)))
        self.events.put(("status_audio", (self.capture_session, "Listening to question…")))

    def _append_final_segment(self, text: str):
        with self.pending_lock:
            self.pending_segments = merge_segments(self.pending_segments, text)
            combined = " ".join(self.pending_segments).strip()

        self.events.put(("question", (self.input_epoch, combined)))

    def _cancel_pending_timer(self, *, clear_segments: bool):
        with self.pending_lock:
            self.pending_version += 1

            if self.pending_timer is not None:
                try:
                    self.pending_timer.cancel()
                except Exception:
                    pass
                self.pending_timer = None

            if clear_segments:
                self.pending_segments.clear()

    @staticmethod
    def _looks_incomplete(text: str) -> bool:
        return looks_incomplete(text)

    def _schedule_question_finalize(self):
        if self.capture is not None and self.capture.is_speaking:
            return

        with self.pending_lock:
            question = " ".join(self.pending_segments).strip()

            if not question:
                self.events.put(("status", "Listening…"))
                return

            self.pending_version += 1
            version = self.pending_version

            if self.pending_timer is not None:
                try:
                    self.pending_timer.cancel()
                except Exception:
                    pass

            wait = self.question_finalize_seconds
            if self._looks_incomplete(question):
                wait += self.incomplete_extra_wait_seconds
            else:
                # End silence and STT have already elapsed; retain a small
                # grace interval for a new speech-start to cancel this timer.
                wait = min(wait, float(self.config_data.get('complete_question_wait_seconds', .2)))

            self._finalize_scheduled_at = time.perf_counter()
            self.pending_timer = threading.Timer(
                wait,
                self._finalize_question,
                args=(version,),
            )
            self.pending_timer.daemon = True
            self.pending_timer.start()

        self.events.put(("status", "Listening for the rest of the question…"))

    def _finalize_question(self, version: int):
        with self.pending_lock:
            if version != self.pending_version:
                return

            question = " ".join(self.pending_segments).strip()
            if self._looks_incomplete(question):
                # Punctuation from STT is not proof that a fragment is complete.
                # Keep it for the next speech segment instead of inventing an answer.
                self.pending_timer = None
                self.events.put(('status', 'Waiting for the rest of the question…'))
                return
            self.pending_segments.clear()
            self.pending_timer = None
            reset_epoch = self.audio_reset_epoch
            manual_epoch = self.manual_question_epoch
            if self._finalize_scheduled_at is not None:
                self.stage_timings.record(finalize_wait=time.perf_counter() - self._finalize_scheduled_at)

        question = question if speech_intent(question) == 'checkin' else self._clean_interviewer_text(question)
        if not question:
            self.events.put(("status", "Listening…"))
            return

        self.events.put(("question", (self.input_epoch, question)))
        # Serialize acceptance with Freeze/Clear on the Tk thread.
        self.events.put(('accept_question', (reset_epoch, manual_epoch, question)))

    # =============================================================
    # ANSWERS + FOLLOW-UP MEMORY
    # =============================================================

    def _enqueue_question(self, question: str, *, confirmed=False):
        # Filler is not a new interview turn. Never clear or cancel the answer.
        question = question.strip() if confirmed else clean_interviewer_text(question)
        if not question:
            return

        if self.answer_frozen:
            if not self.deferred_questions or normalize_phrase(self.deferred_questions[-1]) != normalize_phrase(question):
                self.deferred_questions.append(question)
                self.deferred_questions[:] = self.deferred_questions[-8:]
            return

        if confirmed and self.practice_enabled:
            self.practice_data.pop('raw_question', None)
            self.practice_data.pop('entity_corrections', None)
        if not confirmed:
            from entity_resolution import resolve_entities
            resolution_started = time.perf_counter()
            raw_question = question
            question, corrections = resolve_entities(question, self.context_data, self.history[-1].get('active_entity', '') if self.history else '')
            self.stage_timings.record(entity_resolution=time.perf_counter() - resolution_started)
            if self.practice_enabled:
                self.practice_data.update(raw_question=raw_question, corrected_question=question, entity_corrections=corrections)
        decision = understand(question, self.context_data, self.history)
        if decision.route in ('preserve', 'ignore') or (decision.route in ('wait', 'hold') and not confirmed):
            if decision.route == 'hold':
                self.deferred_questions.append(question)
                self.deferred_questions[:] = self.deferred_questions[-8:]
                if decision.unresolved_reference:
                    with self.history_lock:
                        self.history.append(dict(question=question, answer='', category='uncertain', active_entity=''))
                        self.history = self.history[-4:]
                    self.status.set('Please clarify the project, company, or earlier topic you mean.')
                else:
                    self.status.set('Question held; use Next to review it.')
            return
        if decision.route == 'action':
            action_id = self.requests.advance()
            self.answer_history.accept(action_id, question)
            if self.answer_history.view_id is None:
                self._display_question(question)
            self.answer_in_progress.clear()
            cue = 'Practice action: ' + question.rstrip('.?') + '. Do this yourself when ready.'
            self.events.put(('answer_reset', self.requests.current))
            self.events.put(('answer_token', (action_id, cue)))
            self.events.put(('answer_complete', action_id))
            return

        if self.answer_in_progress.is_set() and normalize_phrase(question) == self._active_question:
            return
        if self.answer_history.view_id is None:
            self._display_question(question)
        self._active_question = normalize_phrase(question)

        request_id = self.requests.advance()
        self.answer_history.accept(request_id, question)
        with self.history_lock:
            prior = list(self.history)
            category = prior[-1].get('category', 'technical') if decision.intent == 'followup' and prior else decision.intent
            self._request_history = (request_id, prior)
            self.history.append(dict(question=question, answer='', category=category,
                active_entity=decision.active_entity, retrieval_question=decision.active_entity or question,
                request_id=request_id))
            accepted = self.history[-1]
            previous = prior[-1] if prior else {}
            for key in ('active_project', 'active_employer', 'prospective_employer'):
                accepted[key] = previous.get(key, '')
            kind = next((s.kind for s in self.context_data.sections if s.entity == decision.active_entity), '')
            key = {'project': 'active_project', 'company': 'prospective_employer',
                   'internship': 'active_employer', 'employment': 'active_employer'}.get(kind)
            if key: accepted[key] = decision.active_entity
            accepted['active_topic'] = decision.active_entity or question
            accepted['named_entities'] = list(dict.fromkeys(s.entity for s in self.context_data.sections
                if s.entity != 'candidate' and entity_matches(s.entity, question)))
            self.history = self.history[-4:]
        self.events.put(("answer_reset", request_id))

        # The common introduction is assembled strictly from the loaded
        # profile, so it can be displayed immediately without waiting for
        # local LLM inference. Nonstandard requests use the model as normal.
        quick = prepared_introduction(question, self.context_data)
        if quick:
            self.answer_in_progress.clear()
            with self.history_lock:
                self.history.append({
                    "question": question, "answer": quick,
                    "category": "introduction", "retrieval_question": question,
                })
                self.history = self.history[-4:]
            self.events.put(("answer_token", (request_id, quick)))
            self.events.put(("timing_text", (request_id, "Prepared intro | no model call")))
            self.events.put(("status_answer", (
                request_id, "Listening…" if self.capture else "Ready",
            )))
            return

        self.answer_in_progress.set()
        self.events.put(("status_answer", (request_id, "Generating answer…")))
        # Only the newest pending request matters; the active worker owns its socket.
        try:
            self.question_queue.get_nowait()
            self.question_queue.task_done()
        except queue.Empty:
            pass
        self.question_queue.put((request_id, question, time.perf_counter()))

    def _answer_worker(self):
        while not self._closed:
            try:
                request_id, question, queued_at = self.question_queue.get(timeout=.2)
            except queue.Empty:
                continue
            try:
                if self.requests.is_current(request_id):
                    self._generate_answer(request_id, question, queued_at)
            except Exception as exc:
                if self.requests.is_current(request_id):
                    self.events.put(("answer_error", (request_id, f'{type(exc).__name__}: {exc}',
                                                      'context' if isinstance(exc, (ValueError, OSError)) else 'answer')))
            finally:
                if self.requests.is_current(request_id):
                    self.answer_in_progress.clear()
                self.question_queue.task_done()

    def _generate_answer(self, request_id: int, question: str, queued_at: float):
        if not self.requests.is_current(request_id):
            return
        with self.history_lock:
            saved = getattr(self, '_request_history', (None, []))
            history = list(saved[1]) if saved[0] == request_id else list(self.history)
        started = time.perf_counter()
        self.stage_timings.clear('model_first_token_seconds', 'first_validated_chunk_seconds',
                                 'validation_seconds', 'first_sentence_seconds', 'first_token_seconds',
                                 'generation_seconds', 'load_seconds', 'prompt_seconds', 'decode_seconds')
        self.stage_timings.record(generation_queue=started - queued_at)
        refreshed = load_context(ROOT / 'context')
        if getattr(refreshed, 'revision', None) != getattr(self.context_data, 'revision', None):
            self.context_data = refreshed
            # References remain useful, but generated answers from older facts do not.
            with self.history_lock:
                self.history = [dict(t, answer='') for t in self.history]
                history = list(self.history)
        if self.transcriber is not None:
            self.transcriber.vocabulary = vocabulary(self.context_data) if self.config_data.get('enable_context_vocabulary', False) else ''
        diagnostics = {}
        messages, category = build_messages(
            self.context_data, question, history, history_turns=self.history_turns,
            num_ctx=self.ollama.num_ctx, max_answer_tokens=max(self.ollama.max_tokens, 400),
            diagnostics=diagnostics,
        )
        self.stage_timings.record(context=time.perf_counter() - started,
                                  classification_seconds=diagnostics['classification_seconds'],
                                  retrieval_seconds=diagnostics['retrieval_seconds'],
                                  prompt_build_seconds=diagnostics['prompt_build_seconds'], fact_selection_seconds=0)
        if self.practice_enabled:
            self.events.put(('practice_request', (request_id, question, json.dumps(messages, ensure_ascii=False), category, diagnostics)))
        self.events.put(("status_answer", (request_id, "Generating")))
        # Keep the active question in RAM immediately. A genuine follow-up
        # can arrive while the first answer is still streaming.
        with self.history_lock:
            anchor, _ = retrieval_anchor(question, self.history, category, self.context_data)
            provisional = {
                "question": question, "answer": "", "category": category,
                "retrieval_question": anchor[-800:],
                "active_entity": diagnostics.get("active_entity", ""),
            }
            evidence = json.loads(messages[-1]['content'])
            provisional.update(turn_state(question, '\n'.join(f['text'] for f in evidence['candidate_facts']),
                                           provisional['active_entity'], self.history[-1] if self.history else None))
            if self.requests.is_current(request_id):
                existing = next((t for t in self.history if t.get('request_id') == request_id), None)
                if existing is not None:
                    existing.update(provisional)
                    provisional = existing
                else:
                    self.history.append(provisional)
                self.history = self.history[-4:]
        try:
            answer, metrics = generate(
                self.ollama, messages, diagnostics=diagnostics,
                on_token=lambda token: self.events.put(
                    ("answer_token", (request_id, token))
                ) if self.requests.is_current(request_id) else None,
                on_first_token=lambda delay: self.events.put(
                    ("first_token_timing", (request_id, delay))
                ),
                should_cancel=lambda: not self.requests.is_current(request_id),
                max_tokens=(
                    max(self.ollama.max_tokens, 400) if category == "coding"
                    else self.ollama.max_tokens
                ),
            )
            if not self.requests.is_current(request_id):
                return
            self.stage_timings.record(**{k: v for k, v in metrics.items() if k.endswith('_seconds')})
            if answer:
                with self.history_lock:
                    if provisional in self.history:
                        provisional["answer"] = answer
            warnings = (claim_warnings(answer, '\n'.join(f['text'] for f in evidence['candidate_facts']))
                        if diagnostics.get('route') == 'personal' else [])
            if self.practice_enabled:
                self.events.put(('practice_validation', (request_id, warnings, dict(diagnostics))))
            total = time.perf_counter() - queued_at
            first = metrics.get("first_token_seconds", 0.0)
            generation = metrics.get("generation_seconds", 0.0)
            self.events.put(("timing_text", (
                request_id,
                f"LLM first {first:.1f}s | answer {generation:.1f}s | total {total:.1f}s",
            )))
            status = 'Listening…' if self.capture else 'Answer ready'
            if metrics.get('limited'):
                status = 'Answer reached the token limit; ask for the remaining part.'
            if warnings:
                status = 'Check this answer against your notes; some claims may be unsupported.'
            self.events.put(('answer_complete', request_id))
            self.events.put(('status_answer', (request_id, status)))
        except OllamaError as exc:
            if self.requests.is_current(request_id):
                stage = 'connection' if isinstance(exc.__cause__, OSError) else 'answer'
                self.events.put(("answer_error", (request_id, f'{type(exc).__name__}: {exc}', stage)))

    # =============================================================
    # MANUAL INPUT / CONTEXT
    # =============================================================

    def answer_typed_question(self):
        text = self.question.get("1.0", "end").strip()
        if not text:
            return

        self._cancel_pending_timer(clear_segments=True)

        if self._is_meta_only(text):
            self.status.set("No new question. Keeping the answer on screen.")
            return

        self.input_epoch += 1
        self.manual_question_epoch += 1
        self._enqueue_question(text, confirmed=True)
        if self.answer_history.view_id is not None:
            self._render_history()

    def reload_context(self):
        try:
            context_data = load_context(ROOT / 'context')
        except OSError as exc:
            self.last_error = str(exc)
            self.status.set("Couldn't read your context files. Check access and try again.")
            return
        self.manual_question_epoch += 1
        self.audio_reset_epoch += 1
        self.input_epoch += 1
        self._cancel_pending_timer(clear_segments=True)
        self._discard_queued_audio()
        self.deferred_questions.clear()
        self.context_data = context_data
        self._active_question = ''
        if self.transcriber is not None:
            self.transcriber.vocabulary = vocabulary(context_data) if self.config_data.get('enable_context_vocabulary', False) else ''
        with self.history_lock:
            self.history.clear()
        self.requests.advance()
        self.answer_in_progress.clear()
        self.status.set("Context loaded. Conversation reset.")

    def clear_all(self):
        self.practice_data.clear()
        self._audio_notice_until = 0.0
        self.deferred_questions.clear()
        self._answer_text = ''
        self.answer_history = AnswerHistory()
        self._frozen_text = ''
        self._question_text = self._frozen_question = ''
        self._question_partial = self._frozen_question_partial = False
        self._active_question = ''
        self.requests.advance()
        self.answer_in_progress.clear()
        self.input_epoch += 1
        self.audio_reset_epoch += 1
        self._cancel_pending_timer(clear_segments=True)
        self._discard_queued_audio()
        with self.history_lock:
            self.history.clear()
        self.question.delete("1.0", "end")
        self.answer.delete("1.0", "end")
        self.timing.set("—")
        self.status.set('Listening' if self.capture else 'Ready')

    # =============================================================
    # UI EVENTS
    # =============================================================

    def _drain_events(self):
        if self._closed:
            return
        try:
            for _ in range(400):
                kind, payload = self.events.get_nowait()
                if kind == 'practice_transcript':
                    session, transcript, decision = payload[:3]
                    if self.practice_enabled and session == self.capture_session:
                        self.practice_data['stt_confidence'] = payload[3] if len(payload) > 3 else {}
                        self.practice_data.update(transcript=transcript, decision=decision, source=self.capture.mode if self.capture else 'stopped')
                        if transcript.strip():
                            self.practice_data['last_nonempty_transcript'] = transcript
                elif kind == 'practice_request':
                    ident, question, prompt, category = payload[:4]
                    diagnostics = payload[4] if len(payload) > 4 else {}
                    if self.practice_enabled and self.requests.is_current(ident):
                        for key in ('selection_valid', 'used_fact_ids', 'missing_detail', 'conflict_withheld', 'conflict_variants_shown', 'validation_warnings'):
                            self.practice_data.pop(key, None)
                        self.practice_data.update(diagnostics)
                        self.practice_data.update(request_id=ident, question=question, selected_prompt=prompt,
                                                  category=category, generated_answer='')
                elif kind == 'practice_validation':
                    ident, warnings = payload[:2]
                    if self.practice_enabled and self.requests.is_current(ident):
                        self.practice_data['validation_warnings'] = warnings
                        if len(payload) > 2:
                            self.practice_data.update(payload[2])
                elif kind == 'accept_question':
                    reset_epoch, manual_epoch, question = payload
                    if (reset_epoch == self.audio_reset_epoch
                            and manual_epoch == self.manual_question_epoch):
                        intent = speech_intent(question)
                        decision = understand(question, self.context_data, self.history)
                        if intent in ('question', 'uncertain') or decision.unresolved_reference or decision.route in ('action', 'personal', 'technical', 'hypothetical'):
                            if normalize_phrase(question) != self._active_question:
                                self._enqueue_question(question)
                        elif intent in ('checkin', 'uncertain'):
                            if normalize_phrase(question) not in [normalize_phrase(q) for q in self.deferred_questions]:
                                self.deferred_questions.append(question)
                                self.deferred_questions[:] = self.deferred_questions[-8:]
                            self.status.set('Question held; use Next to answer it.')
                elif kind == "status":
                    self.status.set(payload)
                elif kind == "status_audio":
                    session, status = payload
                    if session == self.capture_session:
                        if status.startswith('Audio error:'):
                            self._error_stage = 'audio'
                            self.last_error = status
                            if self.capture is not None:
                                self.capture.stop()
                                self.capture = None
                            self.listen_btn.configure(text='Start listening')
                            self.status.set("Couldn't capture audio. Check the device, then start listening again.")
                        else:
                            self.status.set(status)
                elif kind == 'service_error':
                    service, self.last_error = payload
                    self._error_stage = service if service in ('speech', 'connection') else 'answer'
                    self.status.set("Couldn't load speech recognition. Choose Retry services." if service == 'speech'
                                    else "Couldn't load the answer model. Check Ollama, then choose Retry services.")
                elif kind == 'audio_overload':
                    if payload == self.capture_session:
                        self.audio_dropped += 1
                        self._audio_notice_until = time.perf_counter() + 5
                        self.status.set('Audio is arriving too fast. A question was missed; type it or ask again.')
                elif kind == 'audio_metrics':
                    session, metrics = payload
                    if session == self.capture_session:
                        if not hasattr(self, '_last_audio_health'):
                            self._last_audio_health = {}
                        self._last_audio_health.update(metrics)
                        self.stage_timings.record(**metrics)
                elif kind == 'audio_gap':
                    if payload == self.capture_session:
                        self.audio_reset_epoch += 1
                        self._cancel_pending_timer(clear_segments=True)
                        self._audio_notice_until = time.perf_counter() + 5
                        self.status.set('Audio gap detected. Repeat or type the question.')
                elif kind == "status_answer":
                    request_id, status = payload
                    if self.requests.is_current(request_id):
                        self.status.set(status)
                elif kind in ('question', 'question_partial'):
                    revision, question = payload
                    if revision == self.input_epoch and not self._active_question:
                        self._display_question(question, partial=kind == 'question_partial')
                elif kind == "answer_reset":
                    if self.requests.is_current(payload):
                        self._answer_text = ''
                        if not self.answer_frozen and self.answer_history.view_id is None:
                            self.answer.delete("1.0", "end")
                        self.timing.set("—")
                elif kind == "answer_token":
                    request_id, token = payload
                    if self.requests.is_current(request_id):
                        self._answer_text += token
                        self.answer_history.append(request_id, token)
                        if self.practice_enabled:
                            self.practice_data['generated_answer'] = self._answer_text
                        if not self.answer_frozen and self.answer_history.view_id is None:
                            position = self.answer.yview()[0]
                            self.answer.insert("end", token)
                            self.answer.yview_moveto(position)
                elif kind == 'answer_complete':
                    if self.requests.is_current(payload): self.answer_history.finish(payload)
                elif kind == "stt_timing":
                    self.timing.set(f"STT {float(payload):.1f}s")
                elif kind == "first_token_timing":
                    request_id, seconds = payload
                    if self.requests.is_current(request_id):
                        current = self.timing.get()
                        self.timing.set(
                            f"{current} | LLM first {float(seconds):.1f}s"
                            if current != "—" else f"LLM first {float(seconds):.1f}s"
                        )
                elif kind == "timing_text":
                    request_id, message = payload
                    if self.requests.is_current(request_id):
                        self.timing.set(message)
                elif kind == "answer_error":
                    request_id, message = payload[:2]
                    if self.requests.is_current(request_id):
                        self._error_stage = payload[2] if len(payload) > 2 else 'answer'
                        self.answer_history.finish(request_id, 'error')
                        self.last_error = message
                        self.status.set("Couldn't finish the answer. See Practice review or Timing details.")
                elif kind == "error":
                    self._error_stage = 'speech'
                    self.last_error = str(payload)
                    self.status.set("Couldn't process the audio. Try again or type the question.")
        except queue.Empty:
            pass
        except Exception as exc:
            # One malformed diagnostic/event must not permanently stop answer delivery.
            self._error_stage = 'ui'
            self.last_error = f'{type(exc).__name__}: {exc}'
            self.status.set("Couldn't update the display. See Practice review or Timing details.")
        try:
            self._sync_overlay()
        except Exception as exc:
            self._error_stage = 'ui'
            self.last_error = f'{type(exc).__name__}: {exc}'
        finally:
            if not self._closed:
                self.after(40, self._drain_events)

    # =============================================================
    # CLOSE
    # =============================================================

    def _on_close(self):
        self._closed = True
        self.practice_enabled = False
        self.practice_data.clear()
        if self._preferences_timer is not None:
            self.after_cancel(self._preferences_timer)
            self._save_overlay_preferences()
        self.overlay.close()
        self.requests.advance()
        self.answer_in_progress.clear()
        self.capture_session += 1
        self.audio_reset_epoch += 1
        try:
            if self.capture is not None:
                self.capture.stop()
        except Exception:
            pass

        self._cancel_pending_timer(clear_segments=True)
        self.destroy()


if __name__ == "__main__":
    app = InterviewAssistantApp()
    app.mainloop()
