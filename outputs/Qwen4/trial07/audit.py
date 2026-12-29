from runner import *
import csv
def load(p):return json.loads(p.read_text(encoding='utf8'))
def hashes(f):return {k:sha(v) for k,v in f.items()}
d=root/task
design=load(d/'design.json')
assert all(sha(read(n))==h for n,h in design['source'].items())
assert all(sha((root/n).read_text())==h for n,h in design['controller'].items())
prior=origin/('run-20261229T125527Z' if task=='Wayfare' else 'B')
base=seed_files()
assert hashes(base)==design['seed']
original=base.copy()
active=base.copy()
known={revision(base):greens(origin/'baseline/1280')}
draft=False
lost=[]
rows=[]
trace=[]
for t in sorted(d.glob('turn-*')):
 req=load(t/'request.json')
 reply=load(t/'response.json')
 raw=reply['choices'][0]['message']['content']
 e=load(t/'tool.json')
 m=reply['timings']
 assert req['seed']==42 and req['max_tokens']==2350 and req['temperature']==0 and req['messages'][0]['content']==system
 prompt=req['messages'][1]['content']
 if draft:assert info(base,active,lost,clip) in prompt
 assert ('FAILED DRAFT ACTIVE' in prompt)==draft
 old=prior/t.name
 same=old.exists() and req==load(old/'request.json')
 sameText=old.exists() and raw==load(old/'response.json')['choices'][0]['message']['content']
 record=dict(working=base['app.js'],active=active['app.js'],diff=diff(base,active),prompt=prompt,reply=raw,result=e['result'],system=system)
 startdraft=draft
 if (t/'decision.json').exists():
  x=load(t/'decision.json')
  _,k=apply(active,raw)
  assert active[k].encode()==(t/k).read_bytes()
  a,b=revision(base),revision(active)
  assert x['prior']==a and x['candidate']==b and x['editing_draft']==draft
  assert diff(base,active).encode()==(t/'candidate.diff').read_bytes()
  record['candidate']=diff(base,active)
  if b not in known:known[b]=greens(t)
  if k in core:
   lost=losses(known[a],known[b],x['report'])
   assert lost==x['lost'] and decide(draft,lost)==e['status']==x['decision']
   base,active,draft=transition(base,active,e['status'])
  else:base[k]=active[k]
 elif e['status']=='discard':
  active=base.copy()
  draft=False
 elif e['status']=='ok' and raw.strip().split()[0].upper()=='READ':
  assert apply(active.copy(),raw)[0]==e['result']
 assert hashes(active)==e['hashes'] and hashes(base)==e['working'] and e['draft']==draft
 row=dict(turn=t.name,action=e['action'],status=e['status'],diff_in_prompt=startdraft,draft_after=draft,protected=len(known[revision(base)]),input=m['prompt_n'],output=m['predicted_n'],combined=m['prompt_n']+m['predicted_n'],prefill_ms=m['prompt_ms'],decode_ms=m['predicted_ms'],turn_seconds=e['seconds'],same_prior_request=same,same_prior_reply=sameText)
 rows.append(row)
 trace.append(dict(**record,**row))
end=load(d/'end.json')
assert end['turns']==len(rows) and end['hashes']==hashes(base)=={p.name:sha(p.read_bytes().decode()) for p in (d/'app').iterdir()}
(d/'changes.diff').write_bytes(diff(original,base).encode())
save(d/'trace.json',trace)
with (d/'ledger.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def total(k):return sum(r[k] for r in rows)
wall=(datetime.fromisoformat(end['utc'])-datetime.fromisoformat(design['start'])).total_seconds()
summary=dict(task=task,stop=end['reason'],turns=len(rows),drafts=sum(r['status']=='stage' for r in rows),rescued=sum(r['diff_in_prompt'] and r['status']=='promote' for r in rows),diff_prompts=total('diff_in_prompt'),diff_calls=sum(r['action'].upper().startswith('DIFF') for r in rows),wall=round(wall,3),prompt=total('input'),generated=total('output'),peak=max(r['combined'] for r in rows),prefill=round(total('prefill_ms')/1000,3),decode=round(total('decode_ms')/1000,3),decode_rate=round(1000*total('output')/total('decode_ms'),2))
print(summary)
save(d/'summary.json',summary)
