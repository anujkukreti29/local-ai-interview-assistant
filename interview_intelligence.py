"""Bounded reference resolution and inexpensive, state-aware response routing."""
from dataclasses import dataclass, asdict
import re
from question_processing import speech_intent, clean_interviewer_text
from context_index import index_data, ContextSnapshot, entity_matches


@dataclass
class Decision:
    intent: str
    route: str
    confidence: float
    reason: str
    active_entity: str = ''
    resolved_reference: str = ''
    unresolved_reference: str = ''

    def diagnostics(self):
        return asdict(self)


def understand(question, context, history=()):
    q = (clean_interviewer_text(question) or question).lower().strip()
    q = re.sub(r'^(?:hi|hello)\s+(?=give|tell|explain|describe)', '', q)
    snapshot = context if isinstance(context, ContextSnapshot) else index_data(context)
    named = [s for s in snapshot.sections if s.entity != 'candidate' and
             entity_matches(s.entity, q)]
    named.sort(key=lambda s: min((q.find(alias.lower()) for alias in s.entity.split(' / ') if alias.lower() in q), default=len(q)))
    entity = named[0].entity if named else ''
    def result(intent, route='personal', confidence=.9, reason='Linguistic pattern and context'):
        return Decision(intent, route, confidence, reason, entity)
    if re.match(r'^(?:please |can you |could you )?(?:open|show|share|navigate|switch|run|demonstrate)\b', q) and not re.search(r'\b(?:explain|how|why)\b', q):
        return result('demonstration', 'action')
    explicit_subject = re.search(r'^(?:(?:can|could) you )?tell me about ([^?.!]+)', q)
    if not named and explicit_subject and re.search(r'\b(?:application|project|platform)\b', q) and not re.search(r'\b(?:yourself|your projects|a project|your project)\b', explicit_subject[1]):
        decision = result('uncertain', 'hold', .4, 'Unrecognized project subject; do not substitute professional work')
        decision.unresolved_reference = explicit_subject[1][:80]
        return decision
    gate = speech_intent(q)
    if gate != 'question' and not ((named and re.search(r'\b(?:what|why|how|tell|describe|explain|walk)\b', q)) or re.search(r'\b(?:suppose|explain|what is|how would)\b', q)):
        return result({'checkin': 'communication_check', 'background': 'unrelated'}.get(gate, gate),
                      {'checkin': 'preserve', 'acknowledgement': 'ignore', 'incomplete': 'wait', 'background': 'ignore'}.get(gate, 'hold'), .8)
    if re.search(r'\b(?:have you|did you)\b', q) and re.search(r'\b(?:would you|if not)\b', q):
        return result('skills', 'personal')
    reference = re.search(
        r'\b(?:that project|that company|that as a|it as a|its architecture|its product|your approach|your previous work|the earlier approach|the previous run|that different|that folder|previous task|first approach|earlier decision|second run|'
        r'this tool|that tool|mentioned earlier|(?:it|that|those|them)(?:[?!. ]*$| '
        r'(?:again|work|works|stack|approach|decision|achieve|achieved|use|used)\b))', q)
    brief = q.rstrip('?.! ') in ('why', 'how', 'tell me more', 'can you elaborate', 'what was the biggest challenge', 'what was the most difficult part', 'what was the hardest part', 'what did you learn')
    if re.search(r'^(?:and )?(?:what is|what are|how does|how do|what about) (?:a |an |the )?[a-z]+', q) and not re.search(r'\b(?:it|that|this|your|its)\b', q):
        reference = None
    # In a compound question, "it/that" can refer to the subject introduced
    # in this same question, rather than a missing earlier conversation turn.
    if re.search(r'^(?:what (?:is|are)|(?:can|does|do|will) (?:a|an|the))\s+(?!it\b|that\b|this\b|those\b|them\b|your\b)\w+', q):
        reference = None
    if re.search(r'\b(?:interested in|align with|this role|this job)\b', q):
        return result('company')
    if re.match(r'(?:can you |could you )?(?:explain|describe) (?!it\b|that\b|this\b|your\b|its\b)\w+', q):
        reference = None
    if (reference or brief) and not named:
        previous = history[-1] if history else {}
        if previous and not previous.get('active_entity') and re.search(r'\b(?:that project|that company|its architecture)\b', q):
            decision = result('uncertain', 'hold', .35, 'Project/company reference has no resolved entity')
            decision.unresolved_reference = question
            return decision
        if previous:
            decision = result('followup', 'personal' if previous.get('category') not in ('technical', 'coding', 'hypothetical', 'system_design') else 'technical', .78, 'Reference to the active turn')
            decision.active_entity = previous.get('active_entity', '')
            if re.search(r'\b(?:would you|suppose|hypothetically)\b', q):
                decision.route = 'hypothetical'
            decision.resolved_reference = previous.get('active_entity') or str(previous.get('question', ''))[-300:]
            return decision
        decision = result('uncertain', 'hold', .35, 'Reference has no active conversation antecedent')
        decision.unresolved_reference = reference[0] if reference else question
        return decision
    if re.search(r'\b(?:would you|would happen|suppose|imagine|hypothetically|if you had)\b', q):
        return result('hypothetical', 'hypothetical')
    if not named and not re.search(r'\b(?:did|your)\b', q) and re.search(r'\b(?:design|architect)\b.*\b(?:system|service|platform|application|scalable)\b', q):
        return result('system_design', 'technical')
    personal = bool(re.search(r'\b(?:your|did you|have you|were you|are you|you worked|you built|about yourself|introduce yourself)\b', q))
    personal = personal or bool(re.search(r'\byou (?:\w+ed|built|made|ran|led|wrote|chose)\b', q))
    personal = personal or bool(named and re.search(r'\b(?:did|does|was|were|has|have)\b', q))
    if named and re.search(r'\b(?:know about|join|interested in)\b', q) and any(s.kind == 'company' for s in named):
        return result('company')
    if named and (personal or re.search(r'\b(?:tell me about|what is|describe|explain)\b', q)):
        kind = named[0].kind
        return result({'project': 'project', 'internship': 'internship', 'employment': 'employment', 'company': 'company'}.get(kind, 'employment'))
    if re.search(r'\b(?:about yourself|introduce yourself|your introduction|brief intro|short introduction|short intro|walk me through your resume)\b', q):
        return result('introduction')
    if personal and re.search(r'\b(?:education|degree|college|university|studying|graduate|cgpa|hometown|background)\b', q):
        return result('profile')
    if re.search(r'\b(?:this company|our company|join us|know about .*company)\b', q):
        return result('company')
    if re.search(r'\b(?:this role|this job|hire you|job description)\b', q):
        return result('role')
    if re.search(r'\b(?:tell me about a time|describe a time|your weakness|your strength|challenge you faced|disagreement|conflict with)\b', q):
        return result('behavioral')
    if personal:
        for pattern, intent in ((r'\bintern', 'internship'), (r'\bproject|capstone', 'project'), (r'\bskills|languages|technologies', 'skills')):
            if re.search(pattern, q):
                return result(intent)
        return result('employment', confidence=.72, reason='Past/personal experience wording; no explicit entity')
    if re.search(r'\b(?:write code|write a program|solve|code|algorithm|complexity)\b', q) or re.match(r'^(?:(?:please|can you|could you) )?(?:write|implement)\b', q):
        return result('coding', 'technical')
    return result('technical', 'technical', .75, 'Independent explanatory question')


