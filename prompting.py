from __future__ import annotations

import re
from pathlib import Path
from typing import Any


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "about",
    "can", "could", "did", "do", "does", "for", "from", "had", "has",
    "have", "how", "i", "if", "in", "into", "is", "it", "me", "my",
    "of", "on", "or", "our", "so", "tell", "that", "the", "their",
    "this", "to", "was", "we", "were", "what", "when", "where",
    "which", "why", "with", "would", "you", "your",
}


def _read_file(path: Path, max_chars: int = 9000) -> str:
    if not path.exists():
        return ""

    text = path.read_text(encoding="utf-8", errors="ignore").strip()
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    if len(text) > max_chars:
        text = text[:max_chars].rstrip()

    return text


def load_context(context_dir: Path) -> dict[str, str]:
    """Load separated candidate context. Specialized files win over resume.txt."""
    data = {
        "profile": _read_file(context_dir / "profile.txt", 2500),
        "projects": _read_file(context_dir / "projects.txt", 8000),
        "internships": _read_file(context_dir / "internships.txt", 7000),
        "skills": _read_file(context_dir / "skills.txt", 3000),
        "job": _read_file(context_dir / "job_description.txt", 4500),
        "company": _read_file(context_dir / "company.txt", 3000),
        "extra": _read_file(context_dir / "extra_notes.txt", 3500),
        "resume": _read_file(context_dir / "resume.txt", 9000),
    }
    if data["job"].lstrip().startswith("TARGET JOB DESCRIPTION: Not supplied yet."):
        data["job"] = ""
    if data["company"].lstrip().startswith("TARGET COMPANY: Not specified yet."):
        data["company"] = ""
    return data


def _keywords(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9+#.\-]{1,}", text.lower())
    return {
        word.strip(".-")
        for word in words
        if word.strip(".-")
        and word.strip(".-") not in STOPWORDS
        and len(word.strip(".-")) > 1
    }


def _split_blocks(text: str) -> list[str]:
    if not text.strip():
        return []

    raw_blocks = re.split(r"\n\s*\n", text.strip())
    blocks: list[str] = []

    for block in raw_blocks:
        cleaned = "\n".join(
            line.rstrip() for line in block.splitlines() if line.strip()
        ).strip()
        if cleaned:
            blocks.append(cleaned)

    return blocks


def _block_score(block: str, question: str) -> float:
    q_words = _keywords(question) - {
        "project", "projects", "app", "built", "build", "developed",
        "made", "created", "you", "your", "experience", "describe"
    }
    b_words = _keywords(block)

    if not q_words:
        return 0.0

    score = float(len(q_words & b_words) * 3)
    block_lower = block.lower()

    for phrase in re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9+#.\-]*(?:\s+[a-zA-Z][a-zA-Z0-9+#.\-]*){1,3}\b",
        question,
    ):
        phrase_lower = phrase.lower().strip()
        meaningful = _keywords(phrase_lower) - {
            "project", "projects", "app", "built", "build", "developed",
            "made", "created", "you", "your", "experience", "describe"
        }
        if meaningful and len(phrase_lower) >= 5 and phrase_lower in block_lower:
            score += 4.0

    return score


def _retrieve_blocks(
    text: str,
    question: str,
    *,
    max_blocks: int = 2,
    generic_take_first: bool = False,
) -> str:
    blocks = _split_blocks(text)
    if not blocks:
        return ""

    q_words = _keywords(question)
    generic_words = {
        "project", "projects", "internship", "internships", "experience",
        "background", "work", "role", "app", "built", "build",
        "developed", "made", "created", "you", "talk", "explain",
    }
    informative = q_words - generic_words

    if generic_take_first and not informative:
        return "\n\n".join(blocks[:max_blocks])

    ranked = sorted(
        ((_block_score(block, question), index, block)
         for index, block in enumerate(blocks)),
        key=lambda item: (-item[0], item[1]),
    )

    positive = [block for score, _index, block in ranked if score > 0]
    if positive:
        return "\n\n".join(positive[:max_blocks])

    # A specific unmatched subject must not silently become the first project.
    if generic_take_first and not informative:
        return "\n\n".join(blocks[:max_blocks])

    return ""


def _resume_project_fallback(resume: str, question: str) -> str:
    project_like: list[str] = []

    for block in _split_blocks(resume):
        lower = block.lower()
        if "intern" in lower:
            continue
        if any(token in lower for token in (
            "project", "built", "developed", "created", "implemented",
            "application", "system",
        )):
            project_like.append(block)

    return _retrieve_blocks(
        "\n\n".join(project_like),
        question,
        max_blocks=2,
        generic_take_first=True,
    )


