import sys,json,time,os,gc
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
(ROOT / 'test-artifacts').mkdir(exist_ok=True)
import audio_lab
from reliability_lab import memory
from transcriber import LocalTranscriber
from prompting import load_context
from entity_resolution import resolve_entities
from context_index import entity_matches
questions=json.loads(Path('tests/standard_questions.json').read_text());audio_lab.SAMPLES=[(str(i),q,0) for i,q in enumerate(questions)]
audios=list(audio_lab.synthesize());context=load_context(Path('context'))
TERMS={6:['PostgreSQL'],11:['oracle solution','automated verifier','reward function','RL'],12:['Python','yield','list'],13:['Docker','image','container'],14:['dirty reads','non-repeatable reads','phantom reads','isolation'],15:['OpenFOAM','Gmsh']}
for model in ('base.en','small.en'):
 stt=LocalTranscriber(model);rows=[]
 for i,(q,audio) in enumerate(zip(questions,audios),1):
  cpu=time.process_time();start=time.perf_counter();raw=stt.transcribe(audio);elapsed=time.perf_counter()-start;cpu_used=time.process_time()-cpu
  resolution_start=time.perf_counter();fixed,changes=resolve_entities(raw,context);resolution_seconds=time.perf_counter()-resolution_start
  expected={s.entity for s in context.sections if s.entity != 'candidate' and entity_matches(s.entity,q)}
  normalized=' '.join(audio_lab.words(raw));terms=TERMS.get(i,[])
  row=dict(entities=len(expected),raw_entities=sum(entity_matches(e,raw) for e in expected),resolved_entities=sum(entity_matches(e,fixed) for e in expected),terms=len(terms),recognized_terms=sum(' '.join(audio_lab.words(t)) in normalized for t in terms),id=i,model=model,raw=raw,resolved=fixed,edits=audio_lab.edits(audio_lab.words(q),audio_lab.words(raw)),resolved_edits=audio_lab.edits(audio_lab.words(q),audio_lab.words(fixed)),words=len(audio_lab.words(q)),seconds=elapsed,resolution_seconds=resolution_seconds,cpu_seconds=cpu_used,rss_mib=memory()['working_set_mib'],corrections=changes)
  rows.append({k:v for k,v in row.items() if k not in ('raw','resolved','corrections')});print(json.dumps(row),flush=True)
 Path('test-artifacts/'+model+'-speech-metrics.json').write_text(json.dumps(rows,indent=2))
 del stt;gc.collect()
