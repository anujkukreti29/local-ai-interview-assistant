"""Frozen synthetic routing/retrieval evaluation; does not grade generated prose."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from interview_intelligence import understand
from context_index import index_data, retrieve


def evaluate(split):
    cases = json.loads(Path(__file__).with_name('architecture_cases.json').read_text())
    count = Counter()
    failures = []
    timings = []
    for case in cases:
        if case['split'] != split:
            continue
        start = time.perf_counter()
        snapshot = index_data(case['context'])
        d = understand(case['question'], snapshot, case['history'])
        category = case['history'][-1]['category'] if d.intent == 'followup' else d.intent
        selected, _, _ = retrieve(snapshot, d.resolved_reference + ' ' + case['question'], category, d.active_entity)
        actual = {s.entity for s in selected}
        expected = set(case['entities'])
        timings.append(time.perf_counter() - start)
        count['cases'] += 1
        count['intent_correct'] += d.intent == case['intent']
        count['route_correct'] += d.route == case['route']
        generate = {'personal', 'technical', 'hypothetical'}
        count['acceptance_correct'] += (d.route in generate) == (case['route'] in generate)
        count['false_triggers'] += d.route in generate and case['route'] not in generate
        count['missed_questions'] += d.route not in generate and case['route'] in generate
        if expected:
            count['retrieval_cases'] += 1
            count['relevant_retrieved'] += len(actual & expected)
            count['retrieved'] += len(actual)
            count['relevant'] += len(expected)
            count['contaminated_cases'] += bool(actual - expected)
        if case['intent'] == 'followup':
            count['followups'] += 1
            count['resolved'] += d.active_entity in expected and bool(d.resolved_reference)
        if d.intent != case['intent'] or d.route != case['route'] or (expected and actual != expected):
            failures.append({'id':case['id'], 'question':case['question'], 'expected':case['intent'], 'actual':d.intent, 'entities':sorted(actual)})
    return dict(split=split, review='automated synthetic checks only', counts=dict(count),
                intent_accuracy=count['intent_correct']/count['cases'],
                acceptance_accuracy=count['acceptance_correct']/count['cases'],
                retrieval_precision=count['relevant_retrieved']/max(count['retrieved'],1),
                retrieval_recall=count['relevant_retrieved']/max(count['relevant'],1),
                mean_pipeline_ms=1000*sum(timings)/len(timings), failures=failures)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['development','holdout'], default='development')
    args = parser.parse_args()
    print(json.dumps(evaluate(args.split), indent=2))
