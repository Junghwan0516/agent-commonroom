const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {JSDOM}=require('jsdom');

test('review lab compares scenarios and isolates selected evidence',async t=>{
 const dom=new JSDOM(fs.readFileSync('web/review.html','utf8'),{runScripts:'dangerously'});
 const w=dom.window, $=id=>w.document.getElementById(id);
 t.after(()=>w.close());
 assert.deepEqual(JSON.parse($('sample').textContent), JSON.parse(fs.readFileSync('validation/build-events.json')));
 assert.equal(w.document.querySelectorAll('.gap').length,9);
 const counts=$('counts').textContent;
 for(const i of [1,2]){
  w.document.querySelector('[data-mode="'+i+'"]').click();
  assert.equal($('counts').textContent,counts);
  assert.match($('result').textContent,i===1?/Monday 0/:/Monday 8/);
 }
 const row=(task_id,title)=>({author:'test',task_id,title,body:'<img src=x>'+task_id});
 const data={format:'commonroom/1',secret:'exclude me',artifacts:[1,2].flatMap(i=>[row(i,'Draft'),row(i,'Review')])};
 const upload=payload=>$('load').onchange({target:{files:[{size:999,text:async()=>JSON.stringify(payload)}]}});
 await upload(data);
 assert.equal($('answers').querySelector('img'),null);
 assert.ok($('answers').textContent.includes('<img src=x>2'));
 $('pair').value='1';$('pair').onchange();
 $('answers').querySelector('input').click();
 $('notes').value='check evidence';
 $('lang').click();
 assert.match($('score').textContent,/Draft 1\/3/);
 await upload({format:'commonroom/1',artifacts:[row(1,'Draft'),row(2,'Review')]});
 assert.ok($('error').textContent);
 let output;
 w.URL.createObjectURL=blob=>{output=blob;return 'blob:test'};
 w.HTMLAnchorElement.prototype.click=()=>{};
 $('save').click();
 const report=await new Promise(resolve=>{
  const reader=new w.FileReader();
  reader.onload=()=>resolve(JSON.parse(reader.result));
  reader.readAsText(output);
 });
 assert.equal(report.answers.id,1);
 assert.equal(report.notes,'check evidence');
 assert.equal(report.checked.Draft[0],true);
 assert.ok(!JSON.stringify(report).includes('exclude me'));
});

test('desktop task uses a general rubric and local pair endpoint only',async t=>{
 const dom=new JSDOM(fs.readFileSync('web/review.html','utf8'),{
  runScripts:'dangerously',url:'http://127.0.0.1:4178/review.html#task=42',
  beforeParse(w){
   w.fetch=async(path,options)=>{
    assert.equal(path,'/api/review-pair');
    assert.equal(JSON.parse(options.body).task,42);
    return {ok:true,json:async()=>({format:'commonroom/1',artifacts:['Draft','Review'].map(title=>({title,task_id:42,body:'saved '+title,author:'AI'}))})};
   };
  }
 });
 t.after(()=>dom.window.close());
 await new Promise(resolve=>setImmediate(resolve));
 const doc=dom.window.document;
 assert.match(doc.querySelector('#answers').textContent,/saved Review/);
 assert.doesNotMatch(doc.querySelector('#answers').textContent,/8 vs 1/);
 assert.equal(doc.querySelector('#save').disabled,false);
 assert.equal(doc.querySelector('h1').hidden,true);
});

test('CI runs compares equal push counts without assuming one build per push',async t=>{
 const dom=new JSDOM(fs.readFileSync('web/review.html','utf8'),{
  runScripts:'dangerously',url:'https://example.test/review.html?case=ci-runs'
 });
 const w=dom.window, d=w.document, q=s=>d.querySelector(s);
 t.after(()=>w.close());
 const trial=JSON.parse(fs.readFileSync('validation/ci-runs.json'));
 assert.deepEqual(JSON.parse(q('#runs').textContent),trial);
 assert.equal(q('#goal').textContent,trial.goal);
 assert.equal(q('#answers .answer').textContent,trial.artifacts[0].body);
 assert.equal(d.querySelectorAll('mark').length,2);
 const counts=q('#counts').textContent;
 assert.match(counts,/48 completed.*31 completed/);
 for(const [i,pattern] of [[1,/19 pushes/],[2,/17 arrived/]]){
  q('[data-mode="'+i+'"]').click();
  assert.equal(q('#counts').textContent,counts);
  assert.match(q('#result').textContent,pattern);
 }
 q('#lang').click();
 assert.match(q('#result').textContent,/17건/);
 assert.match(q('#answers').textContent,/수집 시각/);
 let output;
 w.URL.createObjectURL=blob=>{output=blob;return 'blob:test'};
 w.HTMLAnchorElement.prototype.click=()=>{};
 q('#save').click();
 const report=await new Promise(resolve=>{
  const reader=new w.FileReader();
  reader.onload=()=>resolve(JSON.parse(reader.result));
  reader.readAsText(output);
 });
 assert.equal(report.case,'ci-runs');
 assert.equal(report.answers.Review.body,trial.artifacts[1].body);
});
