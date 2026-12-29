'use strict';
const $ = s => document.querySelector(s);
const local = location.hostname === '127.0.0.1' || location.hostname === 'localhost';
let team=null, useTeam=false;
let accessToken = '';
let live = false, language = 'en', timer = null, busy = false;
let state = {messages: [], tasks: [], artifacts: [], agents: [], run: null};
const roles = ['Planner', 'Writer', 'Reviewer'];
const examples = {
 launch: {goal: 'Launch a local-first CSV comparison tool for independent analysts.', plan: 'Audience: analysts investigating changed exports.\nDeliverables: a headline, a short launch post, and a release checklist.\nAcceptance: explain the key-based comparison, include an example, and avoid unverified adoption claims.', draft: '# Know what changed before you explain why.\n\nCompare two CSV snapshots by record identity. Inspect added, removed and modified rows, then share an offline evidence report.\n\nLaunch post: “Your dashboard moved. Which records changed? Try a fictional before/after dataset, inspect the changed cells, and download the evidence.”\n\nRelease checks: parsing fixtures; duplicate-key rejection; report export; clear limits.', review: 'Review opinion — no tests were executed.\n\nThe draft is concrete, but “offline” needs qualification: the hosted app loads website assets; exported reports can work offline. Add exact-text comparison rules and input-size limits.\n\nNext action: run export and parsing checks before making release claims.', artifact: '# Launch brief\n\nAudience: independent analysts debugging changed CSV exports.\nHeadline: Know what changed before you explain why.\nProof to show: a fictional before/after dataset and record-level evidence.\nRequired documentation: key rules, text comparison semantics, input limits, and report contents.\nOpen review: execute parser/export checks before release.\n\nThis is a hand-authored demonstration artifact, not generated AI output.'},
 data: {goal: 'Review whether monthly energy observations support a fair comparison.', plan: 'Start with observation coverage, then inspect timestamps and measurement units. Compare operating conditions before ranking months.\nAcceptance: counts reconcile; gaps stay visible; MW is never labeled MWh.', draft: 'Illustrative source summary:\nJanuary: 4,325 / 4,464 records (96.89%).\nMay: 3,238 / 4,464 (72.54%).\nJune: 3,234 / 4,320 (74.86%).\n\nA monthly mean summarizes observed rows. Missing intervals may affect the comparison. Identify gaps and inspect load/temperature overlap next.', review: 'Review opinion — these fixture values were supplied, not queried here.\n\nCount completeness does not establish uptime. A row-count ratio of 100% can coexist with duplicate timestamps. Check uniqueness separately. Do not infer an outage or a causal saving from a gap.', artifact: '# Data review checklist\n\n- Reconcile row totals.\n- Audit missing and duplicate timestamps.\n- Inspect long observation intervals.\n- Keep units and valid counts visible.\n- Compare load and temperature support.\n- Report insufficient evidence honestly.\n\nThis room does not connect to BigQuery. Example values are fixtures.'},
 code: {goal: 'Review a CSV report feature before merging a release.', plan: 'Writer: outline the parser and report contract. Reviewer: identify failure cases.\nAcceptance: export is readable offline; untrusted values remain text; unsupported formats fail clearly.', draft: 'Proposed contract:\nInput: UTF-8 CSV, unique headers, exact key tuples.\nOutput: escaped text evidence with counts and source row references.\nTests to execute: quoted newlines, duplicate keys, missing fields, schema changes, and HTML-shaped values.\n\nNo code has been executed in this example.', review: 'Review opinion — not a test result.\n\nAdd a composite-key delimiter collision case. A screenshot is not proof of escaping. Verify the exported report, not only the preview. Require an actual test run before marking the release task done.', artifact: '# Review handoff\n\nRequired tests:\n1. Quoted CSV newlines.\n2. Duplicate and empty keys.\n3. Composite key collisions.\n4. Schema drift.\n5. HTML-shaped content rendered as text.\n6. Offline report loading.\n\nDisposition: awaiting executed checks.\nThis example intentionally does not claim passing tests.'}
};
const ko = {workspace:'내 작업 공간',room:'협업 작업실',roomLabel:'하나의 목표, 함께 쓰는 공간',team:'참여자',connect:'AI 비서 연결',ownership:'내 공간, 내가 보관하는 기록.<br>별도 호스팅 AI 구독 없이.',setup:'로컬 실행·연결 가이드 ↗',tagline:'각자의 AI와 함께, 결과물까지.',headline:'복사와 전달은 줄이고.<br>함께 완성하세요.',subtitle:'같은 대화, 담당자가 있는 작업 보드, 가져갈 수 있는 결과물을 한곳에.',goalLabel:'어떤 일을 함께 할까요?',run:'예시 실행',stop:'중단',conversation:'대화',board:'작업 보드',artifacts:'결과물',export:'기록 내보내기',send:'보내기',addTask:'작업 추가',artifactNote:'저장할 때마다 새 텍스트 결과물이 생깁니다. AI 검토는 의견이며 코드·테스트를 실행하지 않습니다.',artifactTitle:'결과물 제목',artifactBody:'내용',saveArtifact:'결과물 저장',footer:'오픈소스. 로컬 우선. 함께 끝내는 작업 공간.',connectionTitle:'비서를 작업실에 연결하기'};
const originals = new Map([...document.querySelectorAll('[data-i]')].map(el=>[el,el.innerHTML]));
function translate(){for(const [el,value] of originals) el.innerHTML=language==='ko'?(ko[el.dataset.i]||value):value; document.documentElement.lang=language; $('#language').textContent=language==='ko'?'English':'한국어'; mode();}
function mode(){ $('#mode').textContent=live?(language==='ko'?(state.backend==='cloudflare-free'?'HTTPS 작업실 · 실제 AI 연결':'로컬 작업실 · 실제 연결'):(state.backend==='cloudflare-free'?'Connected HTTPS workspace · your agents':'Local workspace · live connections')):(language==='ko'?'체험 모드 · 직접 작성한 예시 · AI 호출 없음':'Interactive example · hand-authored replay · no AI calls'); if(live&&state.backend==='cloudflare-free')$('#export').textContent=language==='ko'?'최근 화면 내보내기':'Export recent view'; if(useTeam)return teamView();if(live)$('#run').textContent=language==='ko'?'로컬 AI 팀 실행':'Run local AI team';}
function node(tag,text,cls){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;}
function toast(text){$('#toast').textContent=text;$('#toast').hidden=false;setTimeout(()=>$('#toast').hidden=true,6000);}
function save(name,text,type='text/plain'){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}
async function api(action,data){const response=await fetch('/api/'+action,{method:'POST',headers:{'Content-Type':'application/json',...(accessToken?{'Authorization':'Bearer '+accessToken}:{})},body:JSON.stringify(data)});const result=await response.json();if(!response.ok)throw Error(result.error||'Request failed');return result;}
function empty(parent,title,body){const box=node('div',undefined,'empty');box.append(node('b',title),node('span',body));parent.append(box);}
function render(){
 const agents=$('#agents');agents.replaceChildren();const members=live?state.agents:roles.map((name,i)=>({name,id:i}));
 if(!members.length)agents.append(node('p','No external agents connected yet.','muted'));
 members.forEach(agent=>{const row=node('div',undefined,'agent');row.append(node('span',agent.name[0],'avatar'));const info=node('div',agent.name);info.append(node('small',live?'External participant':'Example role'));row.append(info);if(live&&state.manager){const revoke=node('button','×','revoke');revoke.title='Revoke access';revoke.onclick=()=>mutate('revoke',{id:agent.id});row.append(revoke);}agents.append(row);});
 const messages=$('#messages');messages.replaceChildren();if(!state.messages.length)empty(messages,language==='ko'?'팀이 모일 자리입니다.':'A place for the team to think.',live?'Connect an agent, post context, or run an installed local model.':'Choose a scenario and run the example. You can also add your own messages and tasks.');
 state.messages.forEach(m=>{const row=node('article',undefined,'message');row.append(node('span',m.author[0],'avatar'));const content=node('div',undefined,'content');content.append(node('strong',m.author),node('span',live?'Room record':'Example / local edit','stamp'),node('pre',m.body));row.append(content);messages.append(row);});
 const tasks=$('#tasks');tasks.replaceChildren();['todo','doing','review','done'].forEach(status=>{const col=node('div',undefined,'column');col.append(node('h3',({todo:'To do',doing:'In progress',review:'Needs review',done:'Done'})[status]));state.tasks.filter(t=>t.status===status).forEach(t=>{const card=node('div',undefined,'task');card.append(node('p',t.title),node('small',t.owner));const sel=node('select');sel.setAttribute('aria-label','Status: '+t.title);['todo','doing','review','done'].forEach(v=>{const o=node('option',v);o.value=v;sel.append(o);});sel.value=t.status;if(live&&!state.manager&&t.owner!==state.self_name+' ['+state.self_id+']')sel.disabled=true;sel.onchange=()=>mutate('transition',{id:t.id,version:t.version,status:sel.value});card.append(sel);if(live&&state.agents.length&&(state.manager||t.owner===state.self_name+' ['+state.self_id+']')){const assign=node('select');assign.setAttribute('aria-label','Assign: '+t.title);const prompt=node('option','Assign to agent…');prompt.value='';assign.append(prompt);state.agents.forEach(a=>{const opt=node('option',a.name);opt.value=a.id;assign.append(opt);});assign.onchange=()=>{if(assign.value)mutate('assign',{id:t.id,version:t.version,agent_id:assign.value});};card.append(assign);}col.append(card);});tasks.append(col);});
 const linked=$('#artifacttask'),selected=linked.value;linked.replaceChildren(node('option','No linked task'));linked.firstChild.value='';state.tasks.filter(t=>!live||state.manager||t.owner===state.self_name+' ['+state.self_id+']').forEach(t=>{const o=node('option','#'+t.id+' · '+t.title);o.value=t.id;linked.append(o);});linked.value=selected;
 const files=$('#files');files.replaceChildren();if(!state.artifacts.length)empty(files,'Nothing hidden in the chat.','Save drafts, reviews and final deliverables here.');state.artifacts.forEach((f,i)=>{const card=node('article',undefined,'artifact');const head=node('header');const button=node('button','Download .md');button.onclick=()=>save('commonroom-artifact-'+f.id+'.md',f.body);const proof=node('button','Download evidence .json');proof.onclick=()=>save('commonroom-artifact-'+f.id+'.json',JSON.stringify({format:'commonroom-artifact/1',artifact:f},null,2),'application/json');head.append(node('h3',f.title),button,proof);card.append(head,node('p',f.author+' · artifact '+(i+1),'muted'),node('pre',f.body));if(f.task_id)card.append(node('p','Linked task #'+f.task_id,'muted'));card.append(node('small',f.sha256?'Content SHA-256: '+f.sha256:'No fingerprint · example or legacy record','fingerprint'));if($('#providerDialog')&&f.title==='Review'&&f.task_id&&state.artifacts.some(a=>a.title==='Draft'&&a.task_id===f.task_id)){
 const lab=node('a',language==='ko'?'Review Lab에서 검토':'Open in Review Lab','lab-link');
 lab.href='/review.html#task='+f.task_id;lab.target='_blank';lab.rel='noreferrer';card.append(lab);
}files.append(card);});
 if(live&&(!state.manager||state.supports_model_run===false))$('#run').disabled=true;
 if($('#openAPI'))$('#openAPI').disabled=state.run?.status==='running';
 if(useTeam){teamView();return;}
 if(live&&state.run){$('#runstatus').textContent=state.run.status+' · '+state.run.step+'/'+(state.run.limit||3)+' · '+state.run.model+(state.run.error?' · '+state.run.error:'');busy=state.run.status==='running';$('#run').disabled=busy||!state.manager||state.supports_model_run===false;$('#stop').hidden=!busy||!state.manager;}
}
async function refresh(){if(!live||document.hidden)return;try{const r=await fetch('/api/state',{headers:accessToken?{'Authorization':'Bearer '+accessToken}:{}});if(!r.ok)throw Error('Disconnected');const previous=state.run;
 state=await r.json();
 if(team&&state.run?.team&&state.run.status==='complete'){
  if(!state.run.external)team.missing=0;
  if(previous?.status==='running')switchTab('artifacts');
 }
 render();}catch(e){$('#runstatus').textContent='Connection lost. Reopen the local server.';}}
