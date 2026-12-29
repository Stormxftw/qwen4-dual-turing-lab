from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'workbench'))
from offline import browser,image
common="""(()=>{
document.addEventListener('submit',e=>e.preventDefault());
const $=id=>document.getElementById(id), tests=[],
eq=(what,got,expected)=>tests.push({what,got,expected,ok:JSON.stringify(got)===JSON.stringify(expected)}),
stock=()=>['B12','T04','P10'].map(k=>$('stock-'+k).innerText.trim()),
log=()=>Array.from($('log').querySelectorAll('li'),r=>r.textContent.trim()),
state=()=>JSON.parse(localStorage.getItem('binwise-v1')),
undo=()=>$('undo').click(),
post=(code,units,action='issue')=>{$('sku').value=code;$('action').value=action;$('qty').value=String(units);$('post').click()};
try{
"""
PUBLIC={
'public':["""eq('initial',stock(),['12','4','10']);eq('empty disabled',$('undo').disabled,true);
post('B12',2,'receive');eq('receipt',stock(),['14','4','10']);eq('signed log',log(),['Bolts+2']);
undo();eq('reverse receipt',stock(),['12','4','10']);post('T04',5);eq('oversell',stock(),['12','4','10']);
post('P10','1.5');eq('invalid excluded',log(),[]);post('P10',2);""",
"""eq('reload stock',stock(),['12','4','8']);eq('reload history',log(),['Pads-2']);"""],
'deplete':["""post('T04',4);eq('exact quantity',stock(),['12','0','10']);eq('depletion logged',log(),['Tape-4']);"""],
'undo':["""post('B12',3);undo();eq('reverse issue',stock(),['12','4','10']);eq('history restored',log(),[]);"""]}
HIDDEN={
'mixed':["""post('P10',7,'receive');post('B12',5);post('T04',2);
eq('mixed stock',stock(),['7','2','17']);eq('order',log(),['Tape-2','Bolts-5','Pads+7']);
eq('stored deltas',state().entries.map(x=>[x.code,x.delta]),[['P10',7],['B12',-5],['T04',-2]]);""",
"""undo();eq('reverse after reload',stock(),['7','4','17']);eq('older rows',log(),['Bolts-5','Pads+7']);
undo();eq('undo twice',stock(),['12','4','17']);eq('remaining log',log(),['Pads+7']);""",
"""eq('undo persisted',stock(),['12','4','17']);undo();eq('all reversed',stock(),['12','4','10']);
eq('saved empty',state().entries,[]);eq('undo locked',$('undo').disabled,true);"""],
'edge':["""post('P10',6,'receive');post('P10',16);eq('dynamic exact',stock(),['12','4','0']);
post('P10',1);eq('zero blocked',log(),['Pads-16','Pads+6']);eq('zero stored',state().stock.P10,0);""",
"""eq('zero reload',stock(),['12','4','0']);undo();eq('undo depletion',stock(),['12','4','16']);
post('B12',12);eq('second exact',stock(),['0','4','16']);post('B12',1,'receive');eq('restock',stock(),['1','4','16']);
eq('saved restock',state().stock.B12,1);"""],
'invalid':["""post('T04',2,'receive');const before=localStorage.getItem('binwise-v1');
for(const v of ['','0','-3','2.5','2e1','abc','9007199254740992'])for(const a of ['issue','receive'])post('B12',v,a);
eq('invalid storage',localStorage.getItem('binwise-v1'),before);eq('invalid log',log(),['Tape+2']);
eq('invalid stock',stock(),['12','6','10']);post('T04',7);eq('above dynamic cap',stock(),['12','6','10']);
eq('still one',state().entries.length,1);"""]}
def check(files,d,steps,width,stem):
    expr=[common+s+""" }catch(e){eq('workflow error',String(e),'none')}return tests})()""" for s in steps]
    r=browser(files,expr,width,d/(stem+'.png'))
    (d/(stem+'.json')).write_text(json.dumps(r,indent=2),encoding='utf8')
    tests=[v for group in r['results'] if group for v in group]
    return dict(passed=sum(x['ok'] for x in tests),total=len(tests),failed=[x for x in tests if not x['ok']],errors=r['errors'],width=r['ui']['width'],scroll=r['ui']['scroll'])
