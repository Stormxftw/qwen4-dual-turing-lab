from pathlib import Path
import json,subprocess,sys,os,uuid,threading
here=Path(__file__).resolve().parent
image='sha256:c14ee6909f8d24a995da7fb30a593d292799015e1ddd30f316c3d3d283071675'
def run(oppi,files,task,d,handle):
 name='q4t-pi-'+uuid.uuid4().hex[:12]
 args=['docker','run','--rm','--pull=never','--name',name,'--network=none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges','--pids-limit=100','--user=1000:1000','--cpus=2','--memory=1g','--tmpfs','/tmp:rw,nosuid,nodev,size=128m','--entrypoint=node','-i',image,'-e',(here/'bridge.cjs').read_text(encoding='utf-8-sig')]
 def stop():
  subprocess.run(['docker','stop','-t','1',name],capture_output=True,timeout=30)
 timeout=threading.Timer(1200,stop)
 with (d/'stderr.log').open('wb') as err,(d/'events.jsonl').open('w',encoding='utf8') as events,subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err) as p:
  def send(data):
   p.stdin.write((json.dumps(data)+'\n').encode());p.stdin.flush()
  try:
   timeout.start()
   send(dict(start=True,oppi=oppi,files=files,task=task))
   while True:
    line=p.stdout.readline(2000000)
    if not line: raise RuntimeError((d/'stderr.log').read_text(errors='replace')[-800:])
    obj=json.loads(line)
    if 'event' in obj:print(obj['event'],file=events,flush=True)
    if 'finished' in obj:
     p.wait(timeout=30)
     return obj
    if 'request' in obj:
     assert set(obj['files'])<={'app.js','style.css','index.html','README.md'}
     send(handle(obj))
  finally:
   timeout.cancel()
   if p.poll() is None:stop()
if __name__=='__main__':
 for mode in (True,False):
  d=Path('probe-'+('oppi' if mode else 'pi'));d.mkdir(exist_ok=True)
  calls=[]
  def mock(obj):
   r=obj['request'];calls.append(r)
   (d/f'{len(calls)}.json').write_text(json.dumps(r,indent=2))
   if len(calls)==1:
    print(r['messages'][0]['content'][:80],[t['function']['name'] for t in r['tools']],flush=True)
    msg=dict(role='assistant',content=None,tool_calls=[dict(id='call_1234',type='function',function=dict(name='read',arguments=json.dumps({'path':'test.txt'})))])
   else:msg=dict(role='assistant',content='Done')
   return dict(completion=dict(id='mock',created=1,model=r['model'],choices=[dict(message=msg,finish_reason='stop')],usage=dict(prompt_tokens=50,completion_tokens=5,total_tokens=55)))
  print(run(mode,{'test.txt':'violet-251'},'Read test.txt',d,mock))
  assert len(calls)==2 and 'violet-251' in json.dumps(calls[1])
  assert ('You are oppi' in json.dumps(calls[0]))==mode
