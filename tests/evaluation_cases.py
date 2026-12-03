"""Predeclared development/held-out questions; facts come from context/, not answers.

Expected context markers check selection only. They never grade generated answers.
The split is fixed before optimization. Background statements deliberately probe
the limits of a pipeline without speaker identification or semantic filtering.
"""

CASES = []


def add(split, topic, questions, required=(), forbidden=(), previous=None, decision='accept'):
    for question in questions:
        CASES.append(dict(id=f'{split}-{len(CASES)+1:02}', split=split, question=question,
                          topic=topic, required=list(required), forbidden=list(forbidden),
                          previous=previous, decision=decision))


add('dev', 'introduction', ['Tell me about yourself.', 'Give me a short introduction.'], ['2027'])
add('dev', 'profile', ['Tell me about your education.', 'What is your CGPA?'], ['7.54'], ['PROJECT CONTEXT'])
add('dev', 'project', ['Tell me about your Mayabu project.', 'What did you build in Role Fit AI?',
                     'Explain your Movie Recommendation System.'])
add('dev', 'internship', ['Tell me about your internship.', 'What did you do at Caudal AI?',
                        'Describe your internship at Ethara AI.'])
add('dev', 'benchmark', ['Tell me about your Terminal-Bench work.',
                        'How would you debug an AI evaluation environment?', 'What did you do on Project Thanos?'])
add('dev', 'technical', ['What is the difference between a Python list and a tuple?',
                        'Explain polymorphism.', 'What is C++?', 'How does SQL indexing work?',
                        'Explain encapsulation.', 'Compare a process and a thread.'], forbidden=['SELECTED FACTUAL CONTEXT'])
add('dev', 'coding', ['Explain binary search and its complexity.', 'How do you reverse a linked list?',
                     'Describe a two pointer approach.'], forbidden=['SELECTED FACTUAL CONTEXT'])
add('dev', 'behavioral', ['Describe a time you handled a difficult situation.', 'What is your greatest weakness?'])
add('dev', 'skills', ['What are your skills?'], ['SKILLS CONTEXT'])
add('dev', 'project', ['What was the biggest challenge?', 'How did you implement it?', 'What tools did you use?'],
    ['Product Matching', '5,000+'], ['INTERNSHIP / WORK CONTEXT'], previous='Tell me about your Mayabu project.')
add('dev', 'technical', ['And what is Python inheritance?', 'Explain polymorphism.'],
    forbidden=['SELECTED FACTUAL CONTEXT'], previous='Tell me about your Mayabu project.')
add('dev', None, ['Tell me about', 'Can you explain the difference between'], decision='defer')
add('dev', None, ['Yeah, great.', 'Okay.', 'Keep going.', 'Go ahead.', 'Sure.', "That's good."], decision='reject')
add('dev', 'project', ['Great, can you explain your project?'])
add('dev', None, ['The delivery driver is at the door.', 'Please subscribe to this channel.'], decision='reject')

add('holdout', 'introduction', ['Briefly introduce yourself.', 'Tell us about yourself.'], ['2027'])
add('holdout', 'profile', ['Which year are you in?', 'When will you graduate?', 'What is your branch?'], ['2027'])
add('holdout', 'project', ['Walk me through Mayabu.', 'What is the purpose of Role Fit AI?',
                         'How does your Movie Recommendation System work?',
                         'Describe your Mayabu project, your own contribution, the main matching problem, and its current result.'])
add('holdout', 'internship', ['What were your responsibilities during your internship?',
                            'Tell me about your internship experience at Caudal AI.',
                            'What did you learn during your internship at Ethara AI?'])
add('holdout', 'benchmark', ['How do you avoid reward hacking in a verifier?',
                            'Explain your Handshake AI work.', 'Describe your experience with Harbor.'])
add('holdout', 'technical', ['How are C++ references different from pointers?', 'Explain abstraction in OOP.',
                            'Compare SQL joins with unions.', 'What is method overriding?',
                            'How does a Python dictionary work?', 'Explain database normalization.',
                            'What is the difference between C and C#?'], forbidden=['SELECTED FACTUAL CONTEXT'])
add('holdout', 'coding', ['What is the time complexity of merge sort?', 'How would you detect a cycle in a linked list?',
                         'Explain dynamic programming with a small example.'], forbidden=['SELECTED FACTUAL CONTEXT'])
