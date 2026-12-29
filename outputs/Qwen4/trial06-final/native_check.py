from checks import *
d=Path('A')
files={k:(d/'app'/k).read_bytes().decode() for k in ('index.html','app.js','style.css')}
steps=["""(()=>{const $=k=>document.getElementById(k); $('sku').value='T04';$('qty').value='4';$('post').click();return $('stock-T04').innerText})()""",
"""(()=>{document.getElementById('undo').click();return document.getElementById('stock-T04').innerText})()""",
"""document.getElementById('stock-T04').innerText"""]
for w in (1280,390):
 r=browser(files,steps,w)
 (d/f'native{w}.json').write_text(json.dumps(r,indent=2))
 assert r['results']==['0','4','4'] and not r['errors'],r
 print(w,r['results'])
