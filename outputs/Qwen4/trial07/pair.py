from pathlib import Path
import sys,subprocess
def invoke(*args):subprocess.run([sys.executable,'-B','-u',*args],check=True)
tasks={'Wayfare':'repair05','Binwise':'trial06-final'}
assert not any(Path(t).exists() for t in tasks)
for task in tasks:invoke('runner.py',task)
for task,origin in tasks.items():
 assert all(Path(t,'end.json').is_file() for t in tasks)
 invoke('../'+origin+'/grade.py',task)
