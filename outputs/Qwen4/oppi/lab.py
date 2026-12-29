from bridge import run,image,here
import sys,subprocess,json,time,hashlib,datetime,csv,urllib.error
from pathlib import Path
appname=sys.argv[1]
source=here.parent/{'Binwise':'trial06-final','Wayfare':'repair05'}[appname]
sys.path.insert(0,str(source))
from runtime import lab,command,tuned,port
from grade import public,seed_files
from checks import browser
def save(path,x):path.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def session(mode,out):
 port()
 d=out/mode;d.mkdir()
 files=seed_files()
 task=(source/'TASK.md').read_text().strip()+' Use the file tools in this directory. No external dependencies. Only the existing app files are collected. A passing browser check ends the session automatically.'
 paths=[here/n for n in ['text_blocks.py','bridge.py','bridge.cjs','lab.py','Dockerfile','current/extension/oppi.ts','current/lock/package-lock.json','PROTOCOL.md']]+[source/n for n in ['grade.py','checks.py','runtime.py','TASK.md']]
 design=dict(start=now(),mode=mode,task=task,args=command(),image=image,sha256={str(p.relative_to(here.parent)):digest(p) for p in paths})
 save(d/'design.json',design)
 start=time.monotonic()
 state=dict(last=files,reason='pi exit',turn=0)
 rows=[]
 def check(snapshot):
  if snapshot==state['last']:return None
  state['last']=snapshot
  t=d/f"revision-{state['turn']:02}";t.mkdir()
  save(t/'source.json',snapshot)
  report=public(snapshot,t)
  mobile=browser(snapshot,'document.title',390,t/'mobile.png')
  report['mobile_width']=max(mobile['ui']['width'],mobile['ui']['scroll'])
  report['errors']+=mobile['errors']
  save(t/'public-report.json',report)
  print(mode,'public',report['passed'],report['total'],flush=True)
  if report['passed']==report['total']==13 and not report['errors'] and report['mobile_width']<=390 and max(report['width'],report['scroll'])<=1280:
   state['reason']='automatic submission'
  return report
 def handle(obj):
  snapshot=obj['files']
  report=check(snapshot)
  if state['reason']=='automatic submission':return dict(stop=True)
  if state['turn']>=24:
   state['reason']='turn cap';return dict(stop=True)
  state['turn']+=1
  t=d/f"turn-{state['turn']:02}";t.mkdir()
  req=obj['request'];save(t/'pi-request.json',req)
  assert ('You are oppi' in req['messages'][0]['content'])==(mode=='Oppi')
  body={k:req[k] for k in ('messages','tools') if k in req}
  from text_blocks import message_text
  message_text(body['messages'])
  if report:body['messages'].append(dict(role='user',content='Automated public check: '+json.dumps(report)[:900]))
  body.update(model=lab.ALIAS,temperature=0,seed=42,max_tokens=2350,cache_prompt=False,stream=False,chat_template_kwargs=dict(enable_thinking=False))
  save(t/'request.json',body)
  try:r=lab.api('v1/chat/completions',body,timeout=360)
  except urllib.error.HTTPError as e:
   details=e.read().decode();(t/'http-error.txt').write_text(details)
   state['reason']='HTTP '+str(e.code);print(details[:350],flush=True);return dict(stop=True)
  save(t/'response.json',r)
  info=r['timings'];c=r['choices'][0];msg=c['message']
  tools=','.join(v['function']['name'] for v in msg.get('tool_calls',[]))
  rows.append(dict(turn=state['turn'],input=info['prompt_n'],output=info['predicted_n'],prefill_ms=info['prompt_ms'],decode_ms=info['predicted_ms'],tools=tools,finish=c['finish_reason']))
  print(mode,rows[-1],flush=True)
  return dict(completion=r)
 print(now(),mode,flush=True)
 with (d/'server.log').open('wb') as log,subprocess.Popen(command(),env=lab.server_environment(),stdout=log,stderr=log) as proc:
  try:
   tuned.trim_after_load(proc)
   assert lab.api('props')['default_generation_settings']['n_ctx']==8192
   result=run(mode=='Oppi',files,task,d,handle)
   final=result['files']
   assert set(final)<=set(files)
   check(final)
  finally:
   if proc.poll() is None:proc.terminate()
 (d/'app').mkdir()
 for k,v in final.items():(d/'app'/k).write_bytes(v.encode())
 with (d/'ledger.csv').open('w',newline='') as f:
  if rows:
   w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 end=dict(end=now(),reason=state['reason'],wall=round(time.monotonic()-start,3),input=sum(x['input'] for x in rows),output=sum(x['output'] for x in rows),hashes={k:digest(d/'app'/k) for k in final})
 save(d/'end.json',end);print(mode,end['reason'],end['wall'],flush=True)
if __name__=='__main__':
 out=Path(sys.argv[2])
 out.mkdir()
 modes=sys.argv[3:] or ['Oppi']
 assert all(m in ['Oppi','Pi'] for m in modes)
 for mode in modes:session(mode,out)
 for mode in modes:subprocess.run([sys.executable,'-B',str(source/'grade.py'),str(out/mode)],check=True)
