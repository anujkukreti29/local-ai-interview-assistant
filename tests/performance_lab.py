"""Opt-in local benchmark/evaluation. Saved results contain metrics only, never answers.

The GUI probe runs the real child process and reports first nonempty-answer paint
dispatch. It does not measure physical monitor presentation. No models download.
"""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluation_cases import CASES, BENCHMARK, UNSEEN


def summary(values):
    values = sorted(values)
    if not values:
        return dict(n=0, unavailable=True)
    result = dict(n=len(values), minimum=min(values), median=statistics.median(values), maximum=max(values))
    if len(values) >= 10:
        result['p90'] = values[max(0, int(len(values) * .9 + .999999) - 1)]
    return result


def understanding(split):
    from prompting import build_messages, load_context, retrieval_anchor
    from question_processing import clean_interviewer_text, looks_incomplete
    context = load_context(ROOT / 'context')
    rows = []
    for case in CASES:
        if split != 'all' and case['split'] != split:
            continue
        cleaned = clean_interviewer_text(case['question'])
        decision = 'reject' if not cleaned else ('defer' if looks_incomplete(cleaned) else 'accept')
        history = []
        if case['previous']:
            _, topic = build_messages(context, case['previous'])
            history = [dict(question=case['previous'], answer='Previous answer.', category=topic,
                            retrieval_question=case['previous'])]
        messages, topic = build_messages(context, cleaned, history)
        content = messages[0]['content']
        _, follows = retrieval_anchor(cleaned, history, topic, context)
        row = dict(id=case['id'], split=case['split'], expected=case['decision'], actual=decision,
                   acceptance_ok=decision == case['decision'])
        if case['topic']:
            row.update(topic_ok=topic == case['topic'], expected_topic=case['topic'], actual_topic=topic,
                       context_ok=all(s in content for s in case['required']) and
                                  all(s not in content for s in case['forbidden']))
        if case['previous']:
            row['followup_ok'] = follows == (case['topic'] == 'project') and row['topic_ok'] and row['context_ok']
        rows.append(row)
    totals = {}
    for metric in ('acceptance_ok', 'topic_ok', 'context_ok', 'followup_ok'):
        selected = [r[metric] for r in rows if metric in r]
        totals[metric] = dict(passed=sum(selected), total=len(selected))
    rejected = [r for r in rows if r['expected'] == 'reject']
    totals['rejection'] = dict(passed=sum(r['actual'] == 'reject' for r in rejected), total=len(rejected))
    return dict(kind='understanding', split=split, totals=totals,
                failures=[r for r in rows if any(r.get(k) is False for k in totals)])


def overlay_probe():
    import overlay_window
    original_update = overlay_window.OverlayWindow.update_state
    original_paint = overlay_window.OverlayWindow.paintEvent
    def update(window, state):
        window._probe_id = state.get('probe_id', 0)
        original_update(window, state)
        if state.get('probe_action') == 'minimize':
            window.minimize_overlay()
        window.emit(dict(probe_exposed=window.windowHandle().isExposed() if window.windowHandle() else False,
                         probe_minimized=window.isMinimized()))
    def paint(window, event):
        original_paint(window, event)
        ident = getattr(window, '_probe_id', 0)
        if (window.text.strip() and ident and ident != getattr(window, '_probe_reported', None)
                and window.isVisible() and not window.isMinimized()):
            window._probe_reported = ident
            window.emit(dict(probe_id=ident, probe_first_paint=time.perf_counter()))
    overlay_window.OverlayWindow.update_state = update
    overlay_window.OverlayWindow.paintEvent = paint
    overlay_window.main()


