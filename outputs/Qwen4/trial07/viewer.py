import json
from pathlib import Path
data={task:json.loads(Path(task,'trace.json').read_text(encoding='utf8')) for task in ('Wayfare','Binwise')}
style=Path('../Binwise-context.html').read_text(encoding='utf8').split('<style>')[1].split('</style>')[0]
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Trial 07 · Draft replay</title><style>STYLE</style>
<small>LOCAL ML LAB &nbsp; / &nbsp; TRIAL 07</small>
<h1>Protected copy and failed draft</h1>
<p>Pick a turn to see the exact message and reply. The archive also shows both source versions at the start of that turn. Only the prompt and system message were sent as input.</p>
<nav id="tabs"></nav><main><section id="Wayfare"></section><section id="Binwise"></section></main>
<footer><small>Green = input. Amber = output. Gray = unused capacity out of 8,192. Diff in prompt may be clipped. Archive changes are shown in full. Protected scores are after each turn. Offline replay only.</small></footer>
<script>
const data=DATA, tabs=document.querySelector('nav'), views={diff:'Draft diff before turn',prompt:'User message',system:'System message',reply:'Qwen reply',result:'Tool result',candidate:'Proposed changes',active:'Active JS before',working:'Protected JS before'},pos={};
let key='diff';
for(const [name,rows] of Object.entries(data))pos[name]=Math.max(0,rows.findIndex(r=>r.diff_in_prompt));
function show(){
tabs.replaceChildren();
for(const [k,label] of Object.entries(views)){const b=document.createElement('button');b.textContent=label;b.setAttribute('aria-pressed',k===key);b.onclick=()=>{key=k;show()};tabs.append(b)}
for(const [name,rows] of Object.entries(data)){
const s=document.getElementById(name),r=rows[pos[name]];s.replaceChildren();
function el(tag,v){const e=document.createElement(tag);e.textContent=v;s.append(e);return e}
el('h2',name);const m=el('select','');m.style.maxWidth='100%';m.setAttribute('aria-label',name+' turn');
rows.forEach((row,i)=>m.add(new Option((i+1)+' · '+row.action,i)));m.value=pos[name];m.onchange=()=>{pos[name]=+m.value;show()};
let bar=el('div','');bar.className='bar';for(const [k,tag] of [['input','b'],['output','i']]){const b=document.createElement(tag);b.style.width=r[k]*100/8192+'%';bar.append(b)}
el('small',r.input+' in + '+r.output+' out = '+r.combined+' tokens');
el('h3',r.status+' · '+r.protected+'/13 protected · '+(r.diff_in_prompt?'Draft visible':'Working copy'));
const box=el('pre','');for(const l of (r[key]||'No changes proposed').split(String.fromCharCode(10))){const line=document.createElement('span');line.textContent=l;if(l.startsWith('+'))line.style.color='#d6f589';if(l.startsWith('-'))line.style.color='#ffaca0';box.append(line,String.fromCharCode(10))}
}}
show()
</script>""".replace('STYLE',style).replace('=DATA,','='+json.dumps(data).replace('<',r'\u003c')+',')
Path('Replay.html').write_text(html,encoding='utf8')
