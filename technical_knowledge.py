"""Small offline reference index. Notes are facts, never prepared interview answers."""
import json
import re
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def cards():
    return json.loads(Path(__file__).with_name('technical_knowledge.json').read_text(encoding='utf-8'))['cards']


def retrieve_technical(question, limit=2, budget=1050):
    q = ' '.join(question.lower().split())
    ranked = []
    for card in cards():
        matches = [term for term in card['terms'] if re.search(r'(?<!\w)' + re.escape(term) + r'(?!\w)', q)]
        if matches:
            ranked.append((sum(1 + len(t.split()) for t in matches), card))
    ranked.sort(key=lambda item: -item[0])
    selected, used = [], 0
    for _, card in ranked[:limit]:
        fact = {'id': card['id'], 'text': card['text'], 'source': card['source']}
        size = len(json.dumps(fact,ensure_ascii=False).encode())
        if used + size <= budget:
            selected.append(fact)
            used += size
    return selected
