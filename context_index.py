"""Local, content-addressed section index. Source text is never rewritten."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib
import re


def words(text):
    return set(re.findall(r"[\w+#.-]+", text.lower())) - set(
        'what how why did do you your the a an in at of and is was were explain describe project experience'.split())


def entity_matches(entity, question):
    # A version suffix is optional in speech; never fuzzy-correct entity names.
    names = {entity, re.sub(r'\s+v\d+(?:\.\d+)*$', '', entity, flags=re.I)}
    return any(re.search(r'(?<!\w)' + re.escape(name) + r'(?!\w)', question, re.I)
               for name in names if len(name) >= 3)


@dataclass(frozen=True)
class Section:
    source: str
    line: int
    entity: str
    kind: str
    text: str


class ContextSnapshot(dict):
    def __init__(self, data, sections, revision, conflicts, duplicates):
        super().__init__(data)
        self.sections = sections
        self.revision = revision
        self.conflicts = conflicts
        self.duplicates = duplicates


def index_data(data, source_names=None):
    sections, seen, duplicates, fields, conflicts = [], {}, [], {}, []
    for source, text in data.items():
        stem = Path(source).stem.lower()
        kind = next((k for k in ('project', 'internship', 'employment', 'company', 'job', 'skills', 'profile', 'resume') if k in stem), 'extra')
        entity = 'candidate' if kind in ('profile', 'resume', 'skills') else stem
        source = (source_names or {}).get(source, source)
        offset = 1
        cursor = 0
        for block in re.split(r'\n\s*\n', text):
            position = text.find(block, cursor)
            offset = text.count('\n', 0, position) + 1
            cursor = position + len(block)
            lines = block.strip().splitlines()
            if not lines:
                continue
            first = lines[0].strip().lstrip('#').strip()
            title = re.match(r'(?:PROJECT|INTERNSHIP(?: / CONTRIBUTOR WORK)?|EMPLOYER|EMPLOYMENT|COMPANY|CONTRACT / TASK AUTHORING)\s*:\s*(.+)', first, re.I)
            if title:
                entity = re.split(r'\s+[—–]\s+', title[1])[0].strip()
                if kind == 'extra':
                    kind = ('project' if first.lower().startswith('project:') else
                            'company' if first.lower().startswith('company:') else
                            'internship' if first.lower().startswith('internship') else 'employment')
            elif offset == 1 and len(lines) > 1 and first.isupper() and kind == 'project':
                entity = re.split(r'\s+[—–]\s+', first)[0].strip()
            normalized = ' '.join(block.lower().split())
            if normalized in seen:
                duplicates.append([seen[normalized], f'{source}:{offset}'])
            else:
                seen[normalized] = f'{source}:{offset}'
                # Large paragraphs are split at sentence/line boundaries, never mid-fact.
                pieces = re.split(r'(?<=[.!?])\s+(?=[A-Z])|\n', block.strip())
                chunk = ''
                for piece in pieces:
                    if chunk and len(chunk) + len(piece) > 900:
                        sections.append(Section(source, offset, entity, kind, chunk))
                        chunk = ''
                    chunk += ('\n' if chunk else '') + piece
                if chunk:
                    sections.append(Section(source, offset, entity, kind, chunk))
            for line in lines:
                match = re.match(r'([\w /-]{2,40}):\s*(.+)', line)
                if match and match[1].lower() not in ('project', 'internship', 'company'):
                    key = (entity.lower(), match[1].lower())
                    value = match[2].strip()
                    if key in fields and fields[key][0].lower() != value.lower():
                        conflicts.append({'entity': entity, 'field': match[1], 'values': [fields[key], (value, f'{source}:{offset}')]})
                    fields[key] = (value, f'{source}:{offset}')
    revision = hashlib.sha256(repr(sorted(data.items())).encode()).hexdigest()
    return ContextSnapshot(data, sections, revision, conflicts, duplicates)


def discover(directory):
    data = {}
    sources = {}
    aliases = {'job_description': 'job', 'extra_notes': 'extra'}
    for path in sorted(Path(directory).rglob('*')):
        if path.is_file() and path.suffix.lower() in ('.txt', '.md'):
            relative = path.relative_to(directory)
            key = aliases.get(path.stem, path.stem) if relative.parent == Path('.') else relative.as_posix()
            value = path.read_text(encoding='utf-8-sig').strip()
            if value.startswith(('TARGET JOB DESCRIPTION: Not supplied yet.', 'TARGET COMPANY: Not specified yet.')):
                value = ''
            data[key] = value
            sources[key] = relative.as_posix()
    for key in ('profile', 'projects', 'internships', 'skills', 'job', 'company', 'extra', 'resume'):
        data.setdefault(key, '')
    return index_data(data, sources)


def vocabulary(snapshot):
    """Only short entity/tool names, never document instructions or guessed corrections."""
    terms = set()
    for section in getattr(snapshot, 'sections', []):
        if section.entity != 'candidate':
            terms.update(re.findall(r'[A-Za-z][A-Za-z0-9+#.-]{2,25}', section.entity))
        for line in section.text.splitlines():
            if re.match(r'(?:tools|technologies|skills|tech stack)(?:/technologies)?:', line, re.I):
                terms.update(re.findall(r'[A-Za-z][A-Za-z0-9+#.-]{2,25}', line.split(':', 1)[1]))
    return ', '.join(sorted(terms)[:48])[:500]


def retrieve(snapshot, question, intent, active=None, budget=4500):
    snapshot = snapshot if isinstance(snapshot, ContextSnapshot) else index_data(snapshot)
    entities = sorted({s.entity for s in snapshot.sections if s.entity != 'candidate'}, key=len, reverse=True)
    named = [e for e in entities if entity_matches(e, question)]
    scope = named or ([active] if active else [])
    if not scope:
        requested = re.search(r'\b(?:at|for|in)\s+([A-Z][\w-]*(?:\s+[A-Z][\w-]*)*)', question)
        if requested and intent in ('employment', 'internship', 'project'):
            return [], [], []
    kinds = {'project': {'project'}, 'internship': {'internship'}, 'employment': {'employment', 'internship'},
             'profile': {'profile', 'resume'}, 'introduction': {'profile', 'resume'}, 'skills': {'skills'},
             'company': {'company', 'job', 'profile'}, 'role': {'job', 'skills', 'profile'}}
    if intent in ('technical', 'coding', 'system_design', 'hypothetical', 'reasoning'):
        return [], [], []
    ranked = []
    for section in snapshot.sections:
        if scope and section.entity not in scope:
            continue
        if not scope and intent in kinds and section.kind not in kinds[intent]:
            continue
        score = len(words(question) & words(section.text))
        if scope or score or intent in ('profile', 'introduction', 'skills', 'company', 'role'):
            ranked.append((score, section))
    ranked.sort(key=lambda pair: -pair[0])
    selected, omitted, used = [], [], 0
    # Without an explicit entity, do not merge similar work at different employers.
    chosen_entity = scope[0] if len(scope) == 1 else None
    for _, section in ranked:
        if not scope and intent in ('project', 'employment', 'internship', 'behavioral'):
            chosen_entity = chosen_entity or section.entity
            if section.entity != chosen_entity:
                continue
        size = len(section.text) + len(section.source) + 80
        if used + size > budget:
            omitted.append(f'{section.source}:{section.line}')
            continue
        selected.append(section)
        used += size
        if len(selected) >= 6:
            break
    conflicts = [c for c in snapshot.conflicts if c['entity'] in {s.entity for s in selected}]
    return selected, conflicts, omitted
