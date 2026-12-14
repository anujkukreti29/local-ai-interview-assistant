import unittest
from pathlib import Path
from entity_resolution import resolve_entities
from prompting import load_context, build_messages
from session_state import AnswerHistory
import json

class RefinementTests(unittest.TestCase):
    def test_reported_asr_errors_and_semantic_negative(self):
        ctx=load_context(Path('context'))
        for raw, expected in [('Full Tebra','Faultivra'),('Full Tivra','Faultivra'),('My ABU','Mayabu'),('Cordal AI','Caudal AI'),('Cordalei','Caudal AI'),('A Thor AI','Ethara AI')]:
            self.assertEqual(resolve_entities('Tell me about '+raw+'.',ctx)[0], 'Tell me about '+expected+'.')
        self.assertEqual(resolve_entities('Explain Docket image and container.',ctx)[0], 'Explain docker image and container.')
        q='Explain the docket at the courthouse.'
        self.assertEqual(resolve_entities(q,ctx),(q,[]))
    def test_display_history_bounds_and_no_jump(self):
        h=AnswerHistory(3)
        h.accept(1,'one');h.append(1,'a');h.finish(1)
        h.accept(2,'two');h.navigate('previous');h.accept(3,'three')
        self.assertEqual(h.selected['question'],'one')
        h.accept(4,'four')
        self.assertEqual(len(h.entries),3)
        self.assertEqual(h.selected['question'],'two')
        h.navigate('current');h.append(4,'prefix')
        self.assertEqual(h.selected['answer'],'prefix')
    def test_retrieval_cannot_set_active_topic(self):
        ctx=load_context(Path('context'));d={}
        build_messages(ctx,'Tell me about your education.',diagnostics=d)
        self.assertEqual(d['active_entity'],'')
    def test_prospective_company_not_employment(self):
        ctx=load_context(Path('context'));d={}
        messages,category=build_messages(ctx,'What was your role at micro1?',diagnostics=d)
        self.assertEqual(category,'company')
        self.assertTrue(all(f['entity']=='micro1' for f in json.loads(messages[-1]['content'])['candidate_facts']))

    def test_streaming_cancellation_and_numeric_guard(self):
        from answer_engine import generate
        from unittest.mock import Mock
        evidence=dict(grounding_mode='grounded_response',candidate_facts=[dict(text='I built a parser.',entity='Parser',relationship='project')])
        messages=[dict(role='user',content=json.dumps(evidence))]
        cancelled=[False];visible=[];client=Mock()
        def stream(messages, callback, **kwargs):
            callback('I built a parser. ')
            self.assertEqual(visible,['I built a parser.'])
            cancelled[0]=True
            callback('I shipped it to 900 customers. ')
            return '',dict(cancelled=True)
        client.chat_stream.side_effect=stream
        answer,metrics=generate(client,messages,visible.append,should_cancel=lambda:cancelled[0])
        self.assertEqual(answer,'I built a parser.')
        self.assertTrue(metrics['cancelled'])
        self.assertEqual(len(visible),1)

    def test_prospective_employment_claim_withheld(self):
        from answer_engine import generate
        from unittest.mock import Mock
        evidence=dict(grounding_mode='grounded_response',candidate_facts=[dict(text='Prospective employer.',entity='Northstar',relationship='prospective employer, never past employment')])
        client=Mock();visible=[]
        def stream(messages,callback,**kwargs):
            callback('I worked at Northstar. I would enjoy building instruments. ')
            return '',{}
        client.chat_stream.side_effect=stream
        answer,_=generate(client,[dict(role='user',content=json.dumps(evidence))],visible.append)
        self.assertNotIn('worked at',answer)
        self.assertIn('would enjoy',answer)

    def test_mixed_file_relationship_headers_override_filename(self):
        from context_index import index_data
        ctx=index_data({'extra':'TARGET COMPANY: Silver Instruments\nProspective employer.\n\nPROJECT: Quartz\nBuilt a viewer.\n\nEMPLOYER: Linden\nReviewed CAD files.'})
        self.assertEqual([(s.entity,s.kind) for s in ctx.sections],[('Silver Instruments','company'),('Quartz','project'),('Linden','employment')])

    def test_release_followup_keeps_project(self):
        from context_index import index_data
        ctx = index_data({'projects': 'PROJECT: Cobalt Atlas\nDesktop viewer. No web deployment.'})
        history = [dict(question='Explain Cobalt Atlas.', category='project', active_entity='Cobalt Atlas')]
        messages, category = build_messages(ctx, 'Did you release that as a web service?', history)
        facts = json.loads(messages[-1]['content'])['candidate_facts']
        self.assertEqual(category, 'project')
        self.assertEqual({fact['entity'] for fact in facts}, {'Cobalt Atlas'})
