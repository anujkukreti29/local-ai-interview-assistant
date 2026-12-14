import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from answer_engine import generate, render_selection
from context_index import index_data
from prompting import build_messages
from technical_knowledge import retrieve_technical


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.context = index_data({'projects': 'PROJECT: New Comet\nBuilt a Kotlin parser. Found 9 invalid rows in synthetic tests. No production use.\n\nPROJECT: Old Moon\nBuilt a Ruby tool. Reduced size by 12%.',
                                   'internships': 'EMPLOYER: Unknown Labs\nWrote a Go test harness.'})
        self.messages, _ = build_messages(self.context, 'Tell me about your New Comet project')
        self.evidence = json.loads(self.messages[-1]['content'])

    def test_fact_scope_and_complete_qualifications(self):
        facts = self.evidence['candidate_facts']
        self.assertEqual({f['entity'] for f in facts}, {'New Comet'})
        answer, result = render_selection('{"fact_ids":["F1"],"missing":false}', self.evidence)
        self.assertIn('9 invalid rows in synthetic tests. No production use.', answer)
        self.assertNotIn('12%', answer)
        self.assertEqual(result['used_fact_ids'], ['F1'])

    def test_unknown_id_and_prose_fail_closed(self):
        for raw in ['I led a team of 20.', '{"fact_ids":["F9"],"missing":false}',
                    '{"fact_ids":["F1"],"missing":false,"answer":"I earned millions"}',
                    '{"fact_ids":[{}],"missing":false}', '{"fact_ids":[],"missing":"false"}', 'null']:
            answer, result = render_selection(raw, self.evidence)
            self.assertFalse(result['selection_valid'])
            self.assertNotIn('millions', answer)
            self.assertNotIn('20', answer)

    def test_missing_is_not_a_denial_of_experience(self):
        answer, _ = render_selection('{"fact_ids":[],"missing":true}', self.evidence)
        self.assertIn("isn't established", answer)
        self.assertNotIn('I did not', answer)

    def test_false_coverage_claim_does_not_hide_missing_challenge(self):
        self.evidence['current_question']='What was your hardest challenge?'
        answer,result=render_selection('{"fact_ids":["F1"],"missing":false}',self.evidence)
        self.assertTrue(result['missing_detail'])
        self.assertIn("isn't established",answer)

    def test_conflicts_withheld(self):
        self.evidence['conflicts'] = [{'entity':'New Comet','key':'date'}]
        answer, result = render_selection('{"fact_ids":["F1"],"missing":false}', self.evidence)
        self.assertTrue(result['conflict_withheld'])
        self.assertNotIn('Kotlin', answer)

    def test_field_variants_show_both_sources_without_guessing_equivalence(self):
        self.evidence['conflicts']=[{'entity':'New Comet','field':'Date','values':[['May 2024','a:1'],['June 2025','b:1']]}]
        answer,result=render_selection('{"fact_ids":[],"missing":true}',self.evidence)
        self.assertIn('May 2024',answer)
        self.assertIn('June 2025',answer)
        self.assertEqual(result['conflict_variants_shown'],1)
        self.assertIn('confirm any differences',answer)

    def test_personal_response_streams_sentences_before_completion(self):
        client = Mock(max_tokens=260)
        visible=[];diag={}
        def stream(messages, callback, **kwargs):
            callback('I built a Kotlin parser. ')
            self.assertEqual(visible, ['I built a Kotlin parser.'])
            callback('It parses text.')
            return 'I built a Kotlin parser. It parses text.', {'first_token_seconds':.01}
        client.chat_stream.side_effect = stream
        answer, metrics=generate(client,self.messages,visible.append,diagnostics=diag)
        self.assertEqual(''.join(visible),answer)
        self.assertEqual(len(visible),2)
        self.assertEqual(diag['validation_mode'], 'sentence_review')
        self.assertEqual(metrics['model_first_token_seconds'],.01)

    def test_cancellation_during_selection_emits_nothing(self):
        client=Mock(max_tokens=260);cancelled=[False]
        def stream(*args,**kwargs):
            cancelled[0]=True
            return '{"fact_ids":["F1"],"missing":false}', {}
        client.chat_stream.side_effect=stream;visible=[]
        answer,_=generate(client,self.messages,visible.append,should_cancel=lambda:cancelled[0])
        self.assertEqual((answer,visible),('',[]))

    def test_unknown_employer_does_not_borrow_facts(self):
        messages,_=build_messages(self.context,'What did you build at Unlisted Company?')
        client=Mock();client.chat_stream.return_value=("I'd need to confirm that.",{});visible=[]
        answer,_=generate(client,messages,visible.append)
        self.assertEqual(json.loads(messages[-1]['content'])['candidate_facts'], [])
        self.assertNotIn('Go test harness',answer)

    def test_named_project_without_personal_pronoun_is_still_grounded(self):
        messages,_=build_messages(self.context,'What revenue did New Comet generate?')
        self.assertEqual(json.loads(messages[-1]['content'])['grounding_mode'],'grounded_response')

    def test_other_projects_technology_is_not_confirmed(self):
        self.evidence['current_question']='Did your New Comet project use Ruby?'
        answer,result=render_selection('{"fact_ids":["F1"],"missing":false}',self.evidence)
        self.assertTrue(result['missing_detail'])
        self.assertIn("isn't established",answer)

    def test_followup_keeps_entity_and_source_fact(self):
        history=[dict(question='Tell me about your New Comet project',category='project',active_entity='New Comet')]
        messages,_=build_messages(self.context,'What was the biggest challenge?',history)
        facts=json.loads(messages[-1]['content'])['candidate_facts']
        self.assertEqual({f['entity'] for f in facts},{'New Comet'})
        self.assertTrue(all('Ruby' not in f['text'] for f in facts))
        messages,_=build_messages(self.context,'What results did it achieve?',history)
        self.assertEqual({f['entity'] for f in json.loads(messages[-1]['content'])['candidate_facts']},{'New Comet'})

    def test_technical_knowledge_is_scoped_and_budgeted(self):
        self.assertEqual(retrieve_technical('Tell me about a poem'),[])
        self.assertEqual(retrieve_technical('TCP framing',budget=1),[])
        self.assertEqual(retrieve_technical('READ COMMITTED and dirty reads')[0]['id'],'isolation')
        messages,_=build_messages(self.context,'Why does a page fault not always read disk?')
        evidence=json.loads(messages[-1]['content'])
        self.assertEqual(evidence['candidate_facts'],[])
        self.assertEqual(evidence['technical_references'][0]['id'],'memory')

    def test_technical_still_streams(self):
        messages,_=build_messages({},'What is TCP?')
        client=Mock(); client.chat_stream.return_value=('answer',{})
        callback=Mock();generate(client,messages,callback)
        self.assertIs(client.chat_stream.call_args.args[1],callback)

    def test_ambiguous_reference_needs_no_model(self):
        messages,_=build_messages({},'Why did you choose it?')
        client=Mock();answer,_=generate(client,messages,lambda _:None)
        client.chat_stream.assert_not_called()
        self.assertIn('referring to',answer)

    def test_reference_inside_compound_question_has_its_own_subject(self):
        from interview_intelligence import understand
        for question in ['Can an HTTP retry create two payments? How would you prevent that?',
                         'What is data leakage in machine learning and how do you avoid it?']:
            self.assertNotEqual(understand(question,{}).route,'hold')

    def test_confirmed_sql_question_not_blocked_by_speech_wait_hint(self):
        messages,_=build_messages({},'What happens if a SQL LEFT JOIN filters the right table in WHERE?')
        client=Mock();client.chat_stream.return_value=('SQL explanation',{})
        answer,_=generate(client,messages,lambda _:None)
        self.assertEqual(answer,'SQL explanation')

    def test_all_case_prompts_fit_budget(self):
        from intelligence_lab import CONTEXTS
        cases=json.loads(Path(__file__).with_name('intelligence_cases.json').read_text())
        for case in cases:
            diag={}
            build_messages(index_data(CONTEXTS.get(case.get('context'),{})),case['question'],diagnostics=diag)
            self.assertLessEqual(diag['prompt_byte_upper_bound']+400,3072)

if __name__=='__main__':unittest.main()