async function mutate(action,data){try{if(live){await api(action,data);await refresh();return;}if(action==='message')state.messages.push({author:'You',body:data.body});if(action==='task')state.tasks.push({id:Date.now(),title:data.title,owner:'You',status:'todo',version:0});if(action==='transition'){const t=state.tasks.find(t=>t.id===data.id);t.status=data.status;t.version++;}if(action==='artifact')state.artifacts.push({...data,id:Date.now(),author:'You'});render();}catch(e){toast(e.message);}}
function switchTab(tab){for(const el of document.querySelectorAll('[data-tab]'))el.setAttribute('aria-selected',el.dataset.tab===tab?'true':'false');for(const el of document.querySelectorAll('.panel'))el.hidden=el.id!==tab;}
function stopExample(){clearTimeout(timer);timer=null;busy=false;$('#run').disabled=false;$('#stop').hidden=true;$('#runstatus').textContent='Stopped. Existing outputs retained.';}
function replay(){if(busy)return;if(state.messages.length&&!confirm(language==='ko'?'예시를 다시 시작하면 현재 체험 기록이 초기화됩니다. 계속할까요?':'Restart the example and clear current example records?'))return;resetHistory();const ex=examples[$('#scenario').value];state={messages:[{author:'You',body:ex.goal}],tasks:roles.map((owner,i)=>({id:i+1,title:['Define the plan','Prepare the draft','Challenge the claims'][i],owner,status:i===0?'doing':'todo',version:0})),artifacts:[],agents:[]};busy=true;$('#run').disabled=true;$('#stop').hidden=false;switchTab('conversation');render();let step=0;function tick(){state.messages.push({author:roles[step],body:[ex.plan,ex.draft,ex.review][step]});state.tasks[step].status=step===2?'review':'done';if(step<2)state.tasks[step+1].status='doing';$('#runstatus').textContent='Example step '+(step+1)+' / 3';if(step===2){state.artifacts.push({id:1,title:'Reviewable handoff.md',author:'Example team',body:ex.artifact});busy=false;$('#run').disabled=false;$('#stop').hidden=true;$('#runstatus').textContent='Example complete · 1 artifact · review pending';render();return;}step++;render();timer=setTimeout(tick,900);}timer=setTimeout(tick,700);}
$('#run').onclick=async()=>{if(!live)return replay();
 if(useTeam){
  const goal=$('#goal').value.trim();
  if(!goal){$('#goal').focus();return;}
  $('#run').disabled=true;
  try{
   await api('team-start',{goal,mode:team.ollama?'ollama':'compact',download_bytes:team.missing,specialists});
   switchTab('conversation');await refresh();
  }catch(e){toast(e.message);$('#run').disabled=false;}
  return;
 }
 try{await api('run',{goal:$('#goal').value});await refresh();}catch(e){toast(e.message);}};
