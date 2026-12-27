const test=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const handlers={};
const puts=[];
const context={URL,Response,Request,console,
 self:{location:{href:'https://example.test/agent-commonroom/sw.js'},addEventListener:(name,fn)=>handlers[name]=fn,clients:{claim:async()=>{}}},
 caches:{open:async()=>({addAll:async()=>{},put:async(req)=>puts.push(req.url)}),keys:async()=>[],delete:async()=>true,match:async()=>new Response('offline shell')},
 fetch:async()=>new Response('public script',{status:200})};
vm.runInNewContext(fs.readFileSync('web/sw.js','utf8'),context);
async function dispatch(path,options={}){
 let promise=null;const waits=[];
 const event={request:new Request('https://example.test'+path,options),respondWith:p=>promise=p,waitUntil:p=>waits.push(p)};
 handlers.fetch(event);if(promise)await promise;await Promise.all(waits);return promise!==null;
}
test('public assets use relative Pages scope and may cache',async()=>{
 assert.equal(await dispatch('/agent-commonroom/app.js'),true);
 assert(puts.includes('https://example.test/agent-commonroom/app.js'));
});
test('API, MCP, credentials, mutations and unknown paths never enter offline cache',async()=>{
 const before=puts.length;
 for(const path of ['/agent-commonroom/api/state','/agent-commonroom/mcp','/api/state','/agent-commonroom/private.json','/agent-commonroom/app.js?token=secret'])assert.equal(await dispatch(path),false);
 assert.equal(await dispatch('/agent-commonroom/app.js',{headers:{Authorization:'Bearer fixture-secret'}}),false);
 assert.equal(await dispatch('/agent-commonroom/',{method:'POST',body:'{}'}),false);
 assert.equal(puts.length,before);
});
