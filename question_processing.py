"""Pure, testable question cleanup and speech-segment stitching.

No network, audio capture, GUI state or persistent transcripts.
"""
from __future__ import annotations

import re

_META_PHRASES = {
    "okay", "ok", "sure", "got it", "alright", "all right", "great",
    "perfect", "right", "cool", "nice", "yes", "yeah", "yep",
    "good", "very good", "sounds good", "thank you", "thanks",
    "understood", "makes sense", "that makes sense", "let's move on",
    "lets move on", "moving on", "hello", "are you there",
    "can you hear me", "could you hear me", "did you hear me",
    "did you hear that", "are you able to hear me", "should i repeat",
    "should i ask again", "do you want me to repeat", "shall i repeat",
    "i can't hear you", "i cannot hear you", "i'm not able to hear you",
    "im not able to hear you", "there is no response",
    "go ahead", "keep going", "go on", "carry on", "please continue",
    "continue", "you can continue", "you can go ahead",
}
_FILLERS = (
    "got it", "all right", "sounds good", "thank you", "understood",
    "alright", "perfect", "okay", "sure", "great", "right", "cool",
    "nice", "yeah", "good", "thanks", "yes", "ok",
)
_META_PREFIX = re.compile(
    r"^\s*(?:(?:can|could|did) you hear me|are you there|"
    r"(?:should|shall) i repeat|did you hear that)\s*[?.!,;:]+\s*",
    re.I,
)


# Phrases that mean "I am listening" rather than "answer a new question".
# A sequence of these phrases ("yeah, great, keep going") is also filler.
# Do not include open-ended question fragments like "explain" or "tell me".
_BACKCHANNELS = (
    "thank you", "thanks", "that makes sense", "makes sense", "sounds good",
    "all right", "alright", "very good", "well done", "good job", "nice job", "nice work",
    "thats great", "that is great", "thats good", "that is good",
    "you can go ahead", "you can continue", "please go ahead",
    "please continue", "keep going", "go ahead", "carry on", "go on",
    "uh huh", "mm hmm", "yeah", "yea", "ya", "yah", "yep", "yup",
    "yes", "sure", "okay", "ok", "all good", "thats fine", "fantastic",
    "great", "perfect", "right", "nice", "good", "cool", "fine",
    "exactly", "absolutely", "please", "just", "continue", "hello", "hi",
)
_BACKCHANNEL_TOKENS = tuple(tuple(phrase.split()) for phrase in _BACKCHANNELS)


def _all_backchannels(normalized: str) -> bool:
    """Match entire acknowledgement, never just a prefix of a question."""
    words = normalized.replace("'", '').split()
    if not words or len(words) > 16:
        return False
    reachable = {0}
    for offset in range(len(words)):
        if offset not in reachable:
            continue
        for phrase in _BACKCHANNEL_TOKENS:
            end = offset + len(phrase)
            if tuple(words[offset:end]) == phrase:
                reachable.add(end)
    return len(words) in reachable


