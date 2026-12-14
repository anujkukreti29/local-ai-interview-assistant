import sys,json,time,argparse
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
(ROOT / 'test-artifacts').mkdir(exist_ok=True)
from prompting import build_messages,load_context
from answer_engine import generate
from ollama_client import OllamaClient
p=argparse.ArgumentParser();p.add_argument('--phase',default='after');p.add_argument('--empty',action='store_true');p.add_argument('--spoken',action='store_true');p.add_argument('--only',default='');a=p.parse_args()
c=json.loads(Path('config.json').read_text());client=OllamaClient(c['ollama_model'],temperature=c['temperature'],max_tokens=c['max_answer_tokens'],num_ctx=c['num_ctx'])
rows=[]
ctx={} if a.empty else load_context(Path('context'));history=[]
questions=json.loads(Path('tests/standard_questions.json').read_text())
if a.spoken:
 import audio_lab
 from transcriber import LocalTranscriber
 from entity_resolution import resolve_entities
 audio_lab.SAMPLES=[(str(i),q,0) for i,q in enumerate(questions)]
 stt=LocalTranscriber(c['whisper_model']);audio=iter(audio_lab.synthesize())
for i,q in enumerate(questions,1):
 if a.spoken:
  from audio_capture import CaptureSettings
  clip=next(audio); segmented=audio_lab.segmentation(clip,CaptureSettings(**{k:v for k,v in c.items() if k in CaptureSettings.__dataclass_fields__}),include_audio=True)
  q,_=resolve_entities(' '.join(stt.transcribe(chunk) for chunk in segmented['audio_chunks']),ctx)
  print(json.dumps(dict(id=i,recognized_question=q,synthetic=True,speech_end=segmented['speech_end'])),flush=True)
 if a.only and i not in [int(n) for n in a.only.split(',')]:
  d={};_,cat=build_messages(ctx,q,history,diagnostics=d);history.append(dict(question=q,answer='',category=cat,active_entity=d.get('active_entity','')));history=history[-4:];continue
 if a.empty and i not in (10,11,12,13,14):continue
 d={};m,cat=build_messages(ctx,q,history,diagnostics=d,max_answer_tokens=max(c['max_answer_tokens'],400));start=time.perf_counter()
 try:ans,metrics=generate(client,m,lambda _:None,diagnostics=d)
 except Exception as e:ans=str(e);metrics={}
 print(json.dumps(dict(id=i,phase=a.phase,answer=ans,category=cat,entity=d.get('active_entity'),sources=d.get('selected_sources'),seconds=time.perf_counter()-start,metrics=metrics)),flush=True)
 rows.append(dict(id=i,seconds=time.perf_counter()-start,metrics=metrics,classification=d.get('classification_seconds'),retrieval=d.get('retrieval_seconds'),prompt=d.get('prompt_build_seconds')))
 history.append(dict(question=q,answer=ans,category=cat,active_entity=d.get('active_entity',''),retrieval_question=(d.get('resolved_reference','')+' '+q)[-800:]));history=history[-4:]

Path('test-artifacts/standard-'+a.phase+('-empty' if a.empty else '')+'-metrics.json').write_text(json.dumps(rows,indent=2))