def _resume_internship_fallback(resume: str, question: str) -> str:
    internship_like = [
        block
        for block in _split_blocks(resume)
        if any(token in block.lower() for token in (
            "intern", "experience", "employment", "work experience",
        ))
    ]

    return _retrieve_blocks(
        "\n\n".join(internship_like),
        question,
        max_blocks=2,
        generic_take_first=True,
    )


def _named_project_match(question: str, projects_text: str) -> bool:
    if not projects_text.strip():
        return False

    q = question.lower()
    q_words = _keywords(q)

    for line in projects_text.splitlines():
        stripped = line.strip()
        match = re.match(
            r"(?:#+\s*)?(?:project\s*:|\[project\s*:)\s*(.+?)(?:\])?$",
            stripped,
            flags=re.IGNORECASE,
        )
        if not match:
            continue

        name = match.group(1).strip().lower()
        name = re.sub(r"\s*\(prototype\)$", "", name)
        # Titles in projects.txt may contain a descriptive subtitle after an em dash.
        name = re.split(r"\s+[—–]\s+", name, maxsplit=1)[0].strip()
        if len(name) >= 3 and re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", q):
            return True
        name_words = _keywords(name)
        if len(name_words) == 1 and name_words <= q_words:
            return True
        if len(name_words) >= 2:
            distinctive = name_words - {
                "ai", "local", "role", "system", "project", "assistant"
            }
            if (distinctive and distinctive <= q_words
                    and len(name_words & q_words) >= 2):
                return True

    return False


def is_followup_question(question: str) -> bool:
    """Recognize references to the *previous* topic, not every generic question."""
    q = " ".join(question.lower().strip().split()).rstrip("?.!")
    if not q:
        return False
    direct = (
        "tell me more", "elaborate", "can you elaborate", "could you elaborate",
        "what was the challenge", "what were the challenges",
        "what challenges did you face", "what was the biggest challenge",
        "what was the hardest part", "what was the most difficult part",
        "what was most difficult", "how did you solve it", "how did you handle it",
        "what did you learn", "what was your role", "what happened next",
        "how did that work", "how does that work", "what did you do next",
        "what tools did you use", "which tools did you use",
        "how did you build it", "how did you implement it",
        "can you explain that", "why did you choose",
        "what about that", "why is that",
    )
    if any(q.startswith(prefix) for prefix in direct):
        return True
    if q in {"why", "how", "what happened", "and why", "and how"}:
        return True
    words = set(re.findall(r"[a-z]+", q))
    # "how does it work?" is a follow-up, but "what is a stack?" is not.
    if len(words) <= 16 and words.intersection({"that", "those", "them", "previous"}):
        return True
    if len(words) <= 12 and "it" in words and not q.startswith("what is it like"):
        return True
    if q.startswith(("and ", "also ", "what about ")):
        return True
    return False


