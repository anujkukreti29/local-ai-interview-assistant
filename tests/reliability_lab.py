"""Accelerated synthetic session: real Tk/Qt and workers, mocked inference/audio.

1800 scripted turns represent 30 minutes at one turn/second, not 30 minutes of
wall-clock use. Only counters/resource measurements are saved. No real audio.
"""
import argparse
import ctypes
import gc
import json
from pathlib import Path
import statistics
import subprocess
import sys
import threading
import time
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import InterviewAssistantApp
from ollama_client import OllamaError


def memory():
    class Counters(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
            (n, ctypes.c_size_t) for n in ('peak_ws', 'ws', 'peak_paged', 'paged',
                'peak_nonpaged', 'nonpaged', 'pagefile', 'peak_pagefile', 'private')]
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    counters = Counters(); counters.cb = ctypes.sizeof(counters)
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(kernel.GetCurrentProcess()),
                                            ctypes.byref(counters), counters.cb)
    return dict(working_set_mib=counters.ws/1048576, private_mib=counters.private/1048576)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--turns', type=int, default=1800)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    counts = dict(model_calls=0, model_failures=0, stt_calls=0, stt_failures=0,
                  stale_injected=0, stale_displayed=0, filler_preserved=0, restarts=0,
                  overload_notifications=0, callbacks_failed=0)
    counts['minimizes'] = 0
    peaks = dict(audio=0, questions=0, events=0, held=0)
    samples=[]; gaps=[]; children=[]; started=time.perf_counter(); cpu=time.process_time()
    def stream(client, messages, on_token, on_first_token=None, should_cancel=None, **kwargs):
        counts['model_calls'] += 1
        if counts['model_calls'] % 31 == 0:
            counts['model_failures'] += 1; raise OllamaError('Synthetic connection failure')
        answer = ('Synthetic complete answer. ' * (120 if counts['model_calls'] % 13 == 0 else 2))
        if on_first_token: on_first_token(.001)
        for token in (answer[:12], answer[12:]):
            if should_cancel and should_cancel(): return '', {}
            on_token(token); time.sleep(.001)
        return answer, dict(first_token_seconds=.001, generation_seconds=.002)
    class Transcriber:
        def transcribe(self, audio, **kwargs):
            counts['stt_calls'] += 1
            if counts['stt_calls'] % 17 == 0:
                counts['stt_failures'] += 1; raise RuntimeError('Synthetic Whisper failure')
            return 'What is a Python tuple?'
    def warm(app):
        app.transcriber=Transcriber(); app.events.put(('status', 'Ready'))
    original_popen = subprocess.Popen
    def probe_popen(command, **kwargs):
        return original_popen([command[0], str(Path(__file__).with_name('performance_lab.py')), '--overlay-probe'], **kwargs)
    with patch.object(InterviewAssistantApp, '_warmup', warm), \
            patch('ollama_client.OllamaClient.chat_stream', stream), \
            patch.object(InterviewAssistantApp, '_save_overlay_preferences_later'), \
            patch.object(InterviewAssistantApp, '_save_overlay_preferences'), \
            patch('overlay_bridge.subprocess.Popen', side_effect=probe_popen):
        app=InterviewAssistantApp(); app.withdraw(); app.show_overlay(); children.append(app.overlay.process)
        def callback_error(*args): counts['callbacks_failed'] += 1
        app.report_callback_exception=callback_error
        original_poll=app.overlay.poll
        publish=app.overlay.publish; action=[None]
        def publish_probe(state):
            if action[0]:
                state=dict(state,probe_action=action[0]); action[0]=None
            publish(state)
        app.overlay.publish=publish_probe
        def poll():
            events=original_poll()
            for event in events:
                if event.get('exited') and not app._closed: counts['restarts'] += 1
                if event.get('minimized'): counts['minimizes'] += 1
            return events
        app.overlay.poll=poll
        previous=[time.perf_counter()]
        def heartbeat():
            now=time.perf_counter(); gaps.append(now-previous[0]); previous[0]=now
            app.after(20,heartbeat)
        app.after(20,heartbeat)
        def pump(seconds):
            end=time.perf_counter()+seconds
            while time.perf_counter()<end: app.update(); time.sleep(.002)
        try:
            pump(.6); samples.append(dict(turn=0, **memory()))
            for turn in range(args.turns):
                kind=turn%12
                if kind==0:
                    app._enqueue_question('What is Python?')
                    ident=app.requests.current
                    app._enqueue_question('What is Python?')
                    assert app.requests.current==ident
                elif kind==1:
                    ident=app.requests.current
                    for phrase in ('Yeah, great.', 'Okay.', 'Keep going.', 'Go ahead.', 'Sure.', "That's good."):
                        app._enqueue_question(phrase)
                        assert app.requests.current==ident
                        counts['filler_preserved'] += 1
                elif kind==2:
                    app.set_answer_frozen(True); before=app.answer.get('1.0','end')
                    app._enqueue_question('Tell me about your Mayabu project.')
                    app._enqueue_question('What was the biggest challenge?')
                    pump(.045); assert app.answer.get('1.0','end')==before
                elif kind==3: app.set_answer_frozen(False); app.answer_next_held()
                elif kind==4:
                    for q in ('What is C++?', 'Explain polymorphism.', 'What is SQL?', 'What is a list?'):
                        app._enqueue_question(q)
                elif kind==5:
                    old=app.requests.current; app._enqueue_question('Explain a mutex?')
                    app.events.put(('answer_token',(old,'STALE_SENTINEL'))); counts['stale_injected'] += 1
                elif kind==6:
                    for i in range(12): app._handle_audio(np.zeros(1600),True,(app.capture_session,turn*12+i))
                elif kind==7: app.reload_context()
                elif kind==8:
                    if turn%24==8: action[0]='minimize'
                    else: app.hide_overlay()
                elif kind==9: app.show_overlay()
                elif kind==10: app.clear_all()
                else:
                    app._enqueue_question('Great, can you explain your project?')
                if turn and turn%300==0:
                    app.overlay.close(); app.show_overlay(); children.append(app.overlay.process); counts['restarts'] += 1
                    gc.collect(); samples.append(dict(turn=turn, **memory()))
                for name,value in (('audio',app.audio_queue.qsize()),('questions',app.question_queue.qsize()),
                                   ('events',app.events.qsize()),('held',len(app.deferred_questions))):
                    peaks[name]=max(peaks[name],value)
                pump(.018)
                if 'STALE_SENTINEL' in app._answer_text: counts['stale_displayed'] += 1
                if 'Question missed' in app._overlay_status_text(): counts['overload_notifications'] += 1
                if turn and turn%300==0: print(json.dumps(dict(progress=turn,counts=counts,queues=peaks)),flush=True)
            app.clear_all(); pump(.4); gc.collect(); samples.append(dict(turn=args.turns,**memory()))
            final_queues=dict(audio=app.audio_queue.qsize(),questions=app.question_queue.qsize(),events=app.events.qsize())
            counts['dropped_audio_questions'] = app.audio_dropped
        finally:
            app._on_close()
    time.sleep(.3)
    result=dict(kind='accelerated_mock_session',turns=args.turns,wall_seconds=time.perf_counter()-started,
                cpu_seconds=time.process_time()-cpu,counts=counts,queue_peaks=peaks,final_queues=final_queues,
                memory_samples=samples,heartbeat_median_ms=statistics.median(gaps)*1000,
                heartbeat_p90_ms=sorted(gaps)[int(.9*len(gaps))]*1000,heartbeat_max_ms=max(gaps)*1000,
                overlay_children_exited=all(p.poll() is not None for p in children),
                remaining_backend_workers=sum(t.is_alive() and getattr(getattr(t,'_target',None),'__self__',None) is app for t in threading.enumerate()))
    if args.output: args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result),flush=True)
    assert counts['stale_displayed']==0 and counts['callbacks_failed']==0
    assert result['overlay_children_exited']


if __name__=='__main__': main()
