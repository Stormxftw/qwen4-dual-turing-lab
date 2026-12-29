const fs=require('fs'),http=require('http'),cp=require('child_process'),rd=require('readline');
const dir='/tmp/task',config='/tmp/pi';
const send=x=>process.stdout.write(JSON.stringify(x)+'\n');
function snapshot(){
 const out={};
 for(const f of names){
   const p=dir+'/'+f;
   if(fs.existsSync(p)&&fs.lstatSync(p).isFile()&&fs.statSync(p).size<=65536)out[f]=fs.readFileSync(p,'utf8');
 }
 return out;
}
let names=[],reply=null;
const input=rd.createInterface({input:process.stdin});
input.on('line',line=>{
 const data=JSON.parse(line);
 if(data.start)start(data);
 else if(reply){
  const res=reply;reply=null;
  if(data.stop){send({finished:'gate',files:snapshot()});process.exit(0)}
  if(data.error){res.writeHead(400,{'Content-Type':'application/json'});res.end(JSON.stringify({error:{message:data.error,type:'invalid_request_error'}}));return}
  const x=data.completion,c=x.choices[0],msg=c.message;
  res.writeHead(200,{'Content-Type':'text/event-stream'});
  function chunk(delta,finish_reason=null,usage=undefined){
   res.write('data: '+JSON.stringify({id:x.id,created:x.created,object:'chat.completion.chunk',model:x.model,choices:[{index:0,delta,finish_reason}],usage})+'\n\n');
  }
  chunk({role:'assistant',content:msg.content||'',...(msg.tool_calls?{tool_calls:msg.tool_calls.map((v,i)=>({...v,index:i}))}:{})});
  chunk({},msg.tool_calls?.length?'tool_calls':c.finish_reason,x.usage);
  res.end('data: [DONE]\n\n');
 }
});
function start(cfg){
 fs.mkdirSync(dir);fs.mkdirSync(config,{recursive:true});
 names=['app.js','style.css','index.html','README.md'];for(const k of Object.keys(cfg.files))fs.writeFileSync(dir+'/'+k,cfg.files[k]);
 const server=http.createServer(async(req,res)=>{
  if(req.url!='/v1/chat/completions'||req.method!='POST'||reply){res.writeHead(404);res.end();return}
  let body='';for await(const s of req)body+=s;
  reply=res;send({request:JSON.parse(body),files:snapshot()});
 });
 server.listen(0,'127.0.0.1',()=>{
 const provider={baseUrl:'http://127.0.0.1:'+server.address().port+'/v1',api:'openai-completions',apiKey:'offline-local',compat:{supportsStore:false,supportsDeveloperRole:false,supportsReasoningEffort:false,maxTokensField:'max_tokens'},models:[{id:'qwen4-35b-a3b-ud-q3-k-xl',name:'Qwen4 local',reasoning:false,input:['text'],contextWindow:8192,maxTokens:2350}]};
 fs.writeFileSync(config+'/models.json',JSON.stringify({providers:{lab:provider}}));
 fs.writeFileSync(config+'/settings.json',JSON.stringify({compaction:{enabled:true,reserveTokens:2450,keepRecentTokens:1800},retry:{enabled:false},quietStartup:true}));
 const bin=cfg.oppi?'/opt/oppi/bin/oppi':'/opt/oppi/lock/node_modules/.bin/pi';
 const args=['--print','--mode','json','--no-session','--no-extensions','--no-skills','--no-context-files','--no-mcp','--no-prompt-templates','--no-themes','--no-approve','--tools','read,bash,edit,write','--provider','lab','--model',provider.models[0].id,'--thinking','off',cfg.task];
 const child=cp.spawn(bin,args,{cwd:dir,stdio:['ignore','pipe','inherit']});
 rd.createInterface({input:child.stdout}).on('line',line=>{send({event:line.slice(0,50000)})});
 child.on('close',code=>{send({finished:'exit',code,files:snapshot()});process.exit(code||0)});
 });
}
