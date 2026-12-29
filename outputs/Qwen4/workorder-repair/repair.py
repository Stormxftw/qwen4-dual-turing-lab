from grade import check,public,Path,json
from decimal import Decimal as D,ROUND_HALF_UP
def fixture(mode):
 d=Path('../workorders/build',mode)
 import hashlib
 hashes=json.loads((d/'end.json').read_bytes())['hashes']
 files={p.name:p.read_bytes() for p in (d/'app').iterdir()}
 assert {k:hashlib.sha256(v).hexdigest() for k,v in files.items()}==hashes
 return {k:v.decode() for k,v in files.items()}
def probe(files,d):
 r=public(files,d)
 extra=check(files,d,["""await add('Shop','Amp','X'.repeat(110),10,0.5,0.15,'Received');
 eq('invoice cents',cost('Amp'),1008);eq('description',!!find('X'.repeat(110)),true);
 eq('mobile fits',Math.max(innerWidth,document.documentElement.scrollWidth)<=390,true);"""],390,'mobile')
 for key in ('passed','total','errors','failed'):r[key]+=extra[key]
 r['mobile_width']=max(extra['width'],extra['scroll'])
 return r
def validate(d):
 files={p.name:p.read_bytes().decode() for p in (d/'app').iterdir()}
 cases=[('10','0.5','0.15'),('4','0.5','0.03'),('1.23','0.5','3.33'),('10.20','2.25','45.50'),('109.22','0.5','37.57'),('1.00','0.01','0.50')]
 cases += [(p,h,r) for p in ('0','26.70','1234.56') for h,r in [('0.01','0.49'),('0.01','0.51'),('0.25','0.06'),('1.50','1.01'),('2.35','4.10'),('0.5','0.09')]]
 create=''
 for i,(p,h,r) in enumerate(cases):
  cents=int(((D(p)+D(h)*D(r))*100).quantize(D('1'),rounding=ROUND_HALF_UP))
  create+=f"await add('R','J{i}Z','Inspect','{p}','{h}','{r}','Received');eq('invoice{i}',cost('J{i}Z'),{cents});"
 create+="await edit('J0Z');field('parts',4);field('rate',0.03);await save();eq('edit',cost('J0Z'),402);"
 scores={}
 for w in (390,1280):
  fits=f"eq('fit',Math.max(innerWidth,document.documentElement.scrollWidth)<={w},true);"
  long="eq('intact',!!find('W'.repeat(197)),true);"+fits
  for name,steps,n in [('prices',[create,"eq('reload',cost('J0Z'),402);"],26),('layout',["await add('Shop','Scope','W'.repeat(197),2,1,1,'Received');"+long,long],4)]:
   k=str(w)+name
   r=check(files,d,steps,w,k)
   scores[k]=dict(expected=n,report=r,ok=r['passed']==r['total']==n and not r['errors'] and max(r['width'],r['scroll'])<=w)
   print(d,k,r,flush=True)
 (d/'extended.json').write_text(json.dumps(scores,indent=2))
if __name__=='__main__':
 for arm in ['Pi','Oppi']:
  d=Path('controls',arm);d.mkdir(parents=True,exist_ok=True)
  r=probe(fixture(arm),d)
  print(arm,r,flush=True)
  assert r['total']==18 and r['passed']==16 and not r['errors'] and r['mobile_width']>390 and r['failed'][0]['got']==1007