def normalize_phrase(text: str) -> str:
    text = text.lower().replace("’", "'")
    # These are different technical subjects, not punctuation variants of C.
    text = re.sub(r'\bc\+\+', 'cplusplus', text)
    text = re.sub(r'\bc#', 'csharp', text)
    text = re.sub(r"[^a-z0-9'\s]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def is_meta_only(text: str) -> bool:
    normalized = normalize_phrase(text)
    if normalized in _META_PHRASES or _all_backchannels(normalized):
        return True
    return bool(re.fullmatch(
        r"(?:(?:hello|hi|okay|ok|sorry) )?(?:can|could|did) you hear me(?: now)?",
        normalized,
    ))


def clean_interviewer_text(text: str) -> str:
    text = " ".join((text or "").split()).strip()
    if not text:
        return ""
    # Strip "Can you hear me?" only if a real question follows it.
    text = _META_PREFIX.sub("", text)
    if is_meta_only(text):
        return ""
    for _ in range(6):
        old = text
        for filler in _FILLERS:
            text = re.sub(
                rf"^\s*{re.escape(filler)}\b[\s,.;:!?\-–—]+",
                "", text, count=1, flags=re.I,
            ).strip()
            if text != old:
                break
        if text == old:
            break
    text = re.sub(r"^\s*(?:so|well|now)\s*[,;:]+\s*", "", text, flags=re.I).strip()
    return "" if not text or is_meta_only(text) else text


def looks_incomplete(text: str) -> bool:
    stripped = text.strip()
    n = normalize_phrase(stripped)
    if not n:
        return True
    if n in {'why', 'how', 'and why', 'and how'}:
        return False
    # A question can end with a preposition: "Which year are you in?"
    if (stripped.endswith('?') and len(n.split()) > 3
            and n.startswith(('what ', 'which ', 'who ', 'where '))
            and n.split()[-1] in {'in', 'for', 'of', 'with', 'about', 'from'}):
        return False
    endings = (
        "and", "or", "but", "because", "so", "then", "about",
        "regarding", "with", "without", "if", "when", "where", "which",
        "what", "why", "how", "can you", "could you", "would you",
        "tell me", "explain", "describe", "walk me through", "talk about",
        "give me", "what about", "how about", "the", "a", "an", "to",
        "for", "of", "in", "did you", "does it", "is it", "are you",
        "do you", "have you", "would it", "should we", "between", "versus",
        "compared to", "is", "are", "was", "were",
    )
    if any(n == word or n.endswith(" " + word) for word in endings):
        return True
    if stripped.endswith('?') or re.match(r'^(?:(?:briefly|please) )?(?:explain|describe|define|compare|introduce)\s+\S+', n):
        return False
    if len(n.split()) <= 3 and not n.startswith(("why ", "what ", "how ", "which ")):
        return True
    return False


def merge_segments(segments: list[str], new_segment: str) -> list[str]:
    """Avoid duplicated overlap between final utterance transcriptions.

    The caller keeps complete speech chunks as separate strings; only the join
    overlap is removed. This avoids using rolling partial transcripts as truth.
    """
    text = " ".join(new_segment.split()).strip()
    if not text:
        return list(segments)
    if not segments:
        return [text]
    result = list(segments)
    previous = result[-1]
    if normalize_phrase(previous) == normalize_phrase(text):
        return result
    a, b = previous.split(), text.split()
    a_norm = [normalize_phrase(w) for w in a]
    b_norm = [normalize_phrase(w) for w in b]
    for size in range(min(len(a_norm), len(b_norm)), 1, -1):
        if a_norm[-size:] == b_norm[:size]:
            if size == len(b):
                return result
            result.append(" ".join(b[size:]))
            return result
    if a_norm[-1:] == b_norm[:1] and b_norm[0] in {
        "the", "a", "an", "to", "and", "or", "is", "in", "on", "of"
    }:
        result.append(" ".join(b[1:]))
    else:
        result.append(text)
    return result


def prepared_introduction(question: str, context: dict[str, str]) -> str | None:
    """Instant, factual intro for common short introduction requests.

    Only available when the profile explicitly contains the required facts.
    Different/personalized interview prompts still go to Ollama.
    """
    q = normalize_phrase(question)
    prompts = (
        "tell me about yourself", "introduce yourself", "your introduction",
        "give me a brief intro", "give me a short intro", "give me an intro",
        "give me your intro", "give me a brief introduction",
        "give me a short introduction", "briefly introduce yourself",
        "quick introduction", "brief intro", "short intro",
        "say a little about yourself", "tell us about yourself",
    )
    if not any(phrase in q for phrase in prompts):
        return None
    if any(phrase in q for phrase in (
        "specifically", "focus on", "in detail", "two minutes", "three minutes",
        "walk me through", "resume", "your project", "your experience",
        "this company", "this role", "this job", "for the job",
        "for the role", "for an internship", "one minute", "60 seconds",
        " and ", " also ",
    )):
        return None

    profile = context.get("profile", "")
    fields: dict[str, str] = {}
    for line in profile.splitlines():
        key, separator, value = line.partition(":")
        if separator:
            fields[key.strip().upper()] = value.strip()

    name = fields.get("NAME", "")
    education = fields.get("EDUCATION", "")
    work = fields.get("MAIN EXPERIENCE", "")
    strengths = fields.get("TECHNICAL STRENGTHS", "")
    if not all((name, education, work, strengths)):
        return None
    if not re.fullmatch(r"[a-zA-Z][a-zA-Z .'-]{1,80}", name):
        return None

    graduation = re.search(r"graduating in\s+(20\d{2})", education, re.I)
    # The immediate version should be used only for the clearly verified student
    # profile structure. If these facts aren't present, use normal generation.
    if not graduation or not re.search(r"\bB\.?Tech\b", education, re.I):
        return None
    branch = re.search(r"Computer Science and Design", education, re.I)
    if not branch:
        return None
    if not re.search(r"AI|evaluation|coding.agent|benchmark", work, re.I):
        return None
    tools = [tool for tool in ("Python", "Docker", "Git")
             if re.search(rf"\b{tool}\b", strengths)]
    if not tools:
        return None
    tools_sentence = ", ".join(tools[:-1]) + (" and " if len(tools) > 1 else "") + tools[-1]
    return (
        f"Hi, I'm {name}. I'm currently pursuing my B.Tech in Computer "
        f"Science and Design, and I'll graduate in {graduation.group(1)}. "
        f"I've gained practical experience in AI evaluation and coding-agent "
        f"benchmarks, including testing technical tasks and checking their "
        f"results. I work with tools like {tools_sentence}, and I'm "
        f"interested in growing further in AI engineering and software development."
    )


def speech_intent(text: str) -> str:
    """Conservative local gate; uncertain speech remains available for review."""
    n = normalize_phrase(text)
    if re.fullmatch(r"(?:are you (?:there|writing|ready|following)|(?:can|could) you (?:hear me|see my screen))(?: now)?", n):
        return 'checkin'
    cleaned = clean_interviewer_text(text)
    n = normalize_phrase(cleaned)
    if not n or n in {'take your time', 'one second', 'just checking'}:
        return 'acknowledgement'
    if looks_incomplete(cleaned):
        return 'incomplete'
    if re.match(r"^(?:(?:please|briefly|and) )?(?:write|implement|what|why|how|which|who|where|when|explain|describe|define|compare|introduce|tell|give|walk|can|could|would|do|did|have|is|are|should)\b", n):
        return 'question'
    if re.match(r"^(?:i|we|he|she|they|it|the|my|our|this|that)\b", n) and not cleaned.endswith('?'):
        return 'background'
    return 'uncertain'
