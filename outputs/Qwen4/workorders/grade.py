import sys,json
from pathlib import Path
from offline import browser
COMMON="""(async()=>{
const $=id=>document.getElementById(id),pause=()=>new Promise(r=>setTimeout(r,70)),T=[],
rows=()=>Array.from(document.querySelectorAll('.order')).filter(x=>x.getBoundingClientRect().width>0),
txt=e=>e.innerText.trim(),field=(id,v)=>{let e=$(id);if(!e)throw Error('Missing '+id);e.value=v;for(const t of ['input','change'])e.dispatchEvent(new Event(t,{bubbles:true}))},
eq=(what,got,expected)=>T.push({what,got,expected,ok:JSON.stringify(got)===JSON.stringify(expected)}),
click=async e=>{if(!e)throw Error('Missing button');e.click();await pause()},
save=()=>click($('save')),add=async (...vs)=>{['customer','equipment','description','parts','hours','rate','status'].forEach((k,i)=>field(k,vs[i]));await save()},
find=s=>rows().find(e=>txt(e).includes(s)),edit=s=>click(find(s)?.querySelector('button.edit')),
stage=s=>txt(find(s).querySelector('.stage')),cost=s=>{const v=txt(find(s).querySelector('.total')).replace(/[$,\\s]/g,'');return /^\\d+\\.\\d{2}$/.test(v)?Math.round(Number(v)*100):null},
fit=()=>document.documentElement.scrollWidth<=innerWidth,
only=s=>rows().length===1&&!!find(s);
window.alert=()=>{};window.confirm=()=>true;
try{
"""
PUBLIC=["""eq('empty',rows().length,0);eq('default',$('status').value,'Received');
await add('Rae','Amp','Crackle',12.5,1.5,40,'Received');eq('created',only('Rae'),true);
eq('equipment and job',!!find('Amp')&&!!find('Crackle'),true);eq('total cents',cost('Amp'),7250);
await edit('Amp');eq('edit loaded',$('customer').value,'Rae');field('status','Diagnosing');field('parts',15);await save();
eq('one after edit',rows().length,1);eq('recalculated',cost('Amp'),7500);eq('stage',stage('Amp'),'Diagnosing');""",
"""eq('persisted',only('Amp'),true);eq('stage reload',stage('Amp'),'Diagnosing');eq('cost reload',cost('Amp'),7500);
await add('Lee','Mixer','Noise',0,1,20,'Received');eq('two records',rows().length,2);
field('search','rAe');await pause();eq('search',only('Amp'),true);field('search','');field('filter','Received');await pause();eq('filter',only('Mixer'),true);"""]
HIDDEN={
'ledger':["""await add('Kay','Drill','Switch',0,0,0,'Received');eq('zero',cost('Drill'),0);
await add('Kay','Saw','Cable',1.23,0.5,3.33,'Diagnosing');eq('duplicate customer',rows().length,2);eq('half cents',cost('Saw'),290);
await edit('Drill');field('status','Diagnosing');await save();eq('step 2',stage('Drill'),'Diagnosing');
await edit('Drill');field('status','Repairing');field('description','New motor');field('hours','2.25');field('rate','45.50');field('parts','10.20');await save();
eq('step 3',stage('Drill'),'Repairing');eq('new total',cost('Drill'),11258);eq('changed description',!!find('New motor'),true);
eq('other intact',cost('Saw'),290);""",
"""eq('two reload',rows().length,2);eq('persist edit',stage('Drill'),'Repairing');await edit('Drill');field('status','Completed');await save();eq('step 4',stage('Drill'),'Completed');
field('search','riLL');await pause();eq('equipment search',only('Drill'),true);field('filter','Diagnosing');await pause();eq('intersection',rows().length,0);
field('search','kaY');await pause();eq('both filters',only('Saw'),true);field('filter','All');field('search','');await pause();eq('clear',rows().length,2);""",
"""eq('complete persisted',stage('Drill'),'Completed');eq('no duplicate edits',rows().length,2);eq('order total persisted',cost('Drill'),11258);"""],
'invalid':["""for(const [i,v] of [[0,'   '],[1,'  '],[2,'   '],[3,-1],[4,-1],[5,-1],[3,'1.239'],[5,''],[4,'0.123']]){
const args=['Mo','Test','Inspect',2,1,3,'Received'];args[i]=v;await add(...args);eq('reject '+i+' '+v,rows().length,0)}
""","""eq('no invalid saved',rows().length,0);"""],
'literal':["""await add(' Eli ','Scope','<b>Fuse</b>',2,0.25,4,'Received');eq('literal',!!find('<b>Fuse</b>'),true);eq('no markup',document.querySelectorAll('.order b').length===0||!Array.from(document.querySelectorAll('.order b')).some(e=>txt(e)==='Fuse'),true);
await edit('Scope');eq('trimmed',$('customer').value,'Eli');field('description','X'.repeat(110));await save();eq('long saved',!!find('X'.repeat(110)),true);eq('fit',fit(),true);"""]}
def check(files,d,steps,w,k):
 expr=[COMMON+code+""" }catch(e){eq('workflow error',String(e),'no exception')}return T})()""" for code in steps]
 r=browser(files,expr,w,d/(k+'.png'))
 (d/(k+'.json')).write_text(json.dumps(r,indent=2),encoding='utf8')
 items=[x for g in r['results'] if g for x in g]
 return dict(passed=sum(x['ok'] for x in items),total=len(items),failed=[x for x in items if not x['ok']],errors=r['errors'],width=r['ui']['width'],scroll=r['ui']['scroll'])
def public(files,d):return check(files,d,PUBLIC,1280,'gate')
def grade(d):
 files={p.name:p.read_text(encoding='utf8') for p in (d/'app').iterdir()}
 scores={}
 for w in (1280,390):
  folder=d/str(w);folder.mkdir()
  for k,n in [('gate',15),('ledger',18),('invalid',10),('literal',5)]:
   r=check(files,folder,PUBLIC if k=='gate' else HIDDEN[k],w,k)
   scores[str(w)+k]=dict(expected=n,report=r,ok=r['total']==r['passed']==n and not r['errors'] and max(r['width'],r['scroll'])<=w)
   print(d,w,k,r['passed'],n,r['failed'][:1],flush=True)
 (d/'scores.json').write_text(json.dumps(scores,indent=2))
if __name__=='__main__':grade(Path(sys.argv[1]))
