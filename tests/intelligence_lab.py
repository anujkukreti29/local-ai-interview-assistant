"""Opt-in real service evaluation. Rubrics require human review, not keyword scores."""
import argparse
import importlib.util
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from context_index import index_data
from ollama_client import OllamaClient

CONTEXTS = {
 'a': {'profile': 'NAME: Nila Rao\nEDUCATION: BSc Mathematics',
       'projects': 'PROJECT: Aurora\nBuilt a Rust CSV validator. Detected 23 malformed rows in a synthetic fixture.\n\nPROJECT: Zephyr\nBuilt a Python report generator. Dates not documented.',
       'internships': 'EMPLOYER: Birch Works\nBuilt Docker test environments. No production deployment.'},
 'b': {'profile': 'NAME: Omar Lin\nEDUCATION: Diploma in electronics',
       'projects': 'PROJECT: Tidepool\nImplemented a Go log sampler. Found 7 duplicate event IDs in replay.\n\nPROJECT: Orchid\nBuilt a SQLite inventory demo.',
       'internships': 'EMPLOYER: Moss Studio\nWorked alone on a Java test harness.'},
 'c': {'profile': 'NAME: Isha Cole\nEDUCATION: BA Linguistics',
       'projects': 'PROJECT: Cinder\nBuilt a C# export tool. Redacted 6 records in a test dataset.\n\nPROJECT: Finch\nBuilt a TypeScript chart demo.',
       'internships': 'EMPLOYER: Willow Bench\nWrote Bash environment checks. Business impact not measured.'},
}

def resource_sample():
    # No monitoring dependency. Windows process counters, summed across Ollama processes.
    cmd = "$p=Get-Process -Name '*ollama*','llama-server' -ErrorAction SilentlyContinue; [pscustomobject]@{rss=($p|Measure-Object WorkingSet64 -Sum).Sum;cpu=($p|Measure-Object CPU -Sum).Sum}|ConvertTo-Json -Compress"
    try:
        return json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',cmd],text=True,creationflags=0x08000000))
    except Exception:
        return {}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',default='qwen3:4b-instruct-2507-q4_K_M')
    p.add_argument('--split',choices=['dev','holdout','final','all'],default='dev')
    p.add_argument('--baseline',action='store_true')
    p.add_argument('--ids',default='')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--cold',action='store_true')
    p.add_argument('--threads',type=int)
    p.add_argument('--no-think',action='store_true')
    args=p.parse_args()
    if args.baseline:
        # Freeze routing as well as prompting; otherwise a new follow-up fix
        # would silently contaminate the historical comparison.
        routing_spec=importlib.util.spec_from_file_location('interview_intelligence',ROOT/'test-artifacts/intelligence/baseline_interview_intelligence.py')
        routing=importlib.util.module_from_spec(routing_spec)
        sys.modules['interview_intelligence']=routing
        routing_spec.loader.exec_module(routing)
        spec=importlib.util.spec_from_file_location('baseline_prompt',ROOT/'test-artifacts/intelligence/baseline_prompting.py')
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        build=mod.build_messages
    else:
        from prompting import build_messages as build
    client=OllamaClient(args.model,temperature=.2,max_tokens=260,num_ctx=3072)
    payload=client._payload
    def evaluation_payload(*a,**kw):
        value=payload(*a,**kw)
        if args.threads: value['options']['num_thread']=args.threads
        if args.no_think: value['think']=False
        return value
    client._payload=evaluation_payload
    if args.cold:
        import requests
        requests.post(client.base_url+'/api/generate',json={'model':args.model,'keep_alive':0},timeout=120).raise_for_status()
    else:
        client.warmup()
    cases=json.loads(Path(__file__).with_name('intelligence_cases.json').read_text())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('w',encoding='utf-8') as out:
        for case in cases:
            if args.split!='all' and case['split']!=args.split: continue
            if args.ids and case['id'] not in args.ids.split(','): continue
            context=index_data(CONTEXTS.get(case.get('context'),{})); history=[]
            if case.get('history_entity'):
                entity=case['history_entity']
                history=[dict(question=f'Tell me about your {entity} project',answer='',category='project',active_entity=entity,retrieval_question=f'Tell me about your {entity} project')]
            diag={}; messages,category=build(context,case['question'],history,diagnostics=diag)
            before=resource_sample(); samples=[];stop=threading.Event()
            def monitor():
                while not stop.wait(1): samples.append(resource_sample())
            thread=threading.Thread(target=monitor,daemon=True);thread.start()
            started=time.perf_counter();tokens=[]
            def emit(t):tokens.append((time.perf_counter()-started,t))
            try:
                if args.baseline:
                    answer,metrics=client.chat_stream(messages,emit,should_cancel=lambda:False)
                else:
                    from answer_engine import generate
                    answer,metrics=generate(client,messages,emit,should_cancel=lambda:False,diagnostics=diag)
                elapsed=time.perf_counter()-started
                row=dict(case,model=args.model,baseline=args.baseline,category=category,answer=answer,metrics=metrics,wall_seconds=elapsed,visible_first_seconds=tokens[0][0] if tokens else None,diagnostics=diag)
            except Exception as exc:
                row=dict(case,error=f'{type(exc).__name__}: {exc}')
            finally:
                stop.set();thread.join(5)
            after=resource_sample();samples.append(after)
            row['ollama_peak_sampled_rss_bytes']=max((s.get('rss') or 0 for s in samples),default=0)
            row['ollama_cpu_seconds']=(after.get('cpu') or 0)-(before.get('cpu') or 0)
            out.write(json.dumps(row)+'\n');out.flush()
            print(case['id'],row.get('error',f"{row.get('wall_seconds',0):.2f}s"),flush=True)

if __name__=='__main__':main()
