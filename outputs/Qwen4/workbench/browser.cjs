const {spawn}=require('node:child_process'),http=require('node:http');
const config=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
const server=http.createServer((req,res)=>{
 const f=req.url==='/'?'index.html':req.url.slice(1);
 if(!['index.html','app.js','style.css'].includes(f)||!(f in config.files)){res.writeHead(404);return res.end()}
 res.setHeader('Content-Type',({'index.html':'text/html','app.js':'application/javascript','style.css':'text/css'})[f]+'; charset=utf-8');
 res.setHeader('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'none'; form-action 'self'; frame-src 'none'");
 res.end(config.files[f])
});
server.listen(0,'127.0.0.1',async()=>{
 const proc=spawn('/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell',['--no-sandbox','--disable-gpu','--disable-background-networking','--remote-debugging-pipe','--user-data-dir=/tmp/chrome'],{stdio:['ignore','ignore','inherit','pipe','pipe']});
 let id=0,buffer='',pending=new Map(),errors=[],loaded;
 const load=()=>new Promise(resolve=>loaded=resolve)
 proc.stdio[4].setEncoding('utf8').on('data',s=>{
 buffer+=s;let pos;
 while((pos=buffer.indexOf('\0'))>=0){
 const o=JSON.parse(buffer.slice(0,pos));buffer=buffer.slice(pos+1);
 if(o.method==='Page.loadEventFired'&&loaded)loaded();
 if(o.method==='Runtime.exceptionThrown')errors.push(o.params.exceptionDetails.exception?.description?.slice(0,350));
 if(o.id&&pending.has(o.id)){pending.get(o.id)(o);pending.delete(o.id)}
 }
 });
 const send=(method,params={},sessionId)=>new Promise((resolve,reject)=>{
 pending.set(++id,o=>o.error?reject(new Error(JSON.stringify(o.error))):resolve(o.result));
 proc.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0')
 });
 try{
 const {targetId}=await send('Target.createTarget',{url:'about:blank'});
 const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
 const cmd=(m,p)=>send(m,p,sessionId);
 await cmd('Page.enable');await cmd('Runtime.enable');
 await cmd('Emulation.setDeviceMetricsOverride',{width:config.width,height:900,deviceScaleFactor:1,mobile:config.width<500});
 const steps=Array.isArray(config.expr)?config.expr:[config.expr];
 const results=[];
 for(let i=0;i<steps.length;i++){
 const wait=load();await cmd('Page.navigate',{url:'http://127.0.0.1:'+server.address().port+'/'});await wait;
 const r=await cmd('Runtime.evaluate',{expression:steps[i],awaitPromise:true,returnByValue:true,timeout:4500});
 if(r.exceptionDetails)errors.push(r.exceptionDetails.exception?.description?.slice(0,450)||r.exceptionDetails.text);
 results.push(r.result.value);
 }
 const ui=(await cmd('Runtime.evaluate',{expression:'({width:innerWidth,scroll:document.documentElement.scrollWidth,text:document.body.innerText.slice(0,600)})',returnByValue:true})).result.value;
 const answer={results,errors:errors.slice(0,5),ui};
 if(config.pic)answer.image=(await cmd('Page.captureScreenshot',{format:'png'})).data;
 process.stdout.write(JSON.stringify(answer),()=>process.exit(0))
 }catch(e){console.error(e);process.exit(1)}
});