$('#stop').onclick=async()=>{if(!live)return stopExample();try{await api('stop',{});toast('Stop requested. The current model call may finish, but its output will be discarded.');}catch(e){toast(e.message);}};
$('#scenario').onchange=()=>{$('#goal').value=examples[$('#scenario').value].goal;};
$('#goal').value=examples.launch.goal;
$('#composer').onsubmit=e=>{e.preventDefault();const input=$('#message');mutate('message',{body:input.value});input.value='';};
$('#taskform').onsubmit=e=>{e.preventDefault();const input=$('#tasktitle');mutate('task',{title:input.value});input.value='';};
$('#artifactform').onsubmit=e=>{e.preventDefault();mutate('artifact',{title:$('#artifacttitle').value,body:$('#artifactbody').value,...($('#artifacttask').value?{task_id:Number($('#artifacttask').value)}:{})});};
$('#export').onclick=()=>save('commonroom-records.json',JSON.stringify({format:'commonroom/1',mode:live?(state.backend==='cloudflare-free'?'cloud':'local'):'example',...(state.backend==='cloudflare-free'?{bounded_window:true}:{}),...state},null,2),'application/json');
$('#language').onclick=()=>{language=language==='en'?'ko':'en';translate();render();};
for(const button of document.querySelectorAll('[data-tab]'))button.onclick=()=>switchTab(button.dataset.tab);
$('#connect').onclick=()=>{$('#credentials').replaceChildren();$('#agentmanager').checked=false;$('#connectionHelp').textContent=live?'MCP endpoint: '+location.origin+'/mcp (Bearer token). REST: /api/<action>. Remote agents need your HTTPS deployment; 127.0.0.1 works only on this computer. Local stdio clients use bridge.py. Owners/managers can issue tokens below.':'This hosted page is a browser-only example. To connect real agents, download the repository and run python3 server.py on your computer. See the setup guide for REST and MCP stdio. No named commercial assistant has been certified.';$('#createagent').hidden=!live||!state.manager;$('#agentname').hidden=!live||!state.manager;$('#managerlabel').hidden=!live||!state.manager;$('#connection').showModal();};
$('#connectquick').onclick=()=>$('#connect').click();
$('#createagent').onclick=async()=>{try{const result=await api('agent',{name:$('#agentname').value,manager:$('#agentmanager').checked});const area=$('#credentials');area.replaceChildren(node('p','Copy this token now. It will not be shown again.'),node('pre',result.token),node('p','Remote MCP: '+location.origin+'/mcp — send this token in the Authorization: Bearer header. Local stdio: set COMMONROOM_TOKEN and launch bridge.py. Manager permission: '+($('#agentmanager').checked?'enabled':'disabled')+'.'));await refresh();}catch(e){toast(e.message);}};
let historyPage=null;
function resetHistory(){historyPage=null;$('#historyrecords').replaceChildren();$('#historystatus').textContent='';$('#historyload').textContent='Load first page';$('#historyload').disabled=false;$('#historyexport').disabled=true;}
$('#historycollection').onchange=resetHistory;
$('#historyload').onclick=async()=>{
 const button=$('#historyload');button.disabled=true;$('#historycollection').disabled=true;
 try{
  const collection=$('#historycollection').value;
  const page=live?await api('read',{collection,limit:50,...(historyPage?{after_id:historyPage.next_after_id,until_id:historyPage.until_id}:{})}):{collection,items:state[collection],next_after_id:null,consistency:'example_records_only'};
  historyPage=page;const rows=$('#historyrecords');rows.replaceChildren();
  page.items.forEach(r=>{const card=node('article',undefined,'artifact');card.append(node('strong','#'+r.id+' · '+(r.title||r.author||collection)),node('pre',JSON.stringify(r,null,2)));rows.append(card);});
  $('#historystatus').textContent=page.items.length+' records · '+(live?'bounded scan; concurrent edits may appear':'example only');
  button.textContent=page.next_after_id===null?'End of collection':'Next page';button.disabled=page.next_after_id===null;$('#historyexport').disabled=false;
 }catch(e){toast(e.message);button.disabled=false;}finally{$('#historycollection').disabled=false;}
};
$('#historyexport').onclick=()=>{if(historyPage)save('commonroom-history-page.json',JSON.stringify(historyPage,null,2),'application/json');};
function teamView(){
 const k=language==='ko', j=state.run, active=j?.status==='running';
 if($('#openAPI'))$('#openAPI').disabled=active;
 if($('#specialists'))$('#specialists').hidden=active||!useTeam;
 const mb=Math.ceil(team.missing/1000000);
 $('#teaminfo').hidden=!useTeam;
 $('#teamtoggle').hidden=!state.model||active;
 $('#teamtoggle').textContent=useTeam?(k?'기존 단일 모델 모드':'Single model'):(k?'팀 모드로 전환':'Team mode');
 $('#teamnames').textContent=team.ollama?'Qwen 3 8B → Gemma 3 12B':'Qwen 2.5 0.5B → Qwen 2.5 1.5B';
 $('#teamhint').textContent=(k?'이 컴퓨터에서 초안 작성과 검토를 진행합니다.':'Draft and review run on this computer.')+
  (mb?' '+(k?'최초 모델 다운로드 약 ':'First download about ')+mb+' MB · Hugging Face':'');
 $('#goal').maxLength=useTeam?4000:8000;
 $('#goal').placeholder=k?'AI 팀에게 맡길 작업을 입력하세요':'What should your team work on?';
 $('#run').disabled=active;$('#stop').hidden=!active;
 if(!useTeam)return;
 $('#run').textContent=active?(k?'작업 중…':'Working…'):mb?(k?'다운로드 후 실행':'Download & run'):(k?'AI 팀 실행':'Run AI team');
 if(!j)return;
 const steps={prepare:k?'준비 중':'Preparing',verify:k?'파일 확인 중':'Checking files',draft:k?'초안 작성 중':'Writing draft',review:k?'검토 중':'Reviewing',save:k?'저장 중':'Saving'};
 const finished={complete:k?'완료 · 대화와 결과물에서 확인하세요':'Ready · see Conversation and Artifacts',stopped:k?'중단됨':'Stopped',failed:(k?'실패 · 인터넷, 저장 공간, 메모리를 확인한 뒤 다시 실행하세요. ':'Failed · check connection, storage and RAM, then retry. ')+(j.error||'')};
 if(j.external&&j.status==='failed'){
  $('#runstatus').textContent=(k?'API 실행 실패 · 키, 모델 ID, 할당량 확인 · ':'API failed · check key, model ID and quota · ')+j.error;return;
 }
 $('#runstatus').textContent=active?((['draft','review'].includes(j.stage)?(j.step+1)+'/'+j.limit+' · ':'')+ (steps[j.stage]||j.stage||j.model)):finished[j.status];
}
const specialists=[];
function setupSpecialists(){
 const panel=node('div',undefined,'specialists'),list=node('div'),add=node('button','＋ Add AI · AI 추가');
 panel.id='specialists';panel.append(list,add);$('#teaminfo').after(panel);
 const roles={Evidence:'근거 확인',Critic:'반론',Editor:'편집',Planner:'계획',Analyst:'수치 분석',Translator:'번역'};
 function draw(){
  list.replaceChildren();
  for(const [i,item] of specialists.entries()){
   const row=node('div'),role=node('select'),slot=node('select');
   role.setAttribute('aria-label','Role '+(i+1));slot.setAttribute('aria-label','Model '+(i+1));
   for(const [key,ko] of Object.entries(roles))role.add(new Option(key+' · '+ko,key));
   slot.add(new Option('Local · 초안 모델','draft'));
   slot.add(new Option('Local · 검토 모델','review'));
   role.value=item.role;slot.value=item.slot;
   role.onchange=()=>item.role=role.value;slot.onchange=()=>item.slot=slot.value;
   const up=node('button','↑'),remove=node('button','×');
   up.disabled=i===0;up.setAttribute('aria-label','Move up '+(i+1));remove.setAttribute('aria-label','Remove '+(i+1));
   up.onclick=()=>{specialists.splice(i-1,0,...specialists.splice(i,1));draw()};
   remove.onclick=()=>{specialists.splice(i,1);draw()};
   row.append(node('strong',String(i+1)),role,slot,up,remove);list.append(row);
  }
  add.disabled=specialists.length===6;
  add.textContent='＋ Add AI · AI 추가  ('+(specialists.length+2)+'/8)';
 }
 add.onclick=()=>{specialists.push({role:Object.keys(roles)[specialists.length],slot:'review'});draw()};
 draw();
}
function setupProviders(){
 const dialog=$('#providerDialog'),form=$('#providerForm'),list=$('#members');
 const open=node('button','Choose models · 모델별 연결');open.id='openAPI';
 $('.goal-footer').prepend(open);
 const services={openai:'OpenAI GPT',gemini:'Google Gemini',claude:'Anthropic Claude',ollama:'Ollama · Local'};
 const hints={openai:'gpt-4.1-mini',gemini:'gemini-2.5-flash',claude:'claude-sonnet-4-6'};
 let rows=[],installed=[],loading=false;
 const local=r=>r.service.value==='ollama';
 const calls=()=>rows.filter(r=>!local(r)).length;
 function clearKeys(){for(const r of rows)r.key.value='';}
 function sync(){
  const n=calls();
  if(!n)$('#charges').textContent=language==='ko'?'로컬 실행 · 외부 API 호출 0회':'Local only · 0 external calls';
  else $('#charges').textContent=language==='ko'
   ?'외부 API 최대 '+n+'회 · 키 소유자에게 요금이 발생할 수 있습니다. 키는 이번 실행에만 사용합니다.'
   :'Up to '+n+' external calls. Your API keys may be billed and are used for this run only.';
  $('#submitAPI').disabled=rows.some(r=>local(r)&&!r.tag.value);
 }
 function tags(r){
  r.tag.replaceChildren(...installed.map(m=>new Option(m,m)));
  if(!installed.length)r.tag.add(new Option(loading?'Loading…':'Start Ollama · 로컬 모델 없음',''));
  r.tag.value=installed.includes(r.saved)?r.saved:installed[0]||'';
 }
 function member(title,index){
  const box=node('fieldset'),pair=node('div',undefined,'rolepick');
  box.append(node('legend',(index+1)+' · '+title),pair);
  const service=node('select'),model=node('input'),tag=node('select'),key=node('input');
  const r={service,model,tag,key};rows.push(r);
  for(const [id,name] of Object.entries(services))service.add(new Option(name,id));
  service.value=index===0?'openai':index===specialists.length+1?'gemini':'ollama';
  for(const [input,caption,parent] of [[service,'Provider · 서비스',pair],[model,'Model ID',pair],[tag,'Installed · 설치 모델',pair],[key,'API key · 개인 키',box]]){
   const label=node('label',caption);label.append(input);parent.append(label);input.required=true;
   input.setAttribute('aria-label',title+' '+caption);
  }
  key.type='password';key.autocomplete='off';key.maxLength=512;key.minLength=12;
  model.maxLength=100;model.spellcheck=false;
  service.onchange=()=>{
   key.value='';model.value='';model.placeholder=hints[service.value]||'';
   for(const input of [model,key])input.disabled=input.parentElement.hidden=local(r);
   tag.disabled=tag.parentElement.hidden=!local(r);
   if(local(r))tags(r);
   sync();
  };
  tag.onchange=()=>{r.saved=tag.value;sync()};
  service.onchange();list.append(box);
 }
 open.onclick=async()=>{
  if(!$('#goal').value.trim()){toast(language==='ko'?'할 일을 먼저 입력하세요.':'Enter your task first.');$('#goal').focus();return;}
  $('#providerHelp').textContent=language==='ko'
   ?'각 역할에 서비스와 모델을 지정하세요. Ollama는 이 컴퓨터에서 실행합니다. 선택한 서비스에 작업, 초안과 직전 의견이 단계별로 전달됩니다. 작업실 참여자는 결과를 볼 수 있습니다.'
   :'Choose a service and model per role. Ollama runs locally. Each selected service receives the task and, when available, the draft and previous notes. Room members can read results.';
  clearKeys();list.replaceChildren();rows=[];installed=[];loading=true;
  ['Draft · 초안',...specialists.map(s=>s.role),'Review · 검토'].forEach(member);
  dialog.showModal();dialog.scrollTop=0;
  try{installed=(await api('local-models',{})).models;}catch{installed=[];}
  loading=false;rows.filter(local).forEach(tags);sync();
 };
 $('#cancelAPI').onclick=()=>dialog.close();
 dialog.addEventListener('close',clearKeys);
 window.addEventListener('pagehide',clearKeys);
 form.onsubmit=async event=>{
  event.preventDefault();
  const members=rows.map(r=>local(r)?{provider:'ollama',model:r.tag.value}:
   {provider:r.service.value,model:r.model.value.trim(),key:r.key.value.trim()});
  const payload={goal:$('#goal').value.trim(),mode:'api',confirm_api:true,specialists,confirmed_calls:calls(),members};
  clearKeys();dialog.close();open.disabled=true;
  try{await api('team-start',payload);switchTab('conversation');await refresh();}
  catch(e){toast(e.message);open.disabled=false;}
 };
}
async function detectTeam(){
 if(!local||!live||state.self_id!=='human')return;
 try{
  const info=await api('team-info',{});
  if($('#providerDialog')){setupProviders();setupSpecialists();$('.lab-link').textContent='Review Lab · AI 답변 검토';}
  if(!info.ollama&&!info.bundled){if(!state.model)$('#run').hidden=true;return;}
  team={...info,missing:info.ollama?0:info.missing};useTeam=true;
  $('.download-panel').hidden=true;
  if(navigator.language.startsWith('ko')){language='ko';translate();}
  teamView();
 }catch{}
}
$('#teamtoggle').onclick=()=>{useTeam=!useTeam;teamView();mode();render();};
function ready(){
 if(live)$('#goal').value='';$('#scenario').hidden=live;$('#goal').readOnly=!live;
 if(!live)$('#goal').title='Example scenarios use hand-authored fixtures. Arbitrary AI generation requires your own server.';
 mode();render();
 if(state.backend==='cloudflare-free'){$('#export').textContent='Export recent view';$('#artifactbody').maxLength=16000;}
 if(state.supports_model_run===false){$('#run').hidden=true;$('#goal').placeholder='Post the goal below and assign tasks to your connected agents.';$('#goal').readOnly=true;$('#goal').value='Cloud workspace: connected agents use their own models. No paid model API is called by this server.';}
 if(live&&(!state.manager||state.supports_model_run===false))$('#run').disabled=true;
}
$('#signinsubmit').onclick=async()=>{
 accessToken=$('#roomtoken').value.trim();
 try{const r=await fetch('/api/state',{headers:{Authorization:'Bearer '+accessToken}});if(!r.ok)throw Error('Token not accepted');state=await r.json();live=true;$('#roomtoken').value='';$('#signin').close();setInterval(refresh,state.backend==='cloudflare-free'?15000:2000);ready();}catch(e){accessToken='';$('#signinerror').textContent=e.message;}
};
async function boot(){
 const server=document.querySelector('meta[name="commonroom-server"]');
 if(local||server){try{const r=await fetch('/api/state');if(r.ok){state=await r.json();live=true;setInterval(refresh,state.backend==='cloudflare-free'?15000:2000);}else if(r.status===401&&server){$('#signin').showModal();}}catch{}}
 ready();await detectTeam();
}
boot();
