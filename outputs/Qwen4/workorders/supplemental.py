from grade import check,Path
from decimal import Decimal,ROUND_HALF_UP
import json
cases=[('10','0.5','0.15'),('4','0.5','0.03'),('1.23','0.5','3.33'),('10.20','2.25','45.50'),('109.22','0.5','37.57'),('1.00','0.01','0.50')]
steps=[]
for i,(p,h,r) in enumerate(cases):
 cents=int(((Decimal(p)+Decimal(h)*Decimal(r))*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
 steps.append(f"await add('Tester','Job{i}','Inspect','{p}','{h}','{r}','Received');eq('job{i}',cost('Job{i}'),{cents});")
for arm in ('Pi','Oppi'):
 d=Path('build',arm)
 files={p.name:p.read_text(encoding='utf8') for p in (d/'app').iterdir()}
 for w in [1280,390]:
  result=check(files,d,[''.join(steps)],w,'decimal'+str(w))
  print(arm,w,result)
  demo=check(files,d,["""await add('Sam Rivera','Studio monitor','Replace damaged terminal',18.25,1.5,60,'Repairing');
  await add('Emi Park','Turntable','Inspect motor',45,2,50,'Diagnosing');
  eq('orders',rows().length,2);eq('first cents',cost('monitor'),10825);eq('second cents',cost('Turntable'),14500);"""],w,'demo'+str(w))
  print('demo',demo)
