from checks import check,Path,sys
d=Path(sys.argv[1])
files={k:(d/'app'/k).read_text(encoding='utf8') for k in ['index.html','style.css','app.js']}
for w in [1280,390]:
 for name,value in [('seven','a,b,c,d,e,f,g'),('blank','Q,,Z')]:
  print(w,name,check(files,d,["await start('"+value+"');eq('reject invalid',people().length,0)"],w,name+str(w)))
for w in [1280,390]:
 print(w,check(files,d,["await start('Jo,Lee');await add('Ride','Lee','1.5');eq('one decimal',cost($('#total')),150);eq('net cents',balance(),[-75,75])"],w,'decimal'+str(w)))
