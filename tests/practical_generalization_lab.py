import sys,json,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from context_index import index_data
from prompting import build_messages
from answer_engine import generate
from ollama_client import OllamaClient
c=json.loads(Path('config.json').read_text());client=OllamaClient(c['ollama_model'],temperature=c['temperature'],max_tokens=c['max_answer_tokens'],num_ctx=c['num_ctx'])
ctx=index_data({'profile':'NAME: Lila Chen\nI am a physics graduate.','projects':'# Aurora Ledger\nI built a Go command-line ledger for a local club. It imports CSV records. Challenge: duplicate payments. I added stable transaction identifiers and reconciliation checks. It has no web interface.\n# Tidewatch\nI built an R notebook analyzing synthetic tidal observations. No field deployment.','employment':'EMPLOYER: Kestrel Research\nI wrote Julia scripts checking sensor calibration.\n\nEMPLOYER: Umber Studio\nI wrote C# editor tools for artists.'})
qs=['Tell me about Aurora Ledger and how you handled duplicate payments.','What would you change in its architecture for concurrent users?','How was your work at Kestrel Research different from Umber Studio?','Did you deploy Tidewatch to paying customers?','How do DNS caching and TTL interact when an IP address changes?','Explain a mutex versus a semaphore with a practical example.','Have you used Erlang professionally? If not, how would you learn enough to fix a bug?']
h=[]
for i,q in enumerate(qs,1):
 d={};m,cat=build_messages(ctx,q,h,diagnostics=d);ans,metrics=generate(client,m,lambda _:None,diagnostics=d)
 print(json.dumps(dict(id=i,question=q,answer=ans,metrics=metrics)),flush=True)
 h.append(dict(question=q,answer=ans,category=cat,active_entity=d.get('active_entity','')));h=h[-4:]

ctx2=index_data({'profile':'NAME: Tomas Iyer\nI am an acoustics student.','projects':'PROJECT: Sable Array\nI built a Julia script to process synthetic hydrophone signals. I implemented band-pass filtering. Live sensor ingestion is planned, not built.'})
for i,q in enumerate(['Explain what you built in Sable Array and what is still planned.','How would you reduce spectral leakage when estimating a signal spectrum?'],8):
 d={};m,cat=build_messages(ctx2,q,diagnostics=d);ans,metrics=generate(client,m,lambda _:None,diagnostics=d)
 print(json.dumps(dict(id=i,question=q,answer=ans,metrics=metrics)),flush=True)