def benchmark(args):
    import requests
    from app import InterviewAssistantApp
    from prompting import build_messages
    if args.baseline_styles:
        raise ValueError('Style-only baselines are incompatible with structured prompts; use architecture_model_lab --baseline.')
    rows = []
    original_popen = subprocess.Popen
    def probe_popen(command, **kwargs):
        return original_popen([command[0], str(Path(__file__).resolve()), '--overlay-probe'], **kwargs)
    with patch.object(InterviewAssistantApp, '_warmup', lambda self: self.events.put(('status', 'Ready'))), \
            patch.object(InterviewAssistantApp, '_save_overlay_preferences_later'), \
            patch.object(InterviewAssistantApp, '_save_overlay_preferences'), \
            patch('overlay_bridge.subprocess.Popen', side_effect=probe_popen):
        app = InterviewAssistantApp()
        app.withdraw()
        app.show_overlay()
        ident = [0]; painted = {}; exposure = {}; publish = app.overlay.publish; poll = app.overlay.poll
        def publish_probe(state):
            publish(dict(state, probe_id=ident[0]))
        def poll_probe():
            events = poll()
            for event in events:
                if 'probe_first_paint' in event:
                    painted[event['probe_id']] = event['probe_first_paint']
                if 'probe_exposed' in event:
                    exposure.update(event)
            return events
        app.overlay.publish = publish_probe
        app.overlay.poll = poll_probe
        def pump(seconds):
            end = time.perf_counter() + seconds
            while time.perf_counter() < end:
                app.update(); time.sleep(.005)
        def run(label, question, iteration, preserve=False):
            if not preserve:
                app.clear_all()
            app.show_overlay()
            pump(.12)
            ident[0] += 1
            messages, category = build_messages(app.context_data, question, app.history if preserve else [])
            started = time.perf_counter(); cpu = time.process_time()
            app.question.delete('1.0', 'end'); app.question.insert('1.0', question)
            app.answer_typed_question()
            done = None
            while time.perf_counter() - started < 150:
                app.update(); time.sleep(.005)
                if not app.answer_in_progress.is_set() and app._answer_text:
                    done = time.perf_counter(); break
                if app.last_error:
                    raise RuntimeError(app.last_error)
            if done is None:
                raise TimeoutError(dict(label=label, status=app.status.get(), answer_chars=len(app._answer_text),
                                        busy=app.answer_in_progress.is_set(), visible=app.overlay_visible,
                                        painted=ident[0] in painted, child=app.overlay.process.poll() if app.overlay.process else None))
            # A final token may precede the worker's completion-status event.
            pump(.08)
            metrics = app.stage_timings.snapshot()
            answer = app._answer_text.strip()
            row = dict(label=label, iteration=iteration, category=category,
                       first_token=metrics.get('first_token_seconds'),
                       first_sentence=metrics.get('first_sentence_seconds'),
                       first_visible=painted.get(ident[0], started) - started if ident[0] in painted else None,
                       exposure=dict(exposure), complete=done-started,
                       backend_cpu_seconds=time.process_time()-cpu,
                       load=metrics.get('load_seconds'), prompt=metrics.get('prompt_seconds'),
                       context_seconds=metrics.get('context'),
                       decode=metrics.get('decode_seconds'), words=len(answer.split()),
                       prompt_chars=sum(len(m['content']) for m in messages),
                       sentence_end=answer.endswith(('.', '?', '!', '```')),
                       limited='token limit' in app.status.get())
            rows.append(row); print(json.dumps(row), flush=True)
            if args.output:
                args.output.parent.mkdir(exist_ok=True, parents=True)
                args.output.write_text(json.dumps(dict(kind='benchmark', complete=False, rows=rows), indent=2), encoding='utf-8')
            if args.review:
                print(json.dumps(dict(review_only=True, label=label, question=question, answer=answer)), flush=True)
        try:
            pump(.8)
            if args.unseen:
                app.ollama.warmup()
                for i, question in enumerate(UNSEEN): run('unseen', question, i+1)
            else:
                for iteration in range(1, args.runs + 1):
                    response = requests.post(app.ollama.base_url + '/api/generate',
                        json=dict(model=app.ollama.model, keep_alive=0), timeout=30)
                    response.raise_for_status(); response.close()
                    if args.primed or args.startup_before:
                        warm_messages, _ = build_messages(app.context_data, BENCHMARK['technical'])
                        app.ollama.warmup(warm_messages[0]['content'] if args.primed else '')
                        run('startup_primed' if args.primed else 'startup_before', BENCHMARK['technical'], iteration)
                        continue
                    run('cold', BENCHMARK['technical'], iteration)
                    run('repeat', BENCHMARK['technical'], iteration)
                    # Fixed alternation reduces the misleading benefit of identical prompts.
                    run('project', BENCHMARK['project'], iteration)
                    run('internship', BENCHMARK['internship'], iteration)
        finally:
            app._on_close()
    aggregate = {}
    for label in dict.fromkeys(row['label'] for row in rows):
        aggregate[label] = {key: summary([r[key] for r in rows if r['label'] == label and r[key] is not None])
                            for key in ('first_token', 'first_visible', 'complete', 'prompt', 'load', 'words')}
    return dict(kind='benchmark', metrics=aggregate, rows=rows)


