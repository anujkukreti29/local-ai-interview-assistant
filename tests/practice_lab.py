"""Local synthetic technical review; answers printed only, never saved."""
import sys,time,json,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from prompting import build_messages,load_context
from ollama_client import OllamaClient
QUESTIONS = [
 'What is Terminal-Bench and how is it different from Harbor?',
 'How would you make a Docker benchmark reproducible?',
 'How would you design a verifier that resists reward hacking?',
 'How do you evaluate reasoning without trusting a fluent explanation?',
 'What is the difference between an environment failure and an agent failure?',
 'What degree are you studying for?',
 'How many of your benchmark tasks were accepted?',
 'What were your exact employment dates at Ethara AI?']
if __name__=='__main__':
 config=json.loads(Path('config.json').read_text())
 client=OllamaClient(config['ollama_model'],temperature=config['temperature'],max_tokens=config['max_answer_tokens'],num_ctx=config['num_ctx'])
 context=load_context(Path('context'))
 for q in QUESTIONS:
  messages,category=build_messages(context,q)
  start=time.perf_counter(); buffer=[]; sentence=[]
  def token(t):
   buffer.append(t)
   if not sentence and re.search(r'[.!?](?:\s|$)', ''.join(buffer)): sentence.append(time.perf_counter()-start)
  answer,metrics=client.chat_stream(messages,token)
  print(json.dumps(dict(question=q,category=category,answer=answer,first_sentence=sentence[0] if sentence else None,**metrics)),flush=True)
