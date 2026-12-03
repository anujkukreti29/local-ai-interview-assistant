"""Opt-in local benchmark. Prints timings only; never saves questions or answers."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ollama_client import OllamaClient
from prompting import build_messages, load_context
from question_processing import clean_interviewer_text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=int, default=2)
    args = parser.parse_args()
    config = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
    client = OllamaClient(config['ollama_model'], temperature=config['temperature'],
                          max_tokens=config['max_answer_tokens'], num_ctx=config['num_ctx'])
    if not client.is_available():
        raise SystemExit('Start Ollama first. No model downloads are performed.')
    context = load_context(ROOT / 'context')
    for run in range(max(1, args.runs)):
        started = time.perf_counter()
        question = clean_interviewer_text('What is the difference between a Python list and a tuple?')
        validation = time.perf_counter() - started
        started = time.perf_counter()
        messages, _ = build_messages(context, question, [])
        selection = time.perf_counter() - started
        answer, metrics = client.chat_stream(messages, lambda _: None)
        print(json.dumps(dict(run=run + 1, validation_ms=validation * 1000,
                              context_ms=selection * 1000,
                              prompt_chars=sum(len(m['content']) for m in messages),
                              complete_sentence=answer.endswith(('.', '?', '!')),
                              **metrics)), flush=True)


if __name__ == '__main__':
    main()
