// Disposable LOCAL Cloudflare room only. Never use with a production room.
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const base=new URL(process.env.COMMONROOM_CLOUD_URL||'http://127.0.0.1:4188');
assert.equal(base.protocol,'http:');assert(['127.0.0.1','localhost'].includes(base.hostname));
assert(!base.username&&!base.password&&!base.search&&!base.hash&&base.pathname==='/');
const sdk=process.env.COMMONROOM_SDK_DIR;
const {Client}=await import(pathToFileURL(resolve(sdk,'dist/esm/client/index.js')));
const {StreamableHTTPClientTransport}=await import(pathToFileURL(resolve(sdk,'dist/esm/client/streamableHttp.js')));
const clients=[];
async function connect(token){const c=new Client({name:'commonroom-cloud-local-check',version:'1.0.0'});clients.push(c);await c.connect(new StreamableHTTPClientTransport(new URL('/mcp',base),{requestInit:{headers:{Authorization:'Bearer '+token}}}));return c;}
async function call(c,name,args={}){const r=await c.callTool({name:'room_'+name,arguments:args});assert(!r.isError,JSON.stringify(r));return JSON.parse(r.content[0].text);}
try{
 const owner=await connect(process.env.COMMONROOM_TOKEN);
 assert.equal((await owner.listTools()).tools.length,11);
 const a=await call(owner,'agent',{name:'Local SDK writer'}),b=await call(owner,'agent',{name:'Local SDK reviewer'});
 const writer=await connect(a.token),reviewer=await connect(b.token);assert.equal((await writer.listTools()).tools.length,9);
 const task=await call(writer,'task',{title:'Disposable local SDK evidence'});
 await call(writer,'assign',{id:task.id,version:0,agent_id:b.id});
 const body='Local workerd + D1 roundtrip. Not model output. 한글';
 const artifact=await call(reviewer,'artifact',{title:'SDK evidence',body,task_id:task.id});
 await call(reviewer,'transition',{id:task.id,version:1,status:'done'});
 const page=await call(owner,'read',{collection:'artifacts',after_id:artifact.id-1,limit:1});
 assert.equal(page.items[0].id,artifact.id);assert.equal(page.items[0].task_id,task.id);
 assert.equal(page.items[0].sha256,createHash('sha256').update(body).digest('hex'));
 assert.equal((await call(owner,'export')).bounded_window,true);
 await call(owner,'revoke',{id:a.id});await call(owner,'revoke',{id:b.id});
 console.log(JSON.stringify({runtime:'local workerd + D1',sdk:'@modelcontextprotocol/sdk 1.32.3',mcp_http:'passed',two_agent_handoff:'passed',task_linked_fingerprint:'passed',paged_history:'passed',bounded_export:'passed',remote_deployment:'not performed'}));
}finally{for(const c of clients.reverse())await c.close();}
