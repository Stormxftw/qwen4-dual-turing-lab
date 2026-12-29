from pathlib import Path
import csv,json
from datetime import datetime
def read(f):return json.loads(f.read_text(encoding='utf8'))
comparison=[]
for d in (Path('../repair03/run-20261229T121206Z'),Path('../repair04/run-20261229T124144Z'),Path('run-20261229T125527Z')):
 design=read(d/'design.json')
 end=read(d/'end.json')
 rows=list(csv.DictReader((d/'ledger.csv').open()))
 if not comparison:base=design
 for k in ['args','task','skills','image']:assert base[k]==design[k]
 for row in rows:
  req=read(d/row['turn']/'request.json')
  assert req['seed']==42 and req['temperature']==0 and req['max_tokens']==2350
 def total(k):return sum(float(r[k]) for r in rows)
 comparison.append(dict(run=d.name,reason=end['reason'],turns=len(rows),wall_s=round((datetime.fromisoformat(end['utc'])-datetime.fromisoformat(design['start'])).total_seconds(),3),prompt=int(total('prompt')),generated=int(total('generated')),peak=max(int(r['combined']) for r in rows),prefill_s=round(total('prefill_ms')/1000,3),decode_s=round(total('decode_ms')/1000,3),decode_tps=round(1000*total('generated')/total('decode_ms'),2),errors=sum(r['status']=='error' for r in rows),blocked=sum(r['status']=='blocked' for r in rows)))
with open('comparison.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=comparison[0])
 w.writeheader()
 w.writerows(comparison)
