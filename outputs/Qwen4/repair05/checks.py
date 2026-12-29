"""Separate public and withheld multi-page browser scenarios; no solution source."""
import sys, json
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "workbench"))
from sandbox import browser, image

COMMON = r"""
(async()=>{
const $=s=>document.querySelector(s), all=s=>Array.from(document.querySelectorAll(s)), text=e=>e?.textContent.trim(),
rows=()=>all('.expense'), people=()=>all('.balance'),
pause=()=>new Promise(r=>setTimeout(r,65)),
field=(s,v)=>{const e=$(s); if(!e)throw Error('Missing '+s);e.value=v;for(const t of ['input','change'])e.dispatchEvent(new Event(t,{bubbles:true}))},
click=async e=>{if(!e)throw Error('Missing button'); e.click();await pause()},
start=async s=>{field('#names',s);await click($('#start'))},
add=async(descr,who,amt)=>{field('#description',descr);field('#amount',amt);const options=Array.from($('#payer').options);const opt=options.find(o=>text(o)===who);if(!opt)throw Error('Missing payer '+who);field('#payer',opt.value);await click($('#add'))},
cost=e=>{const v=(text(e)||'').replace(/[$,\s]/g,'');return /^[-+]?\d+\.\d\d$/.test(v)?Math.round(Number(v)*100):null},
balance=()=>people().map(e=>cost(e.querySelector('.net'))),
tests=[],eq=(what,got,expected)=>{tests.push({what,got,expected,ok:JSON.stringify(got)===JSON.stringify(expected)})},
settles=(names,net)=>{
 const left=net.slice();
 for(const r of all('.transfer')){
 const a=names.indexOf(text(r.querySelector('.from'))), b=names.indexOf(text(r.querySelector('.to'))), c=cost(r.querySelector('.sum'));
 if(a<0||b<0||a===b||!(c>0))return false;
 left[a]+=c;left[b]-=c;
 }
 return left.every(x=>x===0)
};
window.confirm=()=>true;window.alert=()=>{};
try{
"""
PUBLIC = [
    """await start('Ana, Ben, Cy');eq('three travelers',people().length,3);
await add('Lunch','Ana','10.00');eq('one visible expense',rows().length,1);
eq('total cents',cost($('#total')),1000);eq('net cents',balance(),[666,-333,-333]);
eq('repayments settle',settles(['Ana','Ben','Cy'],[666,-333,-333]),true);""",
    """eq('restored expense',rows().length,1);eq('restored balances',balance(),[666,-333,-333]);
await click($('.expense .delete'));eq('deleted',rows().length,0);eq('total after deletion',cost($('#total')),0);eq('no zero transfers',all('.transfer').length,0);""",
]
PRIVATE = [
    """for(const s of ['Lone','Bo, bo','Q,,Z','a,b,c,d,e,f,g']){await start(s);eq('reject '+s,people().length,0)}
await start(' Iris , Moe, Ray , Lia ');
eq('trim and retain order',people().map((e,i)=>text(e).includes(['Iris','Moe','Ray','Lia'][i])),[true,true,true,true]);
eq('zero opening balance',balance(),[0,0,0,0]);
for(const amt of ['','0','-5','1.234']){await add('Bad','Moe',amt);eq('reject amount '+amt,rows().length,0)}
await add('   ','Iris','9');eq('reject blank description',rows().length,0);
await add('Train','Moe','13.21');await add('Train','Ray','8.02');await add('Bus','Lia','1.02');
eq('three expenses',rows().length,3);eq('total',cost($('#total')),2225);
eq('whole-trip split',balance(),[-557,765,246,-454]);
eq('repayments',settles(['Iris','Moe','Ray','Lia'],[-557,765,246,-454]),true);
eq('expense detail',rows().some(r=>text(r).includes('Moe')&&text(r).includes('Train')&&text(r).includes('13.21')),true);""",
    """eq('reload',balance(),[-557,765,246,-454]);await click(rows().find(r=>text(r).includes('Ray')).querySelector('.delete'));
eq('delete correct duplicate',rows().length===2&&rows().some(r=>text(r).includes('Moe'))&&!rows().some(r=>text(r).includes('Ray')),true);
eq('remaining net',balance(),[-356,965,-356,-253]);
eq('remaining total',cost($('#total')),1423);""",
    """eq('persist deletion',rows().length,2);await click($('#reset'));""",
    """eq('reset persisted',rows().length,0);eq('can restart',!!$('#names')&&$('#names').getBoundingClientRect().width>0,true);
await start('Ava,Sol');await add('Coffee','Ava','0.10');await add('Tea','Sol','0.10');
eq('settled',balance(),[0,0]);eq('settled no transfers',all('.transfer').length,0);
await add('<b>Lane</b>','Sol','0.01');eq('literal text',rows().some(e=>text(e).includes('<b>Lane</b>')),true);
eq('one penny',balance(),[-1,1]);await add('W'.repeat(72),'Sol','1.23');
eq('wrap long description',Math.max(document.documentElement.scrollWidth,innerWidth)<=WIDTH,true);await click($('#reset'));""",
    """await start('A,B,C,D,E,F');await add('Stay','F','0.04');eq('six travelers',balance(),[-1,-1,-1,-1,0,4]);
eq('small repayments',settles(['A','B','C','D','E','F'],[-1,-1,-1,-1,0,4]),true);
eq('mobile fit',Math.max(document.documentElement.scrollWidth,innerWidth)<=WIDTH,true);""",
]
DEMO = [
    """await start('Maya, Jules, Theo');await add('Cabin','Jules','240.00');await add('Groceries','Maya','68.45');await add('Ferry','Theo','42.00');"""
]


def check(files, d, steps=PUBLIC, width=1280, stem="public"):
    expr = [
        COMMON
        + s.replace("WIDTH", str(width))
        + """ }catch(e){eq('workflow error',String(e),'no errors')}return tests})()"""
        for s in steps
    ]
    result = browser(files, expr, width, d / (stem + ".png"))
    (d / (stem + ".json")).write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )
    tests = [t for group in result["results"] if group for t in group]
    failed = [t for t in tests if not t["ok"]]
    return dict(
        passed=len(tests) - len(failed),
        total=len(tests),
        failed=failed,
        errors=result["errors"],
        width=result["ui"]["width"],
        scroll=result["ui"]["scroll"],
    )


if __name__ == "__main__":
    d = Path(sys.argv[1])
    files = {
        k: (d / "app" / k).read_text(encoding="utf8")
        for k in ["index.html", "style.css", "app.js"]
        if (d / "app" / k).exists()
    }
    for w in [1280, 390]:
        print(w, check(files, d, PRIVATE, w, "hidden" + str(w)))
        check(files, d, DEMO, w, "demo" + str(w))