add('holdout', 'behavioral', ['Tell me about a time you made a mistake.', 'How do you handle pressure?'])
add('holdout', 'project', ['What did you learn?', 'Why did you choose that stack?', 'Can you explain that further?'],
    ['Product Matching', '5,000+'], ['INTERNSHIP / WORK CONTEXT'], previous='Tell me about your Mayabu project.')
add('holdout', 'technical', ['What about SQL transactions?', 'And how do Python tuples work?'],
    forbidden=['SELECTED FACTUAL CONTEXT'], previous='Tell me about your Mayabu project.')
add('holdout', None, ['How would you', 'Tell me about your project and'], decision='defer')
add('holdout', None, ['Thanks, that makes sense.', "Yeah, that's good, keep going.", 'All right, please continue.',
                    'Can you hear me now?'], decision='reject')
add('holdout', 'technical', ['Okay, explain inheritance.', 'What is the difference between a heap and a stack?'],
    forbidden=['SELECTED FACTUAL CONTEXT'])
add('holdout', None, ['The television is on in the other room.', 'Dinner is ready.'], decision='reject')

# A new untouched final split after the first holdout exposed completion regressions.
# These variants are evaluated once after the correction, not used for tuning.
add('final', 'introduction', ['Please introduce yourself.', 'Could you give me a brief introduction?'], ['2027'])
add('final', 'profile', ['Which college are you studying in?', 'Can you describe your education?'], ['2027'])
add('final', 'project', ['Describe the matching challenge in Mayabu.', 'Explain what Role Fit AI does.'])
add('final', 'internship', ['Describe your responsibilities at Caudal AI.', 'What was your internship role at Ethara AI?'])
add('final', 'technical', ['Explain Python generators.', 'What are virtual functions in C++?',
                         'How does a SQL foreign key work?', 'Compare encapsulation with abstraction.'],
    forbidden=['SELECTED FACTUAL CONTEXT'])
add('final', 'coding', ['Explain a sliding window algorithm.', 'Write code to find an element with binary search.'],
    forbidden=['SELECTED FACTUAL CONTEXT'])
add('final', 'project', ['What challenges did you face?', 'How did you solve it?'], ['Product Matching'],
    previous='Tell me about your Mayabu project.')
add('final', None, ['Could you compare the two approaches and'], decision='defer')
add('final', None, ['Yes, absolutely.', 'Thanks, go ahead.'], decision='reject')
add('final', 'technical', ['Great, what is Python inheritance?'], forbidden=['SELECTED FACTUAL CONTEXT'])

# Resume-derived checks stay separate from generated-response scoring.
for case in CASES:
    question = case['question'].lower()
    if case['topic'] in ('project', 'internship', 'profile', 'introduction', 'benchmark', 'skills', 'behavioral'):
        case['required'] += ['SELECTED FACTUAL CONTEXT']
    if case['topic'] == 'benchmark':
        case['required'] += ['VERIFIED AI EVALUATION / BENCHMARK EXPERIENCE']
        if 'terminal-bench' in question or 'handshake' in question:
            case['required'] += ['Handshake']
        elif 'thanos' in question:
            case['required'] += ['RustLabs']
    if case['topic'] == 'project' and not case['previous']:
        if 'mayabu' in question:
            case['required'] += ['Product Matching', '5,000+']
            case['forbidden'] += ['INTERNSHIP / WORK CONTEXT']
        elif 'role fit' in question:
            case['required'] += ['Resume and Job Fit Analyzer']
        elif 'movie' in question:
            case['required'] += ['TMDB']
    if case['topic'] == 'internship':
        case['required'] += ['Ethara' if 'ethara' in question else 'Caudal']

# Fixed performance workloads. Holdout prompts are not used to tune the prompt.
BENCHMARK = {
    'technical': 'What is the difference between a Python list and a tuple?',
    'project': 'Tell me about your Mayabu project.',
    'internship': 'What did you do at Caudal AI?',
}
UNSEEN = ['Why would a database transaction need isolation?',
          'Explain the difference between overriding and overloading in C++.',
          'How did you collect product information in Mayabu?',
          'What did you learn during your internship at Ethara AI?',
          'Explain the time and space complexity of binary search.']
