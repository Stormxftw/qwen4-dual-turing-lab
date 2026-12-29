import csv,json
from pathlib import Path
allruns={}
for task,folder in [('Work orders','build')]:
 allruns[task]={}
 for arm in ('Pi','Oppi'):
  d=Path(folder,arm)
  data=[]
  for row in csv.DictReader((d/'ledger.csv').open()):
   t=d/('turn-%02d'%int(row['turn']))
   req=json.loads((t/'request.json').read_text(encoding='utf8'))
   reply=json.loads((t/'response.json').read_text(encoding='utf8'))['choices'][0]['message']
   data.append(dict(**row,reply=json.dumps(reply,indent=2),messages=json.dumps(req['messages'],indent=2),system=req['messages'][0]['content'],schema=json.dumps(req['tools'],indent=2),diff=(d/'app/app.js').read_text(encoding='utf8') if (d/'app/app.js').exists() else 'No script emitted'))
  allruns[task][arm]=data
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Local Qwen Â· Oppi vs Pi</title>
<style>body{background:#f4f4ef;color:#163632;font:16px system-ui;max-width:1400px;margin:3vw auto;padding:0 3vw}select{font:inherit;padding:8px;border:1px solid #9dafaa;border-radius:8px;background:white;color:inherit;max-width:100%}section{background:white;padding:20px;border-radius:14px}main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin-top:18px}pre{color:#e4f6ee;background:#15332e;font:14px/1.55 Consolas,monospace;padding:16px;white-space:pre-wrap;overflow-wrap:anywhere;max-height:54vh;overflow:auto}h2{margin-top:0}.bar{display:flex;background:#eee;border-radius:8px;overflow:hidden;height:16px;margin-top:18px}.bar b{background:#16786c}.bar i{background:#d1861f}section{min-width:0}@media(max-width:760px){main{grid-template-columns:1fr}}</style>
<small>LOCAL ML LAB &nbsp; / &nbsp; QWEN4 &nbsp; / &nbsp; 8K</small>
<h1>Work orders · Pi and Oppi</h1>
<p>Green shows input, amber shows generation and gray shows unused context. Each arm has its own turn selector. All data is archived locally.</p>
<select aria-label="Task" id="task"><option>Work orders</option></select>
<select aria-label="View" id="view"><option value="reply">Model response</option><option value="system">System prompt</option><option value="schema">Tool definitions</option><option value="messages">Model input messages</option><option value="diff">Final JavaScript</option></select>
<main></main>
<script>
const runs=DATA;
const task=document.querySelector('#task'),view=document.querySelector('#view'),main=document.querySelector('main');
let pos={Pi:0,Oppi:0};
function show(){main.replaceChildren(); for(const name of ['Pi','Oppi']){
const rows=runs[task.value][name],r=rows[pos[name]],s=document.createElement('section');main.append(s);
function add(tag,v){let n=document.createElement(tag);n.textContent=v;s.append(n);return n}
add('h2',name==='Pi'?'Stock Pi':'Pi + Oppi');const m=add('select','');m.setAttribute('aria-label',name+' turn');rows.forEach((x,i)=>m.add(new Option('Turn '+(i+1)+' Â· '+x.tools,i)));m.value=pos[name];m.onchange=()=>{pos[name]=+m.value;show()};
let b=add('div','');b.className='bar';for(const [k,tag] of [['input','b'],['output','i']]){let n=document.createElement(tag);n.style.width=r[k]*100/8192+'%';b.append(n)}
add('p',r.input+' in + '+r.output+' out Â· '+((+r.prefill_ms + +r.decode_ms)/1000).toFixed(2)+' s inference');
add('pre',r[view.value])}}
task.onchange=()=>{pos={Pi:0,Oppi:0};show()};view.onchange=show;show()
</script>""".replace('=DATA;', '='+json.dumps(allruns).replace('<',r'\u003c')+';')
Path('Replay.html').write_text(html,encoding='utf8')
