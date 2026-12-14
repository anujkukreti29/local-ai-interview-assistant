"""Fresh fictional profiles; print actual outputs without keyword grading."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from context_index import index_data
from prompting import build_messages
from answer_engine import generate
from ollama_client import OllamaClient
c=json.loads(Path('config.json').read_text());client=OllamaClient(c['ollama_model'],temperature=c['temperature'],max_tokens=c['max_answer_tokens'],num_ctx=c['num_ctx'])
profiles=[({'profile':'NAME: Inez Mora\nI am a ceramics engineering graduate.','projects':'PROJECT: Amber Kiln\nI built a Rust temperature-log reader. Input is local TSV files. I added checks for missing timestamps. Wireless acquisition is planned, not implemented.','employment':'EMPLOYER: Meridian Glass\nI wrote MATLAB scripts for optical calibration.\n\nEMPLOYER: Willow Archives\nI built PowerShell scripts to checksum scanned documents.','company':'TARGET COMPANY: Northstar Instruments\nA prospective employer, not a past employer. Makes laboratory instruments.'},['Tell me about Amber Kiln and what is still planned.','How did you handle missing data in that project?','How was your work at Meridian Glass different from Willow Archives?','What was your role at Northstar Instruments?']),({'profile':'NAME: Pavel Rao\nI am a geography student.','projects':'PROJECT: Cobalt Atlas\nI made a desktop map viewer in C++ with Qt. It reads local GeoJSON. It has not been deployed as a web service. Challenge: invalid polygons. I added geometry validation before rendering.','skills':'C++, Qt, geometry validation. Professional experience with Scala is not confirmed.'},['Explain what you built in Cobalt Atlas.','Did you release that as a web service?','Have you used Scala professionally? If not, how would you fix a parser bug?','What is the difference between a checksum and a cryptographic hash?'])]
for profile,(context,qs) in enumerate(profiles,1):
 ctx=index_data(context);history=[]
 for i,q in enumerate(qs,1):
  d={};m,cat=build_messages(ctx,q,history,diagnostics=d);chunks=[]
  answer,metrics=generate(client,m,chunks.append,diagnostics=d)
  print(json.dumps(dict(profile=profile,id=i,question=q,answer=answer,category=cat,entity=d.get('active_entity'),chunks=len(chunks),metrics=metrics)),flush=True)
  history.append(dict(question=q,answer=answer,category=cat,active_entity=d.get('active_entity','')));history=history[-4:]
