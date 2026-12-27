import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import worker from '../cloud/worker.mjs';
function setup(){const sqlite=new DatabaseSync(':memory:');sqlite.exec(readFileSync('cloud/migrations/0001_room.sql','utf8'));sqlite.exec(readFileSync('cloud/migrations/0002_artifact_evidence.sql','utf8'));return {OWNER_TOKEN:'fixture-owner-token-with-over-32-characters',ASSETS:{fetch:async()=>new Response('<html><head></head><body>fixture</body></html>',{headers:{'Content-Type':'text/html'}})},DB:{prepare(sql){let args=[];return {bind(...v){args=v;return this;},async all(){return {results:sqlite.prepare(sql).all(...args)};},async first(){return sqlite.prepare(sql).get(...args)||null;},async run(){const r=sqlite.prepare(sql).run(...args);return {meta:{changes:Number(r.changes),last_row_id:Number(r.lastInsertRowid)}};}};}}};}
async function request(env,path,data,token=env.OWNER_TOKEN){return worker.fetch(new Request('https://room.example'+path,{method:data===undefined?'GET':'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json',Accept:'application/json, text/event-stream'},...(data===undefined?{}:{body:JSON.stringify(data)})}),env);}
async function action(env,name,data={},token){const r=await request(env,'/api/'+name,data,token);const v=await r.json();assert.equal(r.status,200,JSON.stringify(v));return v;}
test('cloud blocks unauthenticated writes and cross-origin requests',async()=>{const env=setup();assert.equal((await request(env,'/api/state',undefined,'bad')).status,401);const req=new Request('https://room.example/api/message',{method:'POST',headers:{Origin:'https://evil.example','Content-Type':'application/json',Authorization:'Bearer '+env.OWNER_TOKEN},body:'{"body":"bad"}'});assert.equal((await worker.fetch(req,env)).status,403);});
test('two external agents hand off work and publish results without model API',async()=>{const env=setup();const a=await action(env,'agent',{name:'Writer'});const b=await action(env,'agent',{name:'Reviewer'});const task=await action(env,'task',{title:'Real assignment'},a.token);await action(env,'assign',{id:task.id,version:0,agent_id:b.id},a.token);const denied=await request(env,'/api/transition',{id:task.id,version:1,status:'done'},a.token);assert.equal(denied.status,400);await action(env,'artifact',{title:'Evidence',body:'Reviewed output'},b.token);await action(env,'transition',{id:task.id,version:1,status:'done'},b.token);const state=await action(env,'read');assert.equal(state.tasks[0].status,'done');assert.equal(state.artifacts[0].body,'Reviewed output');assert.equal(state.supports_model_run,false);assert(!JSON.stringify(state).includes(a.token));});
test('cloud role tools are complete booleans; hosted model run not advertised',async()=>{const env=setup();const member=await action(env,'agent',{name:'Member'});for(const [token,n]of [[env.OWNER_TOKEN,11],[member.token,9]]){const r=await request(env,'/mcp',{jsonrpc:'2.0',id:1,method:'tools/list'},token);const v=await r.json();assert.equal(v.result.tools.length,n);for(const t of v.result.tools){assert.notEqual(t.name,'room_run');assert.equal(Object.keys(t.annotations).length,4);assert(Object.values(t.annotations).every(x=>typeof x==='boolean'));}}const denied=await request(env,'/api/agent',{name:'Escalation',manager:true},member.token);assert.equal(denied.status,400);});
test('static page never issues owner cookie; no service worker on connected room',async()=>{const env=setup();const r=await request(env,'/');assert.equal(r.headers.get('Set-Cookie'),null);assert((await r.text()).includes('commonroom-server'));assert.equal((await request(env,'/sw.js')).status,404);});
test('cloud enforces message, body and storage caps',async()=>{const env=setup();assert.equal((await request(env,'/api/message',{body:'x'.repeat(4001)})).status,400);await env.DB.prepare("INSERT INTO agents(id,name,hash,manager) VALUES('a','a','hash',0)").run();for(let i=1;i<32;i++)await env.DB.prepare('INSERT INTO agents(id,name,hash,manager) VALUES(?,?,?,?)').bind('a'+i,'a','hash'+i,0).run();assert.equal((await request(env,'/api/agent',{name:'Over cap'})).status,400);});

test('cloud artifact fingerprints require authorized task links and preserve unicode',async()=>{
 const env=setup(),a=await action(env,'agent',{name:'Alice'}),b=await action(env,'agent',{name:'Bob'});
 const task=await action(env,'task',{title:'Evidence task'},a.token);
 assert.equal((await request(env,'/api/artifact',{title:'Wrong owner',body:'text',task_id:task.id},b.token)).status,400);
 assert.equal((await request(env,'/api/artifact',{title:'Missing task',body:'text',task_id:999},a.token)).status,400);
 const body='한글\nline 2 🚀';
 await action(env,'artifact',{title:'Evidence',body,task_id:task.id},a.token);
 const {artifacts}=await action(env,'read');
 const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(body))),b=>b.toString(16).padStart(2,'0')).join('');
 assert.equal(artifacts[0].sha256,digest);assert.equal(artifacts[0].task_id,task.id);
});
test('cloud history recovers older records and excludes inserts beyond its high-water mark',async()=>{
 const env=setup();for(let i=0;i<55;i++)await action(env,'message',{body:String(i)});
 assert.equal((await action(env,'read')).messages.length,40);
 const first=await action(env,'read',{collection:'messages',limit:30});
 await action(env,'message',{body:'later'});
 const last=await action(env,'read',{collection:'messages',limit:30,after_id:first.next_after_id,until_id:first.until_id});
 assert.deepEqual([...first.items,...last.items].map(x=>x.id),Array.from({length:55},(_,i)=>i+1));assert.equal(last.next_after_id,null);
 for(const args of [{collection:'agents'},{collection:'messages',limit:101},{collection:'tasks',after_id:-1},{collection:'tasks',after_id:2,until_id:1}])assert.equal((await request(env,'/api/read',args)).status,400);
 const rpc=await request(env,'/mcp',{jsonrpc:'2.0',id:1,method:'tools/call',params:{name:'room_read',arguments:{collection:'messages',limit:5}}});
 assert.equal(JSON.parse((await rpc.json()).result.content[0].text).items.length,5);
});