def _explicit_category(question: str, context: dict[str, str]) -> str | None:
    q = " ".join(question.lower().split())
    q = q.replace('c++', 'cplusplus').replace('c#', 'csharp')

    if any(p in q for p in (
        "tell me about yourself", "introduce yourself",
        "walk me through your resume", "walk me through your background",
        "overview of your background", "tell us about yourself",
        "give me a brief intro", "give me a short intro", "give me an intro",
        "give me your intro", "give me a brief introduction",
        "give me a short introduction", "your introduction",
        "briefly introduce yourself", "quick introduction", "brief intro",
        "short intro", "say a little about yourself",
    )):
        return "introduction"

    if ("project" not in q and re.search(r'\b(?:you|your)\b', q)
            and re.search(r'\b(?:college|university|degree|education|cgpa|graduation|studying)\b', q)):
        return 'profile'

    if "project" not in q and any(p in q for p in (
        "your education", "your degree", "your college", "your university",
        "where do you study", "where are you studying", "what are you studying",
        "your branch", "your cgpa", "your graduation", "will you graduate",
        "did you graduate", "are you a student", "academic background",
        "your hometown", "where are you from", "what year are you in",
        "which year are you in", "still studying",
    )):
        return "profile"

    if any(p in q for p in (
        "why this company", "why our company", "why do you want to join",
        "why do you want this role", "why this role", "why are you interested in this company",
        "why are you interested in this role", "what interests you about this company",
        "what interests you about this role", "what do you know about our company",
        "why should we hire you", "why should i hire you",
    )):
        return "company"

    if _named_project_match(q, context.get("projects", "")):
        return "project"

    if any(p in q for p in (
        "your internship", "during your internship", "internship experience",
        "intern role", "what did you do at", "work experience",
        "professional experience", "previous role", "previous job",
        "at caudal", "at ethara",
    )):
        return "internship"

    # Task authoring and evaluation are documented as professional work, not
    # as an academic project, despite the name "Project Dynamo".
    if any(p in q for p in (
        "terminal-bench", "terminal bench", "harbor", "project dynamo",
        "project thanos", "terminus 2", "coding-agent", "coding agent",
        "benchmark", "verifier", "agent evaluation", "ai evaluation",
        "evaluation environment", "rollout", "rl environment",
        "task author", "task creation", "reward hacking",
        "handshake ai", "rustlabs",
    )):
        return "benchmark"

    if any(p in q for p in (
        "your project", "your projects", "a project", "the project",
        "college project", "academic project", "personal project",
        "final year project", "capstone", "project you", "project did you",
        "project have you", "project you've", "project you have",
    )):
        return "project"

    if any(p in q for p in (
        "your skills", "your tech stack", "technologies have you used",
        "technologies do you know", "languages are you comfortable",
        "programming languages do you know", "frameworks have you used",
        "tools have you used",
    )):
        return "skills"

    if any(p in q for p in (
        "tell me about a time", "describe a time", "give me an example of",
        "challenge you faced", "difficult situation", "conflict", "teamwork",
        "leadership", "failure", "mistake", "your strength", "your weakness",
        "greatest weakness", "greatest strength", "biggest weakness", "biggest strength",
        "deadline", "pressure", "disagreement", "achievement", "proud of",
    )):
        return "behavioral"

    if any(p in q for p in (
        "write code", "write a program", "implement", "solve this", "leetcode",
        "time complexity", "space complexity", "linked list", "binary tree",
        "binary search", "dynamic programming", "sliding window", "two pointer",
        "hash map", "hashmap", "stack", "queue", "recursion", "backtracking",
        "algorithm for",
    )):
        return "coding"

    if any(p in q for p in (
        "estimate", "probability", "logic puzzle", "reasoning question",
        "suppose that", "assume that", "what would happen if",
    )):
        return "reasoning"
    if (not re.search(r'\b(?:you|your|project|internship)\b', q)
            and re.search(r'\b(?:python|cplusplus|csharp|oop|inheritance|polymorphism|encapsulation|'
                          r'abstraction|sql|database|normalization|transaction|index|'
                          r'list|tuple|dictionary|mutex|thread|process|http|api)\b', q)):
        return 'technical'
    return None


def classify_question(
    question: str,
    context: dict[str, str],
    history: list[dict[str, Any]] | None = None,
) -> str:
    if history and re.fullmatch(r'how did you (?:build|implement) (?:it|that)[?.! ]*', question.lower()):
        return str(history[-1].get('category') or 'technical')
    if history and re.search(r'\b(?:why|how) did you (?:choose|select|pick) (?:that|this|the) '
                             r'(?:(?:tech|technology) )?stack\b', question.lower()):
        return str(history[-1].get('category') or 'technical')
    explicit = _explicit_category(question, context)
    if explicit:
        return explicit
    if history and is_followup_question(question):
        previous = str(history[-1].get("category", ""))
        if previous:
            return previous
    return "technical"


def retrieval_anchor(question, history, category, context):
    """Carry a topic reference forward, but never merge an explicitly named new topic."""
    related = bool(history) and is_followup_question(question) and history[-1].get('category') == category
    if category == 'project' and _named_project_match(question, context.get('projects', '')):
        related = False
    if category == 'internship' and re.search(r'\b(?:at|for)\s+[A-Z][\w-]+', question):
        related = False
    if related:
        previous = history[-1]
        return (str(previous.get('retrieval_question') or previous.get('question') or '')
                + ' ' + question)[-800:], True
    return question, False


