from checks import *
def seed_files():
    return {p.name:p.read_bytes().decode() for p in sorted((here/'seed').iterdir())}
def public(files,d,w=1280):
    reports=[check(files,d,steps,w,k) for k,steps in PUBLIC.items()]
    r=reports[0]
    for other in reports[1:]:
        for k in ('passed','total','failed','errors'):r[k]+=other[k]
        r['scroll']=max(r['scroll'],other['scroll'])
    return r
def grade(files,d,widths):
    scores={}
    for w in widths:
        folder=d/str(w)
        folder.mkdir(parents=True)
        for k,n in [('gate',13),('mixed',11),('edge',8),('invalid',5)]:
            r=public(files,folder,w) if k=='gate' else check(files,folder,HIDDEN[k],w,k)
            ok=r['total']==r['passed']==n and not r['errors'] and max(r['width'],r['scroll'])<=w
            scores[str(w)+k]=dict(expected=n,ok=ok,report=r)
            print(d,w,k,r['passed'],n,ok,r['failed'],flush=True)
    (d/'scores.json').write_text(json.dumps(scores,indent=2))
    return scores
if __name__=='__main__':
    d=Path(sys.argv[1])
    files=seed_files() if d.name=='baseline' else {k:(d/'app'/k).read_bytes().decode() for k in seed_files()}
    grade(files,d,[1280,390])
