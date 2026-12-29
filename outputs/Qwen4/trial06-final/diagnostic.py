from checks import *
for arm in ('A','B'):
 d=Path(arm)
 files={k:(d/'app'/k).read_bytes().decode() for k in ('index.html','app.js','style.css')}
 for w in (1280,390):
  r=check(files,d,["""post('B12',4,'receive');post('T04',1);post('P10',3,'receive');post('T04',3);
eq('depleted',stock(),['16','0','13']);""","""undo();
eq('reopened',stock(),['16','3','13']);eq('saved',state().stock.T04,3);eq('ledger',log(),['Pads+3','Tape-1','Bolts+4']);"""],w,'demo'+str(w))
  print(arm,w,r,flush=True)
