"""Live regression run: actual Tk, overlay, Ollama, Whisper and audio devices.

Only numeric results/errors are persisted, never resume answers or recorded audio.
"""
import argparse
import json
from pathlib import Path
import socket
import sys
import threading
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import InterviewAssistantApp
import audio_lab
import soundcard as sc

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--audio-only', action='store_true')
parser.add_argument('--output', type=Path)
parser.add_argument('--mic-threshold', type=float, help='Temporary microphone sensitivity for acoustic playback; never saved')
parser.add_argument('--audio-mode', choices=['both','mic','system'], default='both')
args = parser.parse_args()
rows = []
def report(label, **values):
    row = dict(check=label, **values)
    rows.append(row)
    print(json.dumps(row), flush=True)
    (args.output or ROOT/('test-artifacts/critical-audio-live-results.json' if args.audio_only else 'test-artifacts/critical-live-results.json')).write_text(json.dumps(rows, indent=2), encoding='utf-8')

with patch.object(InterviewAssistantApp, '_save_overlay_preferences'), patch.object(InterviewAssistantApp, '_save_overlay_preferences_later'):
    app = InterviewAssistantApp()
    app.title('Interview Assistant - live regression validation')
    app.show_practice_review()
    callback_errors = []
    app.report_callback_exception = lambda kind, value, tb: callback_errors.append(f'{kind.__name__}: {value}')
    def pump(seconds=.1):
        until = time.perf_counter() + seconds
        while time.perf_counter() < until:
            app.update()
            time.sleep(.005)
    def wait(predicate, seconds=120):
        until = time.perf_counter() + seconds
        while time.perf_counter() < until:
            pump(.03)
            if predicate():
                return True
        return False
    def ask(question, label):
        previous = app.requests.current
        app.last_error = ''
        app.question.delete('1.0', 'end')
        app.question.insert('1.0', question)
        start = time.perf_counter()
        app.answer_typed_question()
        done = wait(lambda: bool(app.last_error) or (app.requests.current > previous and not app.answer_in_progress.is_set() and bool(app._answer_text)))
        pump(.2)
        report(label, complete=bool(done and not app.last_error), seconds=time.perf_counter()-start,
               answer_chars=len(app._answer_text), widget_matches=app.answer.get('1.0','end-1c') == app._answer_text,
               status=app._activity_status_text(), error=app.last_error, history_turns=len(app.history),
               review_received=app.practice_data.get('request_id') == app.requests.current,
               grounding_mode=app.practice_data.get('grounding_mode'),
               selection_valid=app.practice_data.get('selection_valid'))
    try:
        ready = wait(lambda: app.transcriber is not None and not app._services_loading.is_set())
        pump(.2)
        report('startup', ready=ready, status=app.status.get(), error=app.last_error,
               model=app.ollama.model, whisper=app.transcriber.model_name if app.transcriber else None)
        if not args.audio_only:
            ask('What is the difference between a process and a thread?', 'typed_technical')
            ask('Tell me about your education', 'resume')
            ask('Can you elaborate?', 'followup_1')
            ask('Tell me more about that.', 'followup_2')
            app.question.delete('1.0','end');app.question.insert('1.0','Explain virtual memory, paging, scheduling and concurrency in detail.')
            app.answer_typed_question();pump(.3)
            cancelled = app.requests.current
            ask('What is a database index?', 'after_cancellation')
            report('cancellation', superseded=not app.requests.is_current(cancelled), queue_size=app.question_queue.qsize())
            original = app.ollama.base_url
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
            app.ollama.base_url = f'http://127.0.0.1:{port}'
            ask('What is TCP?', 'injected_connection_failure')
            app.ollama.base_url = original
            ask('Explain TCP flow control.', 'connection_recovery')
        audio_lab.SAMPLES = [('live', 'What is the difference between a process and a thread?', 0)]
        audio = next(audio_lab.synthesize())
        for mode in (('mic','system') if args.audio_mode == 'both' else (args.audio_mode,)):
            app.clear_all(); app.last_error='';app.mode.set(mode)
            original_threshold = app.config_data.get('rms_threshold', .012)
            if mode == 'mic' and args.mic_threshold is not None:
                app.config_data['rms_threshold'] = args.mic_threshold
            tested_threshold = app.config_data.get('rms_threshold', .012)
            app.toggle_listening();pump(.7)
            capture=app.capture
            start=time.perf_counter()
            playback=threading.Thread(target=lambda:sc.default_speaker().play(audio,samplerate=16000),daemon=True)
            playback.start()
            done=wait(lambda: bool(app._answer_text) and not app.answer_in_progress.is_set(),seconds=55)
            pump(.3)
            health=dict(capture.metrics)
            transcript=app.practice_data.get('last_nonempty_transcript',app.practice_data.get('transcript',''))
            if app.capture: app.toggle_listening()
            app.config_data['rms_threshold'] = original_threshold
            playback.join(timeout=1)
            report(mode+'_audio_to_answer', complete=done, seconds=time.perf_counter()-start,
                   transcript_words=len(audio_lab.words(transcript)),
                   transcript_errors=audio_lab.edits(audio_lab.words(audio_lab.SAMPLES[0][1]),audio_lab.words(transcript)),
                   accepted_question_words=len(audio_lab.words(app._active_question)),
                   accepted_question_errors=audio_lab.edits(audio_lab.words(audio_lab.SAMPLES[0][1]),audio_lab.words(app._active_question)),
                   answer_chars=len(app._answer_text), widget_matches=app.answer.get('1.0','end-1c') == app._answer_text,
                   health=health, stt_seconds=app.stage_timings.snapshot().get('stt'), error=app.last_error, dropped_questions=app.audio_dropped,
                   tested_rms_threshold=tested_threshold)
        report('overlay', running=app.overlay.process is not None and app.overlay.process.poll() is None,
               visible=app.overlay_visible, paint_seconds=app.stage_timings.snapshot().get('overlay_to_paint'), callback_errors=callback_errors)
        # Leave the actual generated answer visible briefly for UI inspection.
        pump(25)
    finally:
        app._on_close()

failed = [row['check'] for row in rows
          if (row.get('complete') is False and row['check'] != 'injected_connection_failure')
          or row.get('ready') is False or row.get('widget_matches') is False
          or row.get('accepted_question_errors', 0) != 0
          or row.get('running') is False or row.get('callback_errors')]
if failed:
    raise SystemExit('Live checks failed: ' + ', '.join(failed))
