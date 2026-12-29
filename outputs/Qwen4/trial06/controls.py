from grade import *
files=seed_files()
files['app.js']=files['app.js'].replace('units < available','units <= available').replace('Math.abs(last.delta)','last.delta')
for name,data in [('baseline',seed_files()),('reference',files)]:
 scores=grade(data,Path(name),[1280,390])
 if name=='reference':assert all(v['ok'] for v in scores.values())
 else:
  for w in ('1280','390'):
   assert scores[w+'gate']['report']['passed']==10
   assert not scores[w+'mixed']['ok'] and not scores[w+'edge']['ok']