def claim_warnings(answer, facts):
    warnings = []
    if re.search(r'as an ai|i (?:do not|don.t) have personal experience', answer, re.I):
        warnings.append('Assistant perspective in a candidate response')
    if re.search(r'knowledge base|candidate facts|fact IDs|(?:my|the|provided|project|updated) (?:notes|context)|provided information', answer, re.I):
        warnings.append('Internal reference language in spoken response')
    if re.search(r'\bI (?:have not|haven.t|did not|didn.t|never)\b', answer, re.I) and not re.search(r'\b(?:have not|haven.t|did not|didn.t|never|no professional experience)\b', facts, re.I):
        warnings.append('Absence of evidence is not support for denying experience')
    for number in set(re.findall(r'\b\d+(?:\.\d+)?%?', answer)):
        if number not in facts and re.search(r'\bI\b|\bmy\b|\bwe\b', answer):
            warnings.append('Unverified personal number: ' + number)
    # These are review signals, not an entailment classifier. Synonyms may be missed.
    if re.search(r'\b(?:I|my|we|our)\b', answer, re.I):
        for verb in ('deploy', 'optimiz', 'improv', 'reduc', 'design', 'test', 'implement', 'lead'):
            if re.search(r'\b' + verb + r'\w*', answer, re.I) and not re.search(r'\b' + verb + r'\w*', facts, re.I):
                warnings.append('Check support for claimed action: ' + verb)
        if re.search(r'\b(?:production|real-world|multiple (?:test )?runs)\b', answer, re.I) and not re.search(r'\b(?:production|real-world|multiple (?:test )?runs)\b', facts, re.I):
            warnings.append('Check support for deployment or repeated-run claims')
    return warnings
