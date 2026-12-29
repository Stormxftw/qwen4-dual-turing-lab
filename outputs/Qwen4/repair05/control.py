from agent import apply,seed_files,Path,hashlib
for name in ['grade.py','runtime.py','checks.py','TASK.md','SKILLS.md','baseline/scores.json']:
 assert Path(name).read_bytes()==(Path('../repair04')/name).read_bytes(),name
for parent in ('../repair04','../repair03','../autonomy'):
 rows=(Path(parent)/'SHA256SUMS.txt').read_text().splitlines()
 for row in rows:
  h,f=row.split('  ',1)
  assert hashlib.sha256((Path(parent)/f).read_bytes()).hexdigest()==h,f
 print(parent,len(rows),'verified')
seed_files()
files={'app.js':'a\nb\nc\n'}
for c in ['PATCH app.js','APPEND app.js','WRITE app.js','REPLACE app.js 0 1','REPLACE app.js 3 2','REPLACE app.js 1 4','REPLACE ../app.js 1 1']:
 try:apply(files,c+'\nx')
 except ValueError:pass
 else:raise AssertionError(c)
assert files['app.js']=='a\nb\nc\n'
apply(files,'REPLACE app.js 1 2\nd\ne\nf')
assert files['app.js']=='d\ne\nf\nc\n'
apply(files,'REPLACE app.js 4 4\ng')
assert files['app.js']=='d\ne\nf\ng\n'
print('editor controls passed, matched baseline and grading scripts')
from guard import greens,losses
import json
old=Path('../repair04/run-20261229T124144Z')
g=greens(Path('baseline/1280'))
assert len(g)==10
for n in (2,3,5,9):
 t=old/f'turn-{n:02}'
 report=json.loads((t/'tool.json').read_text())['browser']
 current=greens(t)
 lost=losses(g,current,report)
 print(n,len(current),lost)
 assert bool(lost)==(n!=2)
 if not lost:g=current
assert len(g)==12 and losses(g,g,report)==[]
assert losses(g,g,dict(report,mobile_width=391))
assert losses(g,g,dict(report,errors=['error']))
assert losses(g, (g-{'money/net cents'})|{'blank/reject Q,,Z'},report)==['money/net cents']
print('guard controls passed')
