"""Conservative context entity repair, only within explicit name slots."""
import re
import json
from pathlib import Path
from difflib import SequenceMatcher
from context_index import entity_matches


def compact(value):
    return re.sub('[^a-z0-9]', '', value.lower())


def phonetic(value):
    value = compact(value).replace('ph','f').replace('ck','k').replace('c','k').replace('q','k')
    return re.sub(r'(.)\1+', r'\1', re.sub('[aeiouy]', '', value))


def resolve_entities(raw, snapshot, active_entity=""):
    entities = sorted({alias.strip() for s in getattr(snapshot,'sections',[]) if s.kind in ('project','company','employment','internship') for alias in s.entity.split(' / ') if len(alias.strip()) >= 4})
    edits=[]
    # Strong syntactic evidence: a project/company slot, not arbitrary nearby words.
    pattern = r'(?P<prefix>\b(?:tell me about|move on to|role at|work at|worked at|project called|company called)\s+)(?P<name>[\w -]{3,45}?)(?=[?.!,]|\s+(?:and|what|how)\b|$)'
    def repair(match):
        name=match['name'].strip()
        if any(entity_matches(e,name) for e in entities):return match[0]
        ranked=[]
        for e in entities:
            spelling=SequenceMatcher(None,compact(name),compact(e)).ratio()
            sound=SequenceMatcher(None,phonetic(name),phonetic(e)).ratio()
            # ASR often confuses labial/dental consonants and inserts rhotics.
            def relaxed(value):
                return phonetic(value).translate(str.maketrans({'b':'p','f':'p','v':'p','d':'t'})).replace('r','')
            relaxed_sound = SequenceMatcher(None,relaxed(name),relaxed(e)).ratio()
            if relaxed_sound == 1 and spelling >= .62:
                sound = max(sound, .96)
            name_parts, entity_parts = name.lower().split(), e.lower().split()
            shared_suffix = len(name_parts) > 1 and len(entity_parts) > 1 and name_parts[-1] == entity_parts[-1]
            strong_phonetic = sound == 1 and shared_suffix and len(compact(name)) >= 6 and spelling >= .7
            if (spelling >= .62 and sound >= .95) or (spelling >= .72 and sound >= .8) or strong_phonetic:
                score = .45*spelling+.55*sound
                if active_entity and entity_matches(active_entity, e):
                    score = min(1., score + .015)
                ranked.append((score,e,.80 if sound >= .95 else .86))
        ranked.sort(reverse=True)
        if not ranked or ranked[0][0] < ranked[0][2] or (len(ranked)>1 and ranked[0][0]-ranked[1][0]<.12):return match[0]
        score,entity,_=ranked[0];edits.append(dict(raw=name,resolved=entity,similarity_score=round(score,3)))
        return match['prefix']+entity
    corrected = re.sub(pattern,repair,raw,flags=re.I)
    # Technical candidates and semantic neighbours come from offline references,
    # never a misspelling-to-answer table. Two exact neighbours are required.
    cards = json.loads(Path(__file__).with_name('technical_knowledge.json').read_text(encoding='utf-8')).get('cards', [])
    tokens = set(re.findall(r"[a-z]+", corrected.lower()))
    candidates = {}
    known_terms = {t.lower() for card in cards for t in card.get("terms", [])}
    for card in cards:
        terms = [t.lower() for t in card.get('terms', []) if re.fullmatch('[a-z]{4,}', t.lower())]
        for term in terms:
            neighbours = (set(terms) - {term}) & tokens
            if len(neighbours) >= 2:
                candidates[term] = neighbours
    def technical(match):
        word = match[0]
        if word.lower() in known_terms: return word
        ranks = sorted(((SequenceMatcher(None, word.lower(), term).ratio(), term) for term in candidates), reverse=True)
        if not ranks or ranks[0][0] < .8 or (len(ranks)>1 and ranks[0][0]-ranks[1][0]<.12): return word
        score, term = ranks[0]
        if SequenceMatcher(None,phonetic(word),phonetic(term)).ratio() < .65: return word
        edits.append(dict(raw=word, resolved=term, similarity_score=round(score,3), evidence=sorted(candidates[term])))
        return term
    corrected = re.sub(r'\b[a-zA-Z]{4,}\b', technical, corrected)
    return corrected, edits
