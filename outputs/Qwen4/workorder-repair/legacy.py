"""Exploratory follow-up only. Transfer a synthetic original record across versions."""
from repair import fixture,Path,json
from grade import browser,COMMON
for arm in ('Pi','Oppi'):
 d=Path('build',arm)
 original=fixture(arm)
 final={p.name:p.read_bytes().decode() for p in (d/'app').iterdir()}
 end="}catch(e){return {error:String(e)}}})()"
 before=browser(original,COMMON+"""await add('Owner','Scope','W'.repeat(197),10,0.5,0.15,'Received');
 return {storage:{...localStorage},amount:cost('Scope')}"""+end,390)
 old=before['results'][0]
 assert old['amount']==1007 and not before['errors']
 inject="(()=>{Object.entries("+json.dumps(old['storage'])+").forEach(([k,v])=>localStorage.setItem(k,v));return true})()"
 read=COMMON+"""
 const amount=cost('Scope'),row=find('Scope');
 const walker=document.createTreeWalker(row,NodeFilter.SHOW_TEXT);
 let node;while((node=walker.nextNode())&&!node.data.includes('W'.repeat(197))){}
 const range=document.createRange();range.selectNodeContents(node);
 const rects=Array.from(range.getClientRects());
 const contained=rects.every(r=>r.left>=0&&r.right<=390&&r.bottom<=row.getBoundingClientRect().bottom+1);
 await edit('Scope');await save();
 return {amount,after_save:cost('Scope'),lines:rects.length,contained}"""+end
 after=browser(final,[inject,read,COMMON+"return cost('Scope')"+end],390,d/'legacy.png')
 (d/'legacy.json').write_text(json.dumps(dict(before=before,after=after),indent=2))
 print(arm,after['results'],after['errors'])
