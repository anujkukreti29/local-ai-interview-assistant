import json,unittest,tempfile
from pathlib import Path
from context_index import index_data,discover
from prompting import build_messages
from interview_intelligence import understand
from entity_resolution import resolve_entities

class PracticalTests(unittest.TestCase):
 def setUp(self):
  self.ctx=index_data({'projects':'PROJECT: Nebular — Parser\nBuilt a Rust parser.\nChallenge: corrupt records.\n\nPROJECT: Juniper\nBuilt a Kotlin viewer.','internships':'INTERNSHIP: Vesper Labs / Night Labs — Intern\nReviewed compilers.\n\nFREELANCE / CONTRACT: Independent\nBuilt test environments.\n\nINTERNSHIP: Solace AI — Intern\nReviewed translations.'})
 def evidence(self,q,h=()):return json.loads(build_messages(self.ctx,q,h)[0][-1]['content'])
 def test_past_design_has_project_evidence(self):
  e=self.evidence('Tell me about Nebular. How did you design the application?')
  self.assertTrue(e['candidate_facts']);self.assertEqual(e['grounding_mode'],'grounded_response')
 def test_company_aliases_and_comparison(self):
  e=self.evidence('What was your role at Vesper Labs and how was it different from Solace AI?')
  self.assertEqual({f['entity'] for f in e['candidate_facts']},{'Vesper Labs / Night Labs','Solace AI'})
 def test_contract_boundary(self):
  e=self.evidence('What did you do at Vesper Labs?')
  self.assertNotIn('Built test environments',str(e['candidate_facts']))
 def test_failed_answer_followup(self):
  h=[dict(question='Tell me about Nebular',answer='',category='project',active_entity='Nebular')]
  for q in ('What about its architecture?','How would you improve its product matching?','What was the challenge in that project?'):
   self.assertEqual({f['entity'] for f in self.evidence(q,h)['candidate_facts']},{'Nebular'})
 def test_independent_technical_after_project(self):
  h=[dict(question='Tell me about Nebular',category='project',active_entity='Nebular')]
  self.assertEqual(self.evidence('Can you explain dirty reads and how isolation affects them?',h)['candidate_facts'],[])
 def test_spectral_leakage_does_not_retrieve_ml_training_advice(self):
  from technical_knowledge import retrieve_technical
  self.assertEqual(retrieve_technical('How would you reduce spectral leakage?'),[])
  self.assertEqual(retrieve_technical('What is data leakage in machine learning?')[0]['id'],'ml-leakage')
 def test_technical_empty(self):
  for q in ('Explain Python generators','What is an API?','Compare Docker images and containers','Explain SQL isolation'):
   m,_=build_messages({},q);self.assertNotIn('fact_selection',m[-1]['content'])
 def test_markdown_prose_and_refresh(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'projects.md';p.write_text('# Lantern\nI built a parser.\n# Harbour\nI built a viewer.')
   c=discover(d);self.assertEqual({s.entity for s in c.sections},{'Lantern','Harbour'})
   p.write_text('# Lantern\nI built a compiler.');self.assertNotEqual(c.revision,discover(d).revision)
 def test_unknown_topic_hypothetical_does_not_borrow_personal_facts(self):
  h=[dict(question='Which project?',category='uncertain',active_entity='')]
  e=self.evidence('How would you improve its product matching?',h)
  self.assertEqual(e['candidate_facts'],[])
 def test_database_followup_is_not_a_new_unknown_subject(self):
  h=[dict(question='How would you improve its product matching?',category='project',active_entity='Nebular',retrieval_question='Nebular')]
  e=self.evidence('Did you use SQLite in that project? What can you tell me about its current database architecture?',h)
  self.assertNotIn('unresolved_reference',e)
  self.assertEqual({f['entity'] for f in e['candidate_facts']},{'Nebular'})
 def test_comparison_budget_keeps_active_project(self):
  h=[dict(question='Tell me about Nebular',category='project',active_entity='Nebular')]
  e=self.evidence('How is that different from the benchmark tasks you worked on professionally?',h)
  self.assertIn('Nebular',{f['entity'] for f in e['candidate_facts']})
 def test_unknown_project_does_not_become_employment(self):
  q='Tell me about my review. How did you design the application?'
  e=self.evidence(q)
  self.assertTrue(e['unresolved_reference']);self.assertEqual(e['candidate_facts'],[])
  h=[dict(question=q,category='uncertain',active_entity='')]
  self.assertTrue(self.evidence('What was the challenge in that project?',h)['unresolved_reference'])
 def test_same_stem_files_are_not_lost(self):
  with tempfile.TemporaryDirectory() as d:
   (Path(d)/'projects.md').write_text('PROJECT: Lyra\nBuilt a parser.')
   (Path(d)/'projects.txt').write_text('PROJECT: Cygnus\nBuilt a viewer.')
   self.assertEqual({x.entity for x in discover(d).sections},{'Lyra','Cygnus'})
 def test_resolution_conservative(self):
  c=index_data({'projects':'PROJECT: Zephyr\nBuilt a compiler.'})
  fixed,edits=resolve_entities('Tell me about Zephir.',c)
  self.assertEqual(fixed,'Tell me about Zephyr.');self.assertTrue(edits)
  for q in ('Tell me about weather.','Explain the zephir algorithm.'):
   self.assertEqual(resolve_entities(q,c)[0],q)
 def test_ambiguity_not_substituted(self):
  c=index_data({'projects':'PROJECT: Zephyr\nParser.\n\nPROJECT: Zephar\nViewer.'})
  self.assertEqual(resolve_entities('Tell me about Zephir.',c)[1],[])
 def test_missing_evidence_cannot_become_denial(self):
  from answer_engine import qualify_unsupported_denials
  answer,count=qualify_unsupported_denials("I have not used Haskell professionally. I would start with a small reproducer.", 'Python experience. Haskell experience is not confirmed.')
  self.assertEqual(count,1);self.assertNotIn('have not used',answer)
  self.assertIn('small reproducer',answer)
  answer,count=qualify_unsupported_denials('There was no production deployment.', 'There was no production deployment.')
  self.assertEqual(count,0)
 def test_denial_guard_preserves_supported_portion(self):
  from answer_engine import qualify_unsupported_denials
  text='No, I did not deploy it to paying customers. The project involved analyzing synthetic tidal observations in an R notebook and had no field deployment.'
  answer,count=qualify_unsupported_denials(text,'I built an R notebook analyzing synthetic tidal observations. No field deployment.')
  self.assertIn('synthetic tidal observations',answer)
  self.assertIn('no field deployment',answer)
  self.assertNotIn('paying customers',answer)
 def test_hybrid_preserves_personal_constraint(self):
  self.assertEqual(understand('Have you used Haskell? If not, how would you approach it?',{}).route,'personal')

class PracticalAppTests(unittest.TestCase):
 import test_overlay
 setUp = test_overlay.AppIntegrationTests.setUp
 tearDown = test_overlay.AppIntegrationTests.tearDown
 drain = test_overlay.AppIntegrationTests.drain
 def test_unknown_topic_clears_active_entity_without_inference(self):
  app=self.app
  app.context_data=index_data({'projects':'PROJECT: Lyra\nBuilt a parser.'})
  app.history=[dict(question='Tell me about Lyra',category='project',active_entity='Lyra')]
  app._enqueue_question('Tell me about Unlisted. How did you design the application?')
  self.assertEqual(app.history[-1]['active_entity'],'')
  self.assertIn('clarify',app.status.get())
 def test_uncertain_spoken_gate_runs_entity_resolution(self):
  app=self.app
  app.context_data=index_data({'projects':'PROJECT: Zephyr\nBuilt a parser.'})
  q="Let's move on to Zephir. What is it, how does it work, and what have you implemented so far?"
  app.events.put(('accept_question',(app.audio_reset_epoch,app.manual_question_epoch,q)))
  self.drain()
  self.assertIn('zephyr',app._active_question)
 def test_spoken_entity_repair_preserves_raw_review(self):
  app=self.app;app.practice_enabled=True
  app.context_data=index_data({'projects':'PROJECT: Zephyr\nBuilt a parser.'})
  app._enqueue_question('Tell me about Zephir.')
  self.assertEqual(app.practice_data['raw_question'],'Tell me about Zephir.')
  self.assertEqual(app.practice_data['entity_corrections'][0]['resolved'],'Zephyr')

if __name__ == '__main__':
 unittest.main()