def _selected_context(
    category: str,
    question: str,
    context: dict[str, str],
) -> str:
    profile = context.get("profile", "").strip()
    projects = context.get("projects", "").strip()
    internships = context.get("internships", "").strip()
    skills = context.get("skills", "").strip()
    job = context.get("job", "").strip()
    company = context.get("company", "").strip()
    extra = context.get("extra", "").strip()
    resume = context.get("resume", "").strip()

    sections: list[str] = []

    if category == "project":
        is_academic = bool(re.search(r"\b(college|academic|final.year|capstone)\b", question, re.I))
        project_source = projects
        if is_academic:
            # Do not mislabel personal projects as university coursework.
            project_source = "\n\n".join(
                block for block in _split_blocks(projects)
                if re.search(r"\b(academic|college|capstone|final.year)\b", block, re.I)
                and not re.search(r"\bnot (?:an? )?(?:academic|college)\b", block, re.I)
            )
        # A specific named question must match a named block (not first block).
        selected = _retrieve_blocks(
            project_source,
            question,
            max_blocks=1,
            generic_take_first=not is_academic,
        )
        if not selected and not projects and not is_academic:
            selected = _resume_project_fallback(resume, question)

        if selected:
            selected = "\n".join(
                line for line in selected.splitlines()
                if not line.lstrip().lower().startswith("if asked about")
            )
            sections.append(
                "PROJECT CONTEXT — use only this for personal project facts:\n" + selected
            )
        else:
            sections.append(
                "PROJECT CONTEXT:\nNo verified matching project facts are available. "
                "Do not call a personal project an academic project, substitute an "
                "internship, or invent details. If necessary, say the exact "
                "academic project is not in your notes and offer a personal project."
            )

    elif category == "benchmark":
        selected = _retrieve_blocks(
            internships, question, max_blocks=2, generic_take_first=False
        )
        if not selected:
            selected = "\n\n".join(
                b for b in _split_blocks(internships)
                if any(term in b.lower() for term in (
                    "terminal-bench", "benchmark", "evaluation", "harbor", "thanos"
                ))
            )[:2800]
        if selected:
            sections.append("VERIFIED AI EVALUATION / BENCHMARK EXPERIENCE:\n" + selected)
        else:
            sections.append("NO VERIFIED BENCHMARK EXPERIENCE LOADED; do not invent any.")

    elif category == "profile":
        if profile:
            # Avoid unrelated projects/benchmark work in basic education answers.
            facts = "\n".join(
                line for line in profile.splitlines()
                if line.startswith(("NAME:", "EDUCATION:"))
            )
            sections.append("FACTUAL EDUCATION AND PROFILE:\n" + (facts or profile))
        elif resume:
            sections.append("EDUCATION FROM RESUME:\n" + resume[:1200])

    elif category == "internship":
        selected = _retrieve_blocks(
            internships,
            question,
            max_blocks=1,
            generic_take_first=True,
        )
        if not selected:
            selected = _resume_internship_fallback(resume, question)

        if selected:
            sections.append(
                "INTERNSHIP / WORK CONTEXT — use only this for work facts:\n" + selected
            )
        else:
            sections.append(
                "INTERNSHIP CONTEXT:\nNo internship-specific facts are loaded. "
                "Do not invent them."
            )

    elif category == "skills":
        if skills:
            sections.append("SKILLS CONTEXT:\n" + skills)
        elif profile:
            sections.append("PROFILE CONTEXT:\n" + profile)

    elif category == "company":
        if profile:
            sections.append("MY SHORT PROFILE:\n" + profile)
        if job:
            sections.append("ROLE / JOB DESCRIPTION:\n" + job)
        if company:
            sections.append("COMPANY NOTES:\n" + company)
        if skills:
            sections.append("RELEVANT SKILLS:\n" + skills)

    elif category == "introduction":
        if profile:
            sections.append("MY SHORT PROFILE:\n" + profile)

        project = _retrieve_blocks(
            projects,
            question,
            max_blocks=1,
            generic_take_first=True,
        )
        internship = _retrieve_blocks(
            internships,
            question,
            max_blocks=1,
            generic_take_first=True,
        )

        if project:
            sections.append("ONE PROJECT I CAN MENTION:\n" + project)
        if internship:
            sections.append("ONE EXPERIENCE I CAN MENTION:\n" + internship)
        if skills:
            sections.append("KEY SKILLS:\n" + skills)
        if not sections and resume:
            sections.append("RESUME SUMMARY SOURCE:\n" + resume[:3500])

    elif category == "behavioral":
        project = _retrieve_blocks(
            projects,
            question,
            max_blocks=1,
            generic_take_first=False,
        )
        internship = _retrieve_blocks(
            internships,
            question,
            max_blocks=1,
            generic_take_first=False,
        )

        if profile:
            sections.append("MY PROFILE:\n" + profile)
        if project:
            sections.append("RELEVANT PROJECT EXAMPLE:\n" + project)
        if internship:
            sections.append("RELEVANT WORK EXAMPLE:\n" + internship)
        if extra:
            selected_extra = _retrieve_blocks(
                extra,
                question,
                max_blocks=1,
                generic_take_first=False,
            )
            if selected_extra:
                sections.append("EXTRA FACTUAL NOTES:\n" + selected_extra)

    return "\n\n".join(section for section in sections if section.strip())


