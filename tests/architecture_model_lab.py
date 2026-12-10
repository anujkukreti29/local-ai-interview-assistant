"""Opt-in local model evaluations using fictional facts; never loads personal context."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from context_index import index_data
from interview_intelligence import understand
from ollama_client import OllamaClient
from prompting import build_messages
from answer_engine import generate

CONTEXT = {
    'profile': 'NAME: Mira Sen\nEDUCATION: MSc in Physics',
    'projects': 'PROJECT: Lantern\nBuilt a Python sensor parser. Result: 18 malformed records detected in a synthetic fixture.\n\nPROJECT: Delta\nBuilt a SQL reporting service. Result: 4 slow queries identified.',
    'internships': 'EMPLOYER: Cedar Labs\nBuilt Docker test environments. No production deployment.',
    'skills': 'Python, SQL, Docker',
}
QUESTIONS = [
    'How did you use Docker at Cedar Labs?',
    'How would you use Docker to make a test repeatable?',
    'Explain SQL transactions and isolation tradeoffs.',
    'What did you build in your Lantern project?',
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, help='Optional pre-change prompting.py snapshot')
    parser.add_argument('--suite', choices=['comparison', 'domains', 'conversation'], default='comparison')
    args = parser.parse_args()
    builders = [('after', build_messages)]
    if args.baseline:
        spec = importlib.util.spec_from_file_location('baseline', args.baseline)
        baseline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(baseline)
        builders.insert(0, ('before', baseline.build_messages))
    config = json.loads((ROOT / 'config.json').read_text())
    client = OllamaClient(config['ollama_model'], temperature=config['temperature'],
                          max_tokens=config['max_answer_tokens'], num_ctx=config['num_ctx'])
    cases = [{'question': q} for q in QUESTIONS]
    context = index_data(CONTEXT)
    if args.suite == 'domains':
        cases = json.loads(Path(__file__).with_name('architecture_answer_cases.json').read_text())
        context = {}
    elif args.suite == 'conversation':
        cases = [{'question': q} for q in [
            'Tell me about your Lantern project', 'What was the biggest challenge?',
            'What about your Delta project?', 'What is a SQL transaction?',
            'Please open that folder', 'Can you hear me?',
        ]]
    histories = {phase: [] for phase, _ in builders}
    for case in cases:
        question = case['question']
        for phase, build in builders:
            history = histories[phase] if args.suite == 'conversation' else []
            decision = understand(question, context, history)
            if args.suite == 'conversation' and decision.route not in ('personal', 'technical', 'hypothetical'):
                print(json.dumps(dict(**case, phase=phase, route=decision.route, generated=False)), flush=True)
                continue
            messages, category = build(context, question, history)
            started = time.perf_counter()
            first_callback = []
            def on_token(_token):
                if not first_callback:
                    first_callback.append(time.perf_counter() - started)
            answer, metrics = (client.chat_stream(messages, on_token, should_cancel=lambda: False)
                               if phase == 'before' else
                               generate(client, messages, on_token, should_cancel=lambda: False))
            print(json.dumps(dict(**case, phase=phase, category=category, answer=answer,
                                  first_callback_seconds=first_callback[0] if first_callback else None,
                                  **metrics)), flush=True)
            history.append(dict(question=question, answer=answer, category=category,
                                active_entity=decision.active_entity,
                                retrieval_question=(decision.resolved_reference + ' ' + question).strip()))
            histories[phase] = history[-4:]


if __name__ == '__main__':
    main()
