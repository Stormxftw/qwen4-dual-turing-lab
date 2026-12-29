from runner import *
prior=json.loads(read('run-20261229T125527Z/design.json' if task=='Wayfare' else 'B/design.json'))
assert all(sha(read(n))==h for n,h in prior['hashes'].items())
assert prior['args']==command() and prior['task']==read('TASK.md') and prior['skills']==read('SKILLS.md') and prior['system']==system
base=seed_files()
prev=origin/('run-20261229T125527Z' if task=='Wayfare' else 'B')
for t in sorted(prev.glob('turn-*/decision.json')):
 x=json.loads(t.read_text())
 f=base.copy()
 _,k=apply(f,json.loads((t.parent/'response.json').read_text())['choices'][0]['message']['content'])
 if x['lost']:break
 base=f
assert decide(False,x['lost'])=='stage'
snap=base.copy()
base,f,flag=transition(base,f,'stage')
assert flag and base==snap and base!=f and diff(base,f,k).startswith('--- protected/')
assert 'FAILED DRAFT ACTIVE' in info(base,f,x['lost'],clip)
assert apply(base.copy(),'READ '+k)[0]!=apply(f.copy(),'READ '+k)[0]
assert transition(base,f,decide(True,['lost']))==(snap,snap,False)
apply(f,'REPLACE '+k+' 1 1\n// temporary')
assert base==snap and transition(base,f,decide(True,[]))==(f,f,False)
print(task,'input hashes, draft isolation, diff, read, corrective edit, promotion and failure restore passed')
