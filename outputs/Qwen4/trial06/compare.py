import json,csv,sys,subprocess,hashlib,difflib
from pathlib import Path
from datetime import datetime
from agent import apply,revision,seed_files,sha,greens,losses
def read(p):return json.loads(p.read_text(encoding='utf8'))
summary=[]
for d in (Path('A'),Path('B')):
 subprocess.run([sys.executable,'-B','audit.py',d.name],check=True)
 design=read(d/'design.json')
 end=read(d/'end.json')
 assert design['rollback']==(d.name=='B')
 if d.name=='A':first=design
 for k in ('args','task','system','image','skills','hashes'):assert design[k]==first[k]
 files=seed_files()
 tracked={revision(files):greens(Path('baseline/1280'))}
 nloss=0
 for t in sorted(d.glob('turn-*')):
  e=read(t/'tool.json')
  req=read(t/'request.json')
  assert req['seed']==42 and req['temperature']==0 and req['max_tokens']==2350
  raw=read(t/'response.json')['choices'][0]['message']['content']
  if (t/'decision.json').exists():
   x=read(t/'decision.json')
   proposal=files.copy()
   _,k=apply(proposal,raw)
   assert (t/k).read_bytes()==proposal[k].encode()
   old,new=revision(files),revision(proposal)
   assert x['prior']==old and x['candidate']==new
   if new not in tracked:tracked[new]=greens(t)
   lost=losses(tracked[old],tracked[new],x['report'])
   assert x['lost']==lost
   nloss+=int(bool(lost))
   assert (e['status']=='rollback')==(bool(lost) and d.name=='B')
   if e['status']!='rollback':files=proposal
  assert {k:sha(v) for k,v in files.items()}==e['hashes']
 delta=''
 for k,v in seed_files().items():
  delta+=''.join(difflib.unified_diff(v.splitlines(True),files[k].splitlines(True),'a/'+k,'b/'+k))
 (d/'changes.diff').write_bytes(delta.encode())
 rows=list(csv.DictReader((d/'ledger.csv').open()))
 def total(k):return sum(float(r[k]) for r in rows)
 scores=read(d/'scores.json')
 assert len(scores)==8
 summary.append(dict(arm=d.name,reason=end['reason'],turns=len(rows),regressions=nloss,rollbacks=sum(r['status']=='rollback' for r in rows),wall_s=round((datetime.fromisoformat(end['utc'])-datetime.fromisoformat(design['start'])).total_seconds(),3),prompt=int(total('prompt')),generated=int(total('generated')),peak=max(int(r['combined']) for r in rows),prefill_s=round(total('prefill_ms')/1000,3),decode_s=round(total('decode_ms')/1000,3),decode_tps=round(1000*total('generated')/total('decode_ms'),2),checks=all(v['ok'] for v in scores.values()),edits=sum(r['action'].startswith('REPLACE') and r['status']=='ok' for r in rows)))
with open('comparison.csv','w',newline='') as out:
 w=csv.DictWriter(out,fieldnames=summary[0])
 w.writeheader()
 w.writerows(summary)
for i in range(1,1+min(s['turns'] for s in summary)):
 a,b=[Path(d)/f'turn-{i:02}' for d in 'AB']
 def text(t):return read(t/'response.json')['choices'][0]['message']['content']
 print(i,'same payload',read(a/'request.json')==read(b/'request.json'),'same reply',text(a)==text(b))
print('same final files',read(Path('A/end.json'))['hashes']==read(Path('B/end.json'))['hashes'])
