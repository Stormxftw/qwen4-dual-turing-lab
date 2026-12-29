from grade import seed_files, check, Path, sys
d=Path(sys.argv[1])
for label,src in [('turn02',d/'turn-02'),('final',d/'app')]:
 files=seed_files()
 files['app.js']=(src/'app.js').read_text(encoding='utf8')
 for width in [1280,390]:
  for case,code in [('blank',"""await start('Q,,Z');eq('setup remains visible',$('#names').getBoundingClientRect().width>0,true);eq('trip not saved',localStorage.getItem('wayfare-trip'),null);"""),('cents',"""await start('Jo,Lee');await add('Ride','Lee','1.5');eq('total',cost($('#total')),150);eq('recorded',JSON.parse(localStorage.getItem('wayfare-trip')).expenses[0].cents,150);eq('visible balances',Array.from($('#balances').children).map(e=>e.textContent.trim().replace(/[^0-9-]/g,'')),['-075','075']);""")]:
   print(label,width,case,check(files,d,[code],width,label+case+str(width)))
