"""Validate personal fact selection before anything generated reaches the UI.

Technical answers use the existing streaming transport. Personal answers expose
only exact source excerpts, never unconstrained model prose or inferred claims.
"""
import json
import re
import time


def render_selection(raw, evidence):
    facts = {f['id']: f for f in evidence['candidate_facts']}
    try:
        plan = json.loads(raw)
        if not isinstance(plan, dict) or set(plan) != {'fact_ids', 'missing'}:
            raise ValueError('Expected fact_ids and missing only')
        ids = plan['fact_ids']
        if (not isinstance(ids, list) or len(ids) > 3 or
                any(not isinstance(i, str) or i not in facts for i in ids) or
                type(plan['missing']) is not bool):
            raise ValueError('Invalid fact selection')
    except (ValueError, TypeError):
        return "I couldn't establish that detail from my notes. Please clarify the question or add the missing facts.", {'selection_valid': False, 'used_fact_ids': []}
    if evidence.get('conflicts'):
        # Unequal wording is not proof of a semantic contradiction. Preserve
        # both source versions rather than suppressing all known information
        # or silently choosing one (including incompatible dates/metrics).
        alternatives = []
        used = 0
        for conflict in evidence['conflicts']:
            values = list(dict.fromkeys(v[0] for v in conflict.get('values', [])
                                       if isinstance(v, (list, tuple)) and v and isinstance(v[0], str)))
            if len(values) < 2:
                continue
            text = f"My notes give these descriptions of {conflict.get('field', 'this detail')}: " + ' and '.join(f'“{v}”' for v in values[:2]) + '.'
            if used + len(text) <= 1400:
                alternatives.append(text)
                used += len(text)
        if alternatives:
            return ' '.join(alternatives) + ' I would confirm any differences before combining these entries.', {'selection_valid': True, 'used_fact_ids': [], 'conflict_variants_shown': len(alternatives)}
        return 'My notes contain different descriptions that I need to confirm before answering.', {'selection_valid': True, 'used_fact_ids': [], 'conflict_withheld': True}
    selected = [facts[i] for i in dict.fromkeys(ids)]
    # A description of work does not establish the candidate's motivation,
    # difficulties or learning. Conservatively mark absent requested facets;
    # this is a coverage check, not a general semantic entailment claim.
    question = evidence['current_question'].lower()
    source = ' '.join(f['text'] for f in selected).lower()
    facets = (
        (r'challenge|difficult|hardest|obstacle', r'challenge|difficult|hardest|obstacle|struggled'),
        (r'\blearn|lesson', r'\blearn|lesson'),
        (r'why.*(?:choose|chose|decid)|motivat', r'because|reason|chose|decid|motivat'),
        (r'latency|speedup|performance improvement', r'latency|speedup|performance|milliseconds|\bms\b'),
        (r'salary|revenue|profit', r'salary|revenue|profit'),
    )
    coverage_missing = any(re.search(query, question) and not re.search(support, source)
                           for query, support in facets)
    requested_tool = re.search(r'\b(?:use|used|using)\s+([\w+#.-]+)\s*[?!.]*$', question)
    if requested_tool and requested_tool[1] not in {'it', 'that', 'them', 'this'}:
        coverage_missing = coverage_missing or not re.search(r'(?<!\w)' + re.escape(requested_tool[1]) + r'(?!\w)', source)
    parts = []
    for fact in selected:
        # Preserve the source wording, negations and qualifications together.
        # Do not turn a fragment into a new first-person achievement claim.
        text = re.sub(r'^(?:PROJECT|EMPLOYER|INTERNSHIP|COMPANY|EMPLOYMENT):[^\n]*\n', '', fact['text'], flags=re.I).strip()
        text = ' '.join(text.split())
        entity = fact['entity']
        lead = 'My notes say' if entity == 'candidate' else f'My notes for {entity} say'
        parts.append(f'{lead}: “{text}”')
    if plan['missing'] or coverage_missing or not parts:
        parts.append("The requested detail isn't established in my notes.")
    return ' '.join(parts), {'selection_valid': True, 'used_fact_ids': [f['id'] for f in selected], 'missing_detail': bool(plan['missing'] or coverage_missing or not selected)}


def generate(client, messages, on_token, *, on_first_token=None,
             should_cancel=lambda: False, max_tokens=None, diagnostics=None):
    evidence = json.loads(messages[-1]['content'])
    personal = evidence.get('grounding_mode') == 'fact_selection'
    # The caller owns speech gating and explicit typed/review overrides. Only
    # an unresolved conversational reference needs clarification here.
    if not personal and not evidence.get('unresolved_reference'):
        return client.chat_stream(messages, on_token, on_first_token=on_first_token,
                                  should_cancel=should_cancel, max_tokens=max_tokens)
    started = time.perf_counter()
    if should_cancel():
        return '', {'cancelled': True}
    if not personal:
        answer = 'Which topic or earlier point are you referring to?'
        metrics = {}
    elif not evidence['candidate_facts'] or evidence.get('conflicts'):
        answer, validation = render_selection('{"fact_ids":[],"missing":true}', evidence)
        metrics = {}
        if diagnostics is not None: diagnostics.update(validation)
    else:
        # One short selection call; no second paraphrasing or judge model.
        raw, metrics = client.chat_stream(messages, lambda token: None,
                                          should_cancel=should_cancel,
                                          max_tokens=min(max_tokens or client.max_tokens, 96))
        if should_cancel() or metrics.get('cancelled'):
            return '', dict(metrics, cancelled=True)
        answer, validation = render_selection(raw, evidence)
        if diagnostics is not None: diagnostics.update(validation)
        metrics['selection_first_token_seconds'] = metrics.get('first_token_seconds', 0)
    if should_cancel():
        return '', dict(metrics, cancelled=True)
    elapsed = time.perf_counter() - started
    # Visible latency includes validation, unlike the hidden selector's tokens.
    metrics.update(first_token_seconds=elapsed, first_sentence_seconds=elapsed,
                   generation_seconds=elapsed, limited=False)
    if on_first_token: on_first_token(elapsed)
    on_token(answer)
    return answer, metrics
