import json,sys,difflib,hashlib,csv
from datetime import datetime
from pathlib import Path
from grade import BASE,seed_files
def read(p):return json.loads(p.read_text(encoding='utf8'))
d=Path(sys.argv[1])
rows=list(csv.DictReader((d/'ledger.csv').open()))
print('wall',(datetime.fromisoformat(read(d/'end.json')['utc'])-datetime.fromisoformat(read(d/'design.json')['start'])).total_seconds())
for item in [Path('baseline'),d]:
 scores=read(item/'scores.json')
 for width in ['1280','390']:
  s=[v for k,v in scores.items() if k.startswith(width)]
  if s:print(item,width,sum(v['report']['passed'] for v in s),sum(v['expected'] for v in s),all(v['ok'] for v in s))
delta=''
for k,v in seed_files().items():
 new=(d/'app'/k).read_text(encoding='utf8')
 delta+=''.join(difflib.unified_diff(v.splitlines(True),new.splitlines(True),'a/'+k,'b/'+k))
(d/'changes.diff').write_bytes(delta.encode())
print(delta[:1800])
entries=(BASE.parent/'SHA256SUMS.txt').read_text().splitlines()
for line in entries:
 h,f=line.split('  ',1)
 assert hashlib.sha256((BASE.parent/f).read_bytes()).hexdigest()==h,f
print(len(entries),'original hashes verified')
