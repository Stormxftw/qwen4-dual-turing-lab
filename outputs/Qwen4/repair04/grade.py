from checks import check, PUBLIC, PRIVATE, DEMO, Path, sys, json

BASE = Path(__file__).resolve().parent.parent/'autonomy'/'run-20261229T071847Z'
def seed_files():
    hashes=json.loads((BASE/'end.json').read_text())['hashes']
    import hashlib
    data={k:(BASE/'app'/k).read_bytes() for k in hashes}
    assert {k:hashlib.sha256(v).hexdigest() for k,v in data.items()}==hashes
    return {k:v.decode() for k,v in data.items()}

def invalid(value):
    return [f"await start({json.dumps(value)});eq('reject '+{json.dumps(value)},people().length,0);"]
money=["await start('Jo,Lee');await add('Ride','Lee','1.5');eq('total cents',cost($('#total')),150);eq('net cents',balance(),[-75,75]);"]
def public(files,d,w=1280):
    r=check(files,d,PUBLIC,w)
    for stem,steps in [('blank',invalid('Q,,Z')),('money',money)]:
        other=check(files,d,steps,w,stem)
        for k in ('passed','total','failed','errors'):
            r[k]+=other[k]
    return r

decimals=["""await start('Ada,Ben,Cyd');
for(const [v,c] of [['0.1',10],['12.3',1240],['2.09',1449],['10',2449],['0.9',2539],['7.00',3239]]){
 await add('item '+v,'Ben',v);eq('running total '+v,cost($('#total')),c)}
eq('net',balance(),[-1080,2159,-1079]);eq('settles',settles(['Ada','Ben','Cyd'],[-1080,2159,-1079]),true);""",
"""eq('reload',cost($('#total')),3239);await click(rows().find(e=>text(e).includes('item 12.3')).querySelector('.delete'));
eq('delete',cost($('#total')),2009);await add('invalid','Ada','0.001');eq('reject precision',rows().length,5);"""]
if __name__=='__main__':
    base=sys.argv[1]=='baseline'
    d=Path(sys.argv[1])
    files=seed_files() if base else {k:(d/'app'/k).read_text(encoding='utf8') for k in ('index.html','app.js','style.css')}
    outcomes={}
    for w in ([1280] if base else [1280,390]):
        folder=d/str(w)
        folder.mkdir(parents=True)
        for name,steps,n in [('gate',None,13),('original',PRIVATE,31),('seven',invalid('a,b,c,d,e,f,g'),1),('space',invalid('A,   ,B'),1),('leading',invalid(',Ada,Ben'),1),('trailing',invalid('Ada,Ben,'),1),('decimals',decimals,11)]:
            r=public(files,folder,w) if steps is None else check(files,folder,steps,w,name)
            ok=r['total']==r['passed']==n and not r['errors'] and max(r['width'],r['scroll'])<=w
            outcomes[str(w)+name]=dict(expected=n,ok=ok,report=r)
            print(w,name,r['passed'],n,ok,r['failed'],flush=True)
        if not base:check(files,folder,DEMO,w,'demo')
    (d/'scores.json').write_text(json.dumps(outcomes,indent=2))
