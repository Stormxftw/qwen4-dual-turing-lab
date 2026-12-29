from pathlib import Path
import json,hashlib,csv,difflib,sys
def load(p):return json.loads(p.read_text(encoding='utf8'))
rows=[]
for task,pair,seed in [('Binwise','pair02','../trial06-final/seed'),('Wayfare','pair03','../autonomy/run-20261229T071847Z/app')]:
 if not Path(pair).exists():continue
 for arm in ['Oppi','Pi']:
  d=Path(pair)/arm
  design=load(d/'design.json')
  if arm=='Oppi':prev=design
  for key in ['task','image','args','sha256']:assert design[key]==prev[key]
  for k,h in design['sha256'].items():assert hashlib.sha256((Path('pair02/lab.py') if pair=='pair02' and Path(k).as_posix()=='oppi/lab.py' else Path('..')/k).read_bytes()).hexdigest()==h
  end=load(d/'end.json')
  changes=''
  for f in Path(seed).iterdir():
   result=(d/'app'/f.name)
   assert hashlib.sha256(result.read_bytes()).hexdigest()==end['hashes'][f.name]
   changes+=''.join(difflib.unified_diff(f.read_text(encoding='utf8').splitlines(True),result.read_text(encoding='utf8').splitlines(True),'seed/'+f.name,'final/'+f.name))
  (d/'changes.diff').write_bytes(changes.encode())
  led=list(csv.DictReader((d/'ledger.csv').open()))
  for row in led:
   req=load(d/('turn-%02d'%int(row['turn']))/'request.json')
   assert req['temperature']==0 and req['seed']==42 and req['max_tokens']==2350
   assert ('You are oppi' in req['messages'][0]['content'])==(arm=='Oppi')
   assert {t['function']['name'] for t in req['tools']}=={'read','write','edit','bash'}
  scores=load(d/'scores.json')
  def total(k):return sum(float(r[k]) for r in led)
  assert total('input')==end['input'] and total('output')==end['output']
  summary=dict(task=task,arm=arm,turns=len(led),wall=end['wall'],input=end['input'],generated=end['output'],first_input=led[0]['input'],peak=max(int(r['input'])+int(r['output']) for r in led),prefill=round(total('prefill_ms')/1000,3),decode=round(total('decode_ms')/1000,3),stop=end['reason'],ok=all(x['ok'] for x in scores.values()))
  for w in ['1280','390']:
   summary[w]=sum(v['report']['passed'] for k,v in scores.items() if k.startswith(w))
  rows.append(summary)
  print(summary)
with open('comparison.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
