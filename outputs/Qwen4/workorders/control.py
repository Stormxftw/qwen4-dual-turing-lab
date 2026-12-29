from grade import *
from bridge import run
d=Path('control');d.mkdir(exist_ok=True)
def handle(x):
 assert not x['files']
 r=x['request']
 assert 'You are oppi' in r['messages'][0]['content']
 return dict(stop=True)
print(run(True,{},Path('TASK.md').read_text(),d,handle))
for k,steps in dict(gate=PUBLIC,**HIDDEN).items():
 r=check({'index.html':'<title>empty</title>'},d,steps,390,k)
 assert r['failed'] and not r['errors'],r
 print(k,'blank rejected')
print('controls complete')
