"""Grounded prose with advisory review; legacy excerpt renderer retained for compatibility."""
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


def qualify_unsupported_denials(answer, facts):
    """Conservative denial guard, not general semantic entailment.

    Unknown experience must not become a categorical negative. Preserve the
    useful remainder and put review details in diagnostics, never source jargon.
    """
    from context_index import words
    negatives = []
    negative_clauses = []
    for clause in re.split(r'(?<=[.!?])\s+|\n', facts):
        if (re.search(r'\b(?:no|never|not|without)\b', clause, re.I)
                and not re.search(r'do not|not (?:confirmed|established|independently verified)|without evidence', clause, re.I)):
            negatives.append(words(clause))
            negative_clauses.append(' '.join(re.findall(r'\w+', clause.lower())))
    retained, removed = [], 0
    for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z])', answer):
        denial = re.search(r"\b(?:I|we)\s+(?:have not|haven.t|did not|didn.t|never)|\b(?:no|not|never)\b", sentence, re.I)
        terms = words(sentence) - set('no not never have had has did used use professionally any there current'.split())
        supported = any(len(terms & source) >= 2 and len(terms & source) / max(len(terms), 1) >= .6 for source in negatives)
        normalized = ' '.join(re.findall(r'\w+', sentence.lower()))
        # A supported negative clause must survive a longer sentence containing
        # additional supported material (for example, 'no field deployment').
        negative_phrases = re.findall(r'\b(?:no|not|never|without) \w+ \w+\b', normalized)
        supported = supported or any(phrase in clause for phrase in negative_phrases for clause in negative_clauses)
        hypothetical = re.search(r'\b(?:would|could|should)\b', sentence, re.I)
        if denial and not supported and not hypothetical:
            removed += 1
        else:
            retained.append(sentence)
    return ' '.join(retained), removed


def generate(client, messages, on_token, *, on_first_token=None,
             should_cancel=lambda: False, max_tokens=None, diagnostics=None):
    evidence = json.loads(messages[-1]['content'])
    if evidence.get('grounding_mode') == 'grounded_response' and not evidence.get('unresolved_reference'):
        started = time.perf_counter()
        source_text = '\n'.join(f['text'] for f in evidence['candidate_facts'])
        from interview_intelligence import claim_warnings
        pending, delivered, warnings = '', [], []
        validation_seconds, qualified, first_visible = 0., 0, None
        def emit(sentence):
            nonlocal validation_seconds, qualified, first_visible
            if should_cancel() or not sentence.strip(): return
            tick = time.perf_counter()
            warnings.extend(claim_warnings(sentence, source_text))
            clean, removed = qualify_unsupported_denials(sentence, source_text)
            qualified += removed
            # Numeric achievements need explicit evidence, not just fluent prose.
            numbers = re.findall(r'\b\d+(?:\.\d+)?%?', clean)
            if re.search(r'\b(?:I|we|my|our)\b', clean) and any(n not in source_text for n in numbers):
                clean = ''
                warnings.append('Withheld unsupported personal number')
            for fact in evidence['candidate_facts']:
                if (fact.get('relationship', '').startswith('prospective employer')
                        and fact['entity'].lower() in clean.lower()
                        and re.search(r"\bI (?:worked|interned|was employed|was an? |built|developed|led)\b", clean, re.I)):
                    clean = ''
                    warnings.append('Withheld employment claim at prospective employer')
            validation_seconds += time.perf_counter() - tick
            if clean.strip():
                chunk = (' ' if delivered else '') + clean.strip()
                if first_visible is None:
                    first_visible = time.perf_counter() - started
                    if on_first_token: on_first_token(first_visible)
                delivered.append(chunk)
                on_token(chunk)
        def receive(token):
            nonlocal pending
            if should_cancel(): return
            pending += token
            # Require trailing whitespace: decimal/version dots never split.
            while True:
                boundary = re.search(r'[.!?](?:["\')])?\s+|\n\n', pending)
                if not boundary: break
                sentence, pending = pending[:boundary.end()], pending[boundary.end():]
                emit(sentence)
            # Bound memory without displaying an unvalidated partial claim.
            if len(pending) > 16000:
                pending = pending[:16000]
        raw, metrics = client.chat_stream(messages, receive,
            should_cancel=should_cancel, max_tokens=max_tokens)
        if should_cancel() or metrics.get('cancelled'):
            return ''.join(delivered), dict(metrics, cancelled=True)
        emit(pending)
        if not delivered:
            emit("Could you clarify which detail you want me to explain?")
        if diagnostics is not None:
            diagnostics.update(qualified_denials=qualified, claim_warnings=list(dict.fromkeys(warnings)),
                               validation_mode='sentence_review')
        metrics.update(validation_seconds=validation_seconds,
                       model_first_token_seconds=metrics.get('first_token_seconds', 0),
                       first_token_seconds=first_visible or 0,
                       first_validated_chunk_seconds=first_visible or 0,
                       visible_chunks=len(delivered))
        return ''.join(delivered), metrics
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
