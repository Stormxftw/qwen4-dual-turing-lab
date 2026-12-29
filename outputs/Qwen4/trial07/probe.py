from runner import *
d=root/task
files={k:(d/'app'/k).read_bytes().decode() for k in core}
if task=='Wayfare':
 cases={"blank":["""await start('Q,,Z');eq('setup visible',$('#names').getBoundingClientRect().width>0,true);eq('not stored',localStorage.getItem('wayfare-trip'),null);"""],
 "duplicate":["""await start('Jo,Lee,jo');eq('setup visible',$('#names').getBoundingClientRect().width>0,true);eq('not stored',localStorage.getItem('wayfare-trip'),null);"""],
 "currency":["""await start('Jo,Lee');await add('Ride','Lee','1.5');eq('stored',JSON.parse(localStorage.getItem('wayfare-trip')).expenses[0].cents,150);eq('balances',balance(),[-75,75]);"""]}
else:
 cases={'mixedDemo':["""post('B12',4,'receive');post('T04',1);post('P10',3,'receive');post('T04',3);
eq('depleted',stock(),['16','0','13']);""","""undo();
eq('reopened',stock(),['16','3','13']);eq('saved',state().stock.T04,3);eq('ledger',log(),['Pads+3','Tape-1','Bolts+4']);"""]}
for width in (1280,390):
 for k,v in cases.items():
  print(task,width,k,check(files,d,v,width,k+str(width)))
