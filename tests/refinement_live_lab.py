"""Actual Tk/Qt workers and local models. Answers printed, numeric results saved only."""
import sys,json,time,argparse
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app import InterviewAssistantApp
p=argparse.ArgumentParser();p.add_argument('--spoken',action='store_true');args=p.parse_args()
qs=json.loads((ROOT/'tests/standard_questions.json').read_text());rows=[]
with patch.object(InterviewAssistantApp,'_save_overlay_preferences'),patch.object(InterviewAssistantApp,'_save_overlay_preferences_later'):
 app=InterviewAssistantApp();app.title('Interview Assistant - refinement validation');app.show_practice_review()
 errors=[];app.report_callback_exception=lambda kind,value,tb:errors.append(str(value))
 def pump():
  app.update();time.sleep(.005)
 def wait(predicate,limit=120):
  deadline=time.perf_counter()+limit
  while time.perf_counter()<deadline:
   pump()
   if predicate():return True
  return False
 try:
  assert wait(lambda:app.transcriber is not None and not app._services_loading.is_set()),'Services unavailable'
  app.show_overlay()
  if args.spoken:
   import audio_lab
   from audio_capture import CaptureSettings
   audio_lab.SAMPLES=[(str(i),q,0) for i,q in enumerate(qs)]
   clips=list(audio_lab.synthesize())
   settings=CaptureSettings(**{k:v for k,v in app.config_data.items() if k in CaptureSettings.__dataclass_fields__})
  for i,q in enumerate(qs,1):
   app.last_error='';before=app.requests.current;start=time.perf_counter();first=None;prefix_before_complete=False
   if i>2:app.navigate_answer('previous')
   old_id=app.answer_history.selected['id'] if app.answer_history.selected else None
   old_pair=(app.question.get('1.0','end-1c'),app.answer.get('1.0','end-1c'))
   pinned=app.answer_history.view_id is not None
   if args.spoken:
    segmented=audio_lab.segmentation(clips[i-1],settings,include_audio=True)
    for j,clip in enumerate(segmented['audio_chunks']):
     app._handle_audio(clip,True,(app.capture_session,i*100+j))
   else:app._enqueue_question(q,confirmed=True)
   accepted=wait(lambda:app.requests.current>before or bool(app.deferred_questions) or bool(app.last_error),limit=15)
   deadline=time.perf_counter()+100
   while time.perf_counter()<deadline:
    pump()
    newest = app.answer_history.entries[-1] if app.answer_history.entries else None
    if newest and newest['id']>before and newest['answer']:
     if first is None:first=time.perf_counter()-start
     prefix_before_complete |= app.answer_in_progress.is_set()
    if app.last_error or (app.requests.current>before and not app.answer_in_progress.is_set()):break
    if app.deferred_questions and not app.answer_in_progress.is_set():break
   for _ in range(20):pump()
   stable=not pinned or old_pair==(app.question.get('1.0','end-1c'),app.answer.get('1.0','end-1c'))
   entry=app.answer_history.entries[-1] if app.answer_history.entries and app.requests.current>before else None
   answer=entry['answer'] if entry else ''
   row=dict(id=i,spoken=args.spoken,accepted=bool(entry),complete=bool(entry and entry['status']=='complete'),seconds=time.perf_counter()-start,first_visible_seconds=first,progressive=prefix_before_complete,history_stable=stable,queue_size=app.question_queue.qsize(),metrics=app.stage_timings.snapshot(),callback_errors=len(errors))
   print(json.dumps(dict(row,question=entry['question'] if entry else '',raw=app.practice_data.get('raw_question'),answer=answer,error=app.last_error)),flush=True)
   app.navigate_answer('current')
   row['current_matches']=app.answer.get('1.0','end-1c')==answer if entry else True
   rows.append(row)
   (ROOT/('test-artifacts/refinement-live-'+('spoken' if args.spoken else 'typed')+'.json')).write_text(json.dumps(rows,indent=2))
   app.deferred_questions.clear()
  app.hide_overlay();app.show_overlay()
  wait(lambda:app.overlay.process is not None and app.overlay.process.poll() is None,10)
  print(json.dumps(dict(overlay_alive=app.overlay.process is not None and app.overlay.process.poll() is None,callback_errors=errors)),flush=True)
 finally:app._on_close()
