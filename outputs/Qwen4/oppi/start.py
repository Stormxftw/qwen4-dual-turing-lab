"""Project-local Oppi default. Runs one fresh task or a matched comparison."""
import argparse,datetime,subprocess,sys
from pathlib import Path
from bridge import image
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('task',choices=['Binwise','Wayfare'],nargs='?',default='Binwise')
p.add_argument('--compare',action='store_true',help='add stock Pi as a second arm')
p.add_argument('--check',action='store_true',help='check the installed runtime and stop')
a=p.parse_args()
def capture(*args):return subprocess.check_output(args,cwd=root,text=True).strip()
if capture('docker','image','inspect','q4t-oppi:7524422-pi1.12.0','--format','{{.Id}}')!=image:
 sys.exit('Image ID changed. Review the build before updating bridge.py.')
if capture('docker','run','--rm','--pull=never','--network','none','--read-only','--tmpfs','/tmp',image,'--version')!='1.12.0':
 sys.exit('Pi version mismatch')
print('Pi 1.12.0 / Oppi 7524422 / Qwen4 8K',flush=True)
if not a.check:
 out=a.task+'-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 print(root/out,flush=True)
 subprocess.run([sys.executable,'-B','-u','lab.py',a.task,out,'Oppi']+(['Pi'] if a.compare else []),cwd=root,check=True)