def warmup_check(args):
    import requests
    from ollama_client import OllamaClient
    from prompting import build_messages, load_context
    config=json.loads((ROOT/'config.json').read_text())
    client=OllamaClient(config['ollama_model'],temperature=config['temperature'],
                        max_tokens=config['max_answer_tokens'],num_ctx=config['num_ctx'])
    messages,_=build_messages(load_context(ROOT/'context'),BENCHMARK['technical'])
    rows=[]
    def resources():
        output=subprocess.check_output(['powershell','-NoProfile','-Command',
            'Get-Process ollama*,llama* | Select-Object Id,CPU,WorkingSet64,PrivateMemorySize64 | ConvertTo-Json -Compress'],text=True)
        value=json.loads(output)
        return value if isinstance(value,list) else [value]
    for iteration in range(args.runs):
        for primed in (False,True):
            response=requests.post(client.base_url+'/api/generate',json=dict(model=client.model,keep_alive=0),timeout=30)
            response.raise_for_status(); response.close()
            before=resources(); started=time.perf_counter()
            client.warmup(messages[0]['content'] if primed else '')
            ready=time.perf_counter()-started
            _,metrics=client.chat_stream(messages,lambda _:None)
            wall=time.perf_counter()-started; after=resources()
            cpu_before={r['Id']:r['CPU'] for r in before}
            row=dict(primed=primed,iteration=iteration+1,ready_seconds=ready,
                     first_token=metrics['first_token_seconds'],complete=metrics['generation_seconds'],
                     startup_plus_answer=wall,
                     ollama_cpu_seconds=sum(r['CPU']-cpu_before.get(r['Id'],0) for r in after),
                     ollama_working_set_mib=sum(r['WorkingSet64'] for r in after)/1048576,
                     ollama_private_mib=sum(r['PrivateMemorySize64'] for r in after)/1048576)
            rows.append(row); print(json.dumps(row),flush=True)
    return dict(kind='warmup_comparison',rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--overlay-probe', action='store_true')
    parser.add_argument('--understanding', choices=['dev', 'holdout', 'final', 'all'])
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--unseen', action='store_true')
    parser.add_argument('--warmup-check', action='store_true')
    parser.add_argument('--primed', action='store_true', help='Measure the first GUI answer after the normal startup preparation')
    parser.add_argument('--startup-before', action='store_true', help='Reproduce the previous model-only startup preparation')
    parser.add_argument('--review', action='store_true', help='Print answers for review; never include them in --output')
    parser.add_argument('--baseline-styles', type=Path, help='Previously captured style strings for controlled A/B comparison')
    parser.add_argument('--output', type=Path, help='Save numeric metrics/case identifiers only')
    args = parser.parse_args()
    if args.overlay_probe:
        overlay_probe(); return
    result = (understanding(args.understanding) if args.understanding else
              warmup_check(args) if args.warmup_check else benchmark(args))
    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
