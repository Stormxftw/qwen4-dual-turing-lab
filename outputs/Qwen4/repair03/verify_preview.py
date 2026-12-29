import preview,sys,subprocess,urllib.request,urllib.error,zipfile,socket
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
url='http://127.0.0.1:18994/'
for port in [18988,18994]:
 with socket.socket() as s:s.bind(('127.0.0.1',port))
with subprocess.Popen([sys.executable,"-B","preview.py","--no-browser"],stdout=subprocess.PIPE) as srv:
 try:
  assert srv.stdout.readline().startswith(url.encode())
  for f in preview.types:
   with op.open(url+f,timeout=5) as r:assert r.read()==(preview.home/f).read_bytes()
  assert op.open(url).read()==(preview.home/"index.html").read_bytes()
  try:op.open(url+"PLAN.md")
  except urllib.error.HTTPError as e:assert e.code==404
  else:raise RuntimeError("Expected 404")
 finally:
  if srv.poll() is None:srv.terminate()
with zipfile.ZipFile('Wayfare-Trial03.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in [*preview.types,'README.md']:
  if (preview.home/f).exists():z.write(preview.home/f,f)
with zipfile.ZipFile('Wayfare-Trial03.zip') as z:
 for f in z.namelist():assert z.read(f)==(preview.home/f).read_bytes()
print('Static web assets and zip contents verified')
