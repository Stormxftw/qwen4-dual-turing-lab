from pathlib import Path
import subprocess,sys,urllib.request,socket,zipfile
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
for arm,port in [('Pi',19011),('Oppi',19012)]:
 home=Path('build',arm)/'app'
 url=f'http://127.0.0.1:{port}/'
 with subprocess.Popen([sys.executable,'-B','preview.py','--no-browser','--'+arm],stdout=subprocess.PIPE) as proc:
  try:
   assert proc.stdout.readline().startswith(url.encode())
   for f in ['','index.html','style.css','app.js']:
    assert op.open(url+f,timeout=4).read()==(home/(f or 'index.html')).read_bytes()
  finally:proc.terminate()
 zpath=arm+'-Workorders.zip'
 with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
  for name in ('index.html','app.js','style.css','README.md'):z.write(home/name,name)
 with zipfile.ZipFile(zpath) as z:
  for name in z.namelist():assert z.read(name)==(home/name).read_bytes()
 print(arm,'preview and ZIP verified')
with socket.socket() as sock:sock.bind(('127.0.0.1',18988))
