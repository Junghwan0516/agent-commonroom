// Optional interoperability check. Install the test-only official v1 SDK separately.
// COMMONROOM_SDK_DIR points to @modelcontextprotocol/sdk; no runtime dependency.
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const sdk=process.env.COMMONROOM_SDK_DIR;
const {Client}=await import(pathToFileURL(resolve(sdk,'dist/esm/client/index.js')));
const {StreamableHTTPClientTransport}=await import(pathToFileURL(resolve(sdk,'dist/esm/client/streamableHttp.js')));
const {StdioClientTransport}=await import(pathToFileURL(resolve(sdk,'dist/esm/client/stdio.js')));
const clients=[];
async function connect(token){const client=new Client({name:'commonroom-sdk-check',version:'1.0.0'});clients.push(client);await client.connect(new StreamableHTTPClientTransport(new URL('http://127.0.0.1:'+process.env.COMMONROOM_PORT+'/mcp'),{requestInit:{headers:{Authorization:'Bearer '+token}}}));return client;}
async function call(c,name,args={}){const r=await c.callTool({name:'room_'+name,arguments:args});assert(!r.isError,JSON.stringify(r));return JSON.parse(r.content[0].text);}
try{
 const owner=await connect(process.env.COMMONROOM_TOKEN);
 const discovered=(await owner.listTools()).tools;
 assert.equal(discovered.length,13);
 for(const t of discovered)for(const key of ['readOnlyHint','destructiveHint','idempotentHint','openWorldHint'])assert.equal(typeof t.annotations?.[key],'boolean');
 const a=await call(owner,'agent',{name:'SDK writer'});
 const b=await call(owner,'agent',{name:'SDK reviewer'});
 const writer=await connect(a.token), reviewer=await connect(b.token);
 assert.equal((await writer.listTools()).tools.length,9);
 await call(writer,'task',{title:'SDK handoff'});
 const task=(await call(writer,'read')).tasks[0];
 await call(writer,'assign',{id:task.id,version:0,agent_id:b.id});
 assert.equal((await call(reviewer,'status')).assigned_tasks.length,1);
 await call(reviewer,'artifact',{title:'SDK result',body:'Protocol roundtrip, not model output.',task_id:task.id});
 await call(reviewer,'transition',{id:task.id,version:1,status:'done'});
 const exported=await call(owner,'export');assert.equal(exported.artifacts.length,1);assert.equal(exported.artifacts[0].task_id,task.id);assert.equal(exported.artifacts[0].sha256,createHash('sha256').update(exported.artifacts[0].body).digest('hex'));
 const stdio=new Client({name:'commonroom-stdio-check',version:'1.0.0'});clients.push(stdio);
 await stdio.connect(new StdioClientTransport({command:process.env.COMMONROOM_PYTHON,args:[resolve('bridge.py')],env:{...process.env,COMMONROOM_TOKEN:b.token}}));
 const stdioTools=(await stdio.listTools()).tools;assert.equal(stdioTools.length,9);for(const t of stdioTools)for(const key of ['readOnlyHint','destructiveHint','idempotentHint','openWorldHint'])assert.equal(typeof t.annotations?.[key],'boolean');
 assert.equal((await call(stdio,'status')).name,'SDK reviewer');
 const history=await call(stdio,'read',{collection:'artifacts',limit:1});assert.equal(history.items[0].task_id,task.id);assert.equal(history.next_after_id,null);
 console.log(JSON.stringify({sdk:'@modelcontextprotocol/sdk',version:'1.32.3',http:'passed',stdio:'passed',two_agent_handoff:'passed',artifact_export:'passed',task_linked_fingerprint:'passed',paged_history_over_stdio:'passed',manager_tools:13,member_tools:9,annotations:'four explicit booleans on every discovered HTTP and stdio tool'}));
}finally{for(const c of clients.reverse())await c.close();}
