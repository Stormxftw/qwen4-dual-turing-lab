from sandbox import browser
from pathlib import Path
import json, sys, hashlib

d = Path(sys.argv[1])
initial = "--initial" in sys.argv
files = {
    p.name: p.read_text(encoding="utf8")
    for p in (d / ("initial" if initial else "app")).glob("*")
    if p.is_file()
}
dest = d / ("before-review" if initial else "final")
dest.mkdir(exist_ok=True)
prefix = """(async()=>{
const $=s=>document.querySelector(s), list=()=>Array.from(document.querySelectorAll('.ticket')),
set=(s,v)=>{let e=$(s);e.value=v; for(const type of ['input','change'])e.dispatchEvent(new Event(type,{bubbles:true}))},
wait=()=>new Promise(r=>setTimeout(r,80)), click=async el=>{el.click();await wait()},
add=async (who,what,price)=>{set('#customer',who);set('#device',what);set('#price',price);await click($('#save'))},
find=s=>list().find(el=>el.innerText.includes(s)), check={},
money=n=>$('#total').innerText.replace(/[^0-9.]/g,'')===n,count=n=>$('#count').innerText.trim()===String(n),
fits=()=>document.documentElement.scrollWidth<=innerWidth&&innerWidth<=__WIDTH__;
window.confirm=()=>true;
"""
steps = [
    """
check.empty=list().length===0&&count(0)&&money('0.00');
check.labels=['customer','device','status','price','search','filter'].every(id=>{let e=$('#'+id);return !!(e.labels?.length||e.getAttribute('aria-label')||e.getAttribute('aria-labelledby'))});
check.defaultStatus=$('#status').value==='Open';
await add('    ','watch','5');check.blankCustomer=list().length===0;
await add('Ada','  ','5');check.blankDevice=list().length===0;
await add('Ada','watch','-7');check.negative=list().length===0;
await add('Ada','watch','');check.blankPrice=list().length===0;
await add('Ada','Pocket radio','0');check.zeroPrice=!!find('Pocket radio')&&find('Pocket radio').innerText.includes('0.00');
await add('Kai','Camera','0.10');await add('Ada','Laptop','0.20');
check.threeJobs=list().length===3&&count(3);
check.cents=money('0.30');
check.open=list().every(t=>t.innerText.includes('Open'));
check.fit= fits();
""",
    """
check.reloadCreate=list().length===3&&money('0.30');
await click(find('Camera').querySelector('.edit'));
check.editValues=$('#customer').value==='Kai'&&Number($('#price').value)===0.1;
set('#customer','Kaito');set('#device','Camera Pro');set('#status','Ready');set('#price','18.55');await click($('#save'));
check.editUnique=list().length===3&&!!find('Kaito')&&find('Kaito').innerText.includes('Ready')&&find('Kaito').innerText.includes('18.55');
check.editTotal=money('18.75');
set('#search','aDA');await wait();check.customerSearch=list().length===2;
set('#search','rADi');await wait();check.deviceSearch=list().length===1&&!!find('Pocket radio');
set('#filter','Ready');await wait();check.combined=list().length===0;
check.globalTotals=count(3)&&money('18.75');
set('#search','');await wait();check.statusFilter=list().length===1&&!!find('Kaito');
await click(find('Kaito').querySelector('.edit'));set('#status','Collected');await click($('#save'));
set('#filter','All');await wait();check.collected=!!find('Kaito')&&find('Kaito').innerText.includes('Collected');
""",
    """
check.reloadEdit=list().length===3&&!!find('Kaito')&&find('Kaito').innerText.includes('Collected')&&money('18.75');
set('#search','laptop');await wait();await click(find('Laptop').querySelector('.delete'));set('#search','');await wait();
check.deleteCorrect=list().length===2&&!!find('Pocket radio')&&!!find('Kaito')&&!find('Laptop')&&money('18.55');
""",
    """
check.reloadDelete=list().length===2&&!find('Laptop')&&money('18.55');
await add('<b>Pat</b>','Phone','4.25');
check.plainText=!!find('<b>Pat</b>')&&!list().some(el=>el.querySelector('b')?.textContent==='Pat');
await add('Jo "Jay" Lane','Console','3');check.quoteLabel=find('Console')?.querySelector('.edit').getAttribute('aria-label')?.includes('Jo "Jay" Lane')===true;
await add('Ren','X'.repeat(65),'7.00');check.longValueFits=fits()&&!!find('XXXXXXXX');
""",
]


def run(steps, width, stem):
    result = browser(
        files,
        [
            prefix.replace("__WIDTH__", str(width)) + s + ";return check})()"
            for s in steps
        ],
        width,
        dest / (stem + ".png"),
    )
    (dest / (stem + ".json")).write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding="utf8"
    )
    return result


for width in (1280, 390):
    report = run(steps, width, "test" + str(width))
    checks = {k: v for group in report["results"] if group for k, v in group.items()}
    print(
        width,
        sum(v is True for v in checks.values()),
        len(checks),
        [k for k, v in checks.items() if v is not True],
        report["errors"][:2],
        report["ui"]["width"],
        report["ui"]["scroll"],
    )
    run(
        [
            """await add('Maya Brooks','Studio headphones','89.50');
    await add('Luca Park','Film camera','124.00');
    await click(find('Film camera').querySelector('.edit'));set('#status','Ready');await click($('#save'));
    await add('Noor Khan','Turntable','165.00');"""
        ],
        width,
        "preview" + str(width),
    )
