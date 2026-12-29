from agent import apply,revision,sha,seed_files
from guard import greens,losses
from pathlib import Path
import json,sys
d=Path(sys.argv[1])
def load(p):return json.loads(p.read_text(encoding='utf8'))
files=seed_files()
known={revision(files):greens(Path('baseline/1280'))}
prev=Path('../repair04/run-20261229T124144Z')
for t in sorted(d.glob('turn-*')):
 e=load(t/'tool.json')
 before=revision(files)
 req=load(t/'request.json')
 raw=load(t/'response.json')['choices'][0]['message']['content']
 print(t.name,e['status'], 'same request as 04', (prev/t.name).is_dir() and req==load(prev/t.name/'request.json'))
 if (t/'decision.json').exists():
  x=load(t/'decision.json')
  candidate=files.copy()
  _,name=apply(candidate,raw)
  assert (t/name).read_bytes()==candidate[name].encode()
  rev=revision(candidate)
  assert before==x['prior'] and rev==x['candidate']
  if rev not in known:known[rev]=greens(t)
  assert sorted(known[rev])==x['after'] and sorted(known[before])==x['before']
  lost=losses(known[before],known[rev],x['report'])
  assert lost==x['lost'] and bool(lost)==(e['status']=='rollback')
  if not lost:files=candidate
  print(len(known[before]),len(known[rev]),len(known[revision(files)]),len(lost))
 assert {k:sha(v) for k,v in files.items()}==e['hashes']
assert all((d/'app'/k).read_bytes()==v.encode() for k,v in files.items())
print('All candidate and retained hashes verified')
