from pathlib import Path
import sys,subprocess,json
for k in ('baseline','reference'):
 scores=json.loads(Path(k,'scores.json').read_text())
 assert len(scores)==8
 if k=='reference':assert all(x['ok'] for x in scores.values())
 else:assert all(scores[w+'gate']['report']['passed']==10 for w in ['1280','390'])
for label in ('A','B'):
 assert not Path(label).exists()
for label in ('A','B'):
 subprocess.run([sys.executable,'-B','-u','agent.py',label],check=True)
 assert Path(label,'end.json').exists()
for label in ('A','B'):
 subprocess.run([sys.executable,'-B','-u','grade.py',label],check=True)
