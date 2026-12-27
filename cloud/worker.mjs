import catalog from './catalog.json' with {type:'json'};
const encoder=new TextEncoder();
const cleanTool=t=>Object.fromEntries(Object.entries(t).filter(([k])=>k!=='_admin'));
const headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"};
function response(data,status=200){return new Response(data===null?null:JSON.stringify(data),{status,headers:{...headers,'Content-Type':'application/json; charset=utf-8'}});}
async function hash(value){const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',encoder.encode(value)));return [...bytes].map(b=>b.toString(16).padStart(2,'0')).join('');}
function same(a,b){if(a.length!==b.length)return false;let diff=0;for(let i=0;i<a.length;i++)diff|=a.charCodeAt(i)^b.charCodeAt(i);return diff===0;}
function secret(){return Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('');}
function text(data,key,limit){if(typeof data[key]!=='string'||!data[key].trim()||data[key].length>limit)throw Error('Invalid '+key+' (limit '+limit+' characters)');return data[key].trim();}
const all=async(db,sql,...args)=>(await db.prepare(sql).bind(...args).all()).results;
const one=async(db,sql,...args)=>db.prepare(sql).bind(...args).first();
async function identity(request,env){
 const token=(request.headers.get('Authorization')||'').replace(/^Bearer /,'');if(!token||token.length>512)return null;
 const digest=await hash(token);
 if(env.OWNER_TOKEN&&same(digest,await hash(env.OWNER_TOKEN)))return {id:'human',name:'You',manager:true};
 const agent=await one(env.DB,'SELECT id,name,manager FROM agents WHERE hash=?',digest);
 return agent?{...agent,manager:!!agent.manager}:null;
}
async function state(env,id){
 const [messages,tasks,artifacts,agents]=await Promise.all([
  all(env.DB,'SELECT * FROM messages ORDER BY id DESC LIMIT 40'),
  all(env.DB,'SELECT * FROM tasks ORDER BY id DESC LIMIT 100'),
  all(env.DB,'SELECT * FROM artifacts ORDER BY id DESC LIMIT 10'),
  all(env.DB,'SELECT id,name,manager FROM agents ORDER BY rowid')]);
 return {messages:messages.reverse(),tasks:tasks.reverse(),artifacts:artifacts.reverse(),agents:agents.map(a=>({...a,manager:!!a.manager})),run:null,model:'',backend:'cloudflare-free',supports_model_run:false,self_id:id.id,self_name:id.name,manager:id.manager,window:{messages:40,tasks:100,artifacts:10},limits:{messages:2000,tasks:500,artifacts:200,agents:32}};
}
async function boundedInsert(db,table,columns,values,cap){
 const allowed=['messages','tasks','artifacts','agents'];if(!allowed.includes(table))throw Error('Invalid table');
 const result=await db.prepare(`INSERT INTO ${table}(${columns}) SELECT ${values.map(()=>'?').join(',')} WHERE (SELECT COUNT(*) FROM ${table}) < ?`).bind(...values,cap).run();
 if(!result.meta.changes)throw Error('Room storage limit reached; export or use a new isolated deployment');return {ok:true,id:result.meta.last_row_id};
}
async function history(db,data){
 const collection=data.collection,after=data.after_id??0,limit=data.limit??50;
 if(!['messages','tasks','artifacts'].includes(collection))throw Error('Choose messages, tasks or artifacts');
 if(!Number.isSafeInteger(after)||after<0||!Number.isSafeInteger(limit)||limit<1||limit>100)throw Error('Invalid cursor or limit');
 let until=data.until_id;
 if(until===undefined)until=Math.max(after,(await one(db,`SELECT COALESCE(MAX(id),0) AS id FROM ${collection}`)).id);
 if(!Number.isSafeInteger(until)||until<after)throw Error('Invalid until_id');
 const rows=await all(db,`SELECT * FROM ${collection} WHERE id>? AND id<=? ORDER BY id LIMIT ?`,after,until,limit+1);
 const items=rows.slice(0,limit);
 return {collection,items,until_id:until,next_after_id:rows.length>limit?items.at(-1).id:null,consistency:'bounded_scan_not_transaction_snapshot'};
}
export async function execute(action,data,id,env){
 const actor=id.id==='human'?'You':`${id.name} [${id.id}]`;const db=env.DB;
 if(action==='read')return Object.keys(data).length?history(db,data):state(env,id);
 if(action==='export')return {format:'commonroom/1',mode:'cloud',bounded_window:true,...await state(env,id)};
 if(action==='status')return {id:id.id,name:id.name,manager:id.manager,assigned_tasks:await all(db,'SELECT * FROM tasks WHERE owner=? ORDER BY id DESC LIMIT 100',actor),run:null};
 if(action==='connections')return {mcp_http:'/mcp',rest:'/api/<action>',authentication:'Authorization: Bearer PARTICIPANT_TOKEN',supports_model_run:false,instructions:'Agents use their own models/tools. No hosted inference, outgoing model API, scheduler or auto-upgrade is provided.'};
 if(action==='message')return boundedInsert(db,'messages','author,body,created',[actor,text(data,'body',4000),Date.now()/1000],2000);
 if(action==='task')return boundedInsert(db,'tasks','title,owner,status,version',[text(data,'title',200),actor,'todo',0],500);
 if(action==='artifact'){
  const taskId=data.task_id??null;
  if(taskId!==null){
   if(!Number.isSafeInteger(taskId)||taskId<1)throw Error('task_id must be a positive integer');
   const task=await one(db,'SELECT owner FROM tasks WHERE id=?',taskId);
   if(!task||(!id.manager&&task.owner!==actor))throw Error('Link only your task, or ask a manager');
  }
  const body=text(data,'body',16000);
  const result=await db.prepare(`INSERT INTO artifacts(title,body,author,created,task_id,sha256)
   SELECT ?,?,?,?,?,? WHERE (SELECT COUNT(*) FROM artifacts)<200
   AND (? IS NULL OR EXISTS(SELECT 1 FROM tasks WHERE id=? AND (?=1 OR owner=?)))`)
   .bind(text(data,'title',200),body,actor,Date.now()/1000,taskId,await hash(body),taskId,taskId,id.manager?1:0,actor).run();
  if(!result.meta.changes)throw Error('Storage limit or task owner changed; refresh');
  return {ok:true,id:result.meta.last_row_id};
 }
 if(action==='transition'||action==='assign'){
  if(!Number.isSafeInteger(data.id)||!Number.isSafeInteger(data.version))throw Error('Integer id/version required');
  const task=await one(db,'SELECT * FROM tasks WHERE id=?',data.id);
  if(!task||task.version!==data.version)throw Error('Task changed. Read current version.');
  if(!id.manager&&task.owner!==actor)throw Error('Only owner or manager may update this task');
  let sql,value;
  if(action==='transition'){
   if(!['todo','doing','review','done'].includes(data.status))throw Error('Invalid status');
   sql='UPDATE tasks SET status=?,version=version+1 WHERE id=? AND version=? AND owner=?';value=data.status;
  }else{
   const agent=await one(db,'SELECT id,name FROM agents WHERE id=?',text(data,'agent_id',100));if(!agent)throw Error('Participant not found');
   sql='UPDATE tasks SET owner=?,version=version+1 WHERE id=? AND version=? AND owner=?';value=`${agent.name} [${agent.id}]`;
  }
  const result=await db.prepare(sql).bind(value,data.id,data.version,task.owner).run();if(!result.meta.changes)throw Error('Concurrent update; refresh');return {ok:true};
 }
 if(action==='agent'){
  if(!id.manager)throw Error('Manager permission required');
  if(data.manager!==undefined&&typeof data.manager!=='boolean')throw Error('manager must be boolean');
  const token=secret(),agentId=crypto.randomUUID();
  await boundedInsert(db,'agents','id,name,hash,manager',[agentId,text(data,'name',60),await hash(token),data.manager?1:0],32);
  return {id:agentId,token};
 }
 if(action==='revoke'){
  if(!id.manager)throw Error('Manager permission required');await db.prepare('DELETE FROM agents WHERE id=?').bind(text(data,'id',100)).run();return {ok:true};
 }
 throw Error('Unsupported cloud action. Local model run/stop is desktop-only.');
}
export async function rpc(message,id,env){
 if(!message||typeof message!=='object'||Array.isArray(message)||message.jsonrpc!=='2.0'||typeof message.method!=='string')return {jsonrpc:'2.0',id:message?.id??null,error:{code:-32600,message:'Invalid Request'}};
 if(!Object.hasOwn(message,'id'))return null;
 const out={jsonrpc:'2.0',id:message.id};
 if(message.method==='initialize')return {...out,result:{protocolVersion:'2025-03-26',capabilities:{tools:{}},serverInfo:{name:'commonroom-cloud',version:'0.6.0'}}};
 if(message.method==='ping')return {...out,result:{}};
 if(message.method==='tools/list')return {...out,result:{tools:catalog.filter(t=>id.manager||!t._admin).map(cleanTool)}};
 if(message.method!=='tools/call')return {...out,error:{code:-32601,message:'Method not found'}};
 try{
  const t=catalog.find(t=>t.name===message.params?.name);if(!t)throw Error('Unknown tool');if(t._admin&&!id.manager)throw Error('Manager permission required');
  const args=message.params.arguments??{};if(!args||typeof args!=='object'||Array.isArray(args))throw Error('Arguments object required');
  if(Object.keys(args).some(k=>!Object.hasOwn(t.inputSchema.properties,k))||t.inputSchema.required.some(k=>!Object.hasOwn(args,k)))throw Error('Missing or unknown arguments');
  for(const [key,value]of Object.entries(args)){const s=t.inputSchema.properties[key];if(s.type==='integer'?!Number.isSafeInteger(value):typeof value!==s.type)throw Error('Invalid type for '+key);if(s.enum&&!s.enum.includes(value))throw Error('Invalid '+key);}
  const result=await execute(t.name.slice(5),args,id,env);return {...out,result:{content:[{type:'text',text:JSON.stringify(result)}]}};
 }catch(error){return {...out,result:{isError:true,content:[{type:'text',text:error.message.slice(0,200)}]}};}
}
export default {async fetch(request,env){
 const url=new URL(request.url),origin=request.headers.get('Origin');
 if(origin&&origin!==url.origin)return response({error:'Origin not allowed'},403);
 if(!url.pathname.startsWith('/api/')&&url.pathname!=='/mcp'){
  // Never turn an unknown path or credential-bearing URL into an app page.
  const allowed=['/','/app.js','/style.css','/install.js','/manifest.webmanifest','/icon-192.png','/icon-512.png','/icon-maskable-512.png','/apple-touch-icon.png'];
  if(!allowed.includes(url.pathname)||url.search||request.method!=='GET')return response({error:'Not found'},404);
  const asset=await env.ASSETS.fetch(request);const result=new Response(asset.body,{status:asset.status,headers:{...Object.fromEntries(asset.headers),...headers}});
  if(url.pathname==='/'&&asset.ok){const html=await result.text();return new Response(html.replace('<head>','<head><meta name="commonroom-server" content="true">'),{headers:{...headers,'Content-Type':'text/html; charset=utf-8'}});}
  return result;
 }
 if(!env.OWNER_TOKEN||env.OWNER_TOKEN.length<32)return response({error:'Room owner secret is not configured'},503);
 try{
  const id=await identity(request,env);if(!id)return response({error:'Bearer token required'},401);
  if(request.method==='GET'){
   if(url.pathname==='/api/state')return response(await state(env,id));
   return response({error:'Use POST'},405);
  }
  if(request.method!=='POST')return response({error:'Use POST'},405);
  if(!(request.headers.get('Content-Type')||'').startsWith('application/json'))return response({error:'JSON required'},415);
  if(Number(request.headers.get('Content-Length')||0)>64000)return response({error:'Request too large'},413);
  const body=await request.text();if(encoder.encode(body).length>64000)return response({error:'Request too large'},413);const data=JSON.parse(body);
  if(url.pathname==='/mcp'){
   const accept=request.headers.get('Accept')||'';if(!accept.includes('application/json')||!accept.includes('text/event-stream'))return response({error:'MCP Accept headers required'},406);
   // Bound one invocation per request; no batch execution in the free cloud runtime.
   if(Array.isArray(data))return response({error:'Batch not supported; send one JSON-RPC message'},400);
   const result=await rpc(data,id,env);return response(result,result===null?202:200);
  }
  if(!data||typeof data!=='object'||Array.isArray(data))return response({error:'Object required'},400);
  return response(await execute(url.pathname.slice(5),data,id,env));
 }catch(error){return response({error:'Room request could not complete. Check arguments, permission, quota or database configuration.'},400);}
}};