def _style_rules(category: str) -> str:
    common = """
Give only the answer to say aloud. Answer the exact question directly in simple,
natural English and short, complete sentences. No assistant preamble ("Certainly",
"Here's", "The user"), headings, or reasoning commentary. Use first person for
personal experience and only the selected facts; never invent achievements,
metrics, employers or projects, or substitute unrelated experience for missing facts.
Aim for 40-80 words, or 90-120 for a requested one-minute answer. Cover every part
of the question without cutting sentences. Use an example only when it helps.
""".strip()

    category_rules = {
        "project": """
This is a PROJECT question. Stay on the project only. Do not switch to an
internship, benchmark-task-author role, AI evaluation work, or another project
unless that experience is explicitly present in PROJECT CONTEXT or the
interviewer explicitly asks for it.

Speak in first person: what I built, why I built it, my role, the stack, a real
challenge, and the result — but only when those facts are present.
""",
        "internship": """
This is an INTERNSHIP / WORK-EXPERIENCE question. Stay on the selected work
context. Speak in first person and keep the answer practical and conversational.
""",
        "profile": """
This asks about my education or personal background. Use only the loaded
education/profile facts. Preserve the student or graduate status in those facts.
Do not invent dates, degrees, or grades.
""",
        "benchmark": """
This question is about coding-agent benchmarking, AI evaluation, or verifiers.
Use the factual professional experience provided, not an unrelated college
project. For "how would you" questions, give a clear, practical sequence.
Never invent a past incident, metric or accepted task count.
""",
        "skills": """
This is a skills question. Mention only skills present in SKILLS CONTEXT. Keep
it direct; do not turn it into a long life story.
""",
        "company": """
This is a company/role-fit question. Connect my actual background to the role
and company in a natural first-person answer. Avoid generic praise and corporate
buzzwords.
""",
        "introduction": """
This is an introduction question. Give a smooth spoken overview: who I am, the
most relevant experience/project, a few core skills, and what I am looking for.
Do not list everything on the resume.
""",
        "behavioral": """
This is a behavioral question. Use one relevant factual example when available.
Keep the STAR structure implicit and conversational rather than naming
Situation/Task/Action/Result.
""",
        "coding": """
This is a coding/DSA question. Give the approach first, then time and space
complexity. Provide code only if the interviewer asks to implement or write it.
""",
        "reasoning": """
This is a reasoning question. Give the conclusion and a concise explanation.
Do not expose hidden chain-of-thought.
""",
        "technical": """
This is a technical/theory question. Give the direct answer first, then the key
difference or a small example. Do not inject resume or internship experience
unless the interviewer specifically asks for my experience.
Be precise about language-specific behavior; qualify claims that are not universal.
""",
    }

    return common + "\n\n" + category_rules.get(
        category, category_rules["technical"]
    ).strip()


def build_messages(
    context: dict[str, str],
    question: str,
    history: list[dict[str, Any]] | None = None,
    *,
    history_turns: int = 1,
) -> tuple[list[dict[str, str]], str]:
    history = history or []

    category = classify_question(question, context, history)
    retrieval_question, is_followup = retrieval_anchor(question, history, category, context)
    selected = _selected_context(category, retrieval_question, context)

    system_parts = [_style_rules(category)]
    if selected:
        system_parts.append("SELECTED FACTUAL CONTEXT:\n" + selected)

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": "\n\n".join(system_parts),
        }
    ]

    # Carry history only for actual follow-ups. This prevents old internship
    # content from leaking into a new project or technical question.
    if is_followup and history[-1].get("category") == category:
        usable = []
        for turn in reversed(history[-max(1, history_turns):]):
            if turn.get('category') != category:
                break
            if category in ('project', 'internship') and _selected_context(
                    category, turn.get('retrieval_question') or turn.get('question', ''), context) != selected:
                break
            usable.append(turn)
        for turn in reversed(usable):
            previous_q = str(turn.get("question", "")).strip()
            previous_a = str(turn.get("answer", "")).strip()

            if previous_q and previous_a:
                messages.append({"role": "user", "content": previous_q})
                messages.append({"role": "assistant", "content": previous_a})

    messages.append({"role": "user", "content": question.strip()})
    return messages, category
