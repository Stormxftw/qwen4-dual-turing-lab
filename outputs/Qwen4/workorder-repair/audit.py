from pathlib import Path
import csv,json,hashlib
def load(f):return json.loads(f.read_text(encoding='utf8'))
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
summary=[]
for arm in ('Pi','Oppi'):
 d=Path('build',arm)
 design=load(d/'design.json')
 if arm=='Pi':base=design
 for k in ['args','task','image','sha256']:assert design[k]==base[k]
 for path,h in design['sha256'].items():assert digest(Path('..',path))==h,path
 assert design['args'][design['args'].index('-c')+1]=='8192'
 seed=Path('../workorders/build',arm)
 assert design['seed_hashes']==load(seed/'end.json')['hashes']=={p.name:digest(p) for p in (seed/'app').iterdir()}
 final=load(d/'end.json')
 assert final['hashes']=={p.name:digest(p) for p in (d/'app').iterdir()}
 if list(d.glob('revision-*')):
  last=load(sorted(d.glob('revision-*'))[-1]/'source.json')
  assert all((d/'app'/k).read_bytes()==v.encode() for k,v in last.items())
 led=list(csv.DictReader((d/'ledger.csv').open()))
 for row in led:
  t=d/('turn-%02d'%int(row['turn']))
  q=load(t/'request.json')
  assert q['seed']==42 and q['temperature']==0 and not q['cache_prompt'] and q['max_tokens']==2350
  m=load(t/'response.json')['timings']
  assert m['prompt_n']==int(row['input']) and m['predicted_n']==int(row['output'])
 def total(k):return sum(float(x[k]) for x in led)
 assert total('input')==final['input'] and total('output')==final['output']
 result=load(d/'scores.json')
 s=dict(arm=arm,stop=final['reason'],wall=final['wall'],turns=len(led),input=final['input'],output=final['output'],peak=max((int(x['input'])+int(x['output']) for x in led),default=0),prefill_s=round(total('prefill_ms')/1000,3),decode_s=round(total('decode_ms')/1000,3))
 for width in ['1280','390']:
  groups=[v for k,v in result.items() if k.startswith(width)]
  assert sum(g['expected'] for g in groups)==48
  s['passes_'+width]=sum(g['report']['passed'] for g in groups)
  s['workflow_errors_'+width]=sum(x['what']=='workflow error' for g in groups for x in g['report']['failed'])
  s['executed_'+width]=sum(g['report']['total'] for g in groups)-s['workflow_errors_'+width]
  s['ok_'+width]=all(g['ok'] for g in groups)
 extra=load(d/'extended.json')
 for w in ('390','1280'):
  for tag in ('prices','layout'):
   g=extra[w+tag]
   r=g['report']
   s[tag+w]=r['passed']
   s[tag+w+'_ok']=g['ok']
   s[tag+w+'_skipped']=g['expected']-r['total']+sum(v['what']=='workflow error' for v in r['failed'])
 import difflib
 diff=[]
 for p in sorted((d/'app').iterdir()):
  old=(seed/'app'/p.name).read_bytes().decode().splitlines(True)
  diff.extend(difflib.unified_diff(old,p.read_bytes().decode().splitlines(True),'original/'+p.name,'submitted/'+p.name))
 (d/'changes.diff').write_bytes(''.join(diff).encode())
 print(s);summary.append(s)
with open('comparison.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=summary[0]);w.writeheader();w.writerows(summary)
