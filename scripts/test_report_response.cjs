// Issue #353: exercise production report handlers with deferred responses.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync(__dirname+'/../site/src/quiz.js','utf8');
const start=src.indexOf('    function reportMail(){'),end=src.indexOf('    var api={',start);
const fields={};const r=k=>fields[k]||(fields[k]={value:'',textContent:'',hidden:false,disabled:false,scrollIntoView(){}});
const pending=[];let input;
const ctx=vm.createContext({reportReturn:null,reportID:'',reportSession:0,reportRevision:0,
 run:{qs:[{src:{id:'L-001'}},{src:{id:'L-002'}}]},document:{activeElement:{}},location:{pathname:'/test.html'},CONTACT:'test@example.com',FEEDBACK_ENDPOINT:'/api/feedback',
 r,$:()=>r('button'),focus(){},encodeURIComponent,root:{addEventListener(type,fn){if(type==='input')input=fn;}},
 postJSON:(url,payload)=>new Promise((resolve,reject)=>pending.push({payload,resolve,reject}))});
vm.runInContext(src.slice(start,end),ctx);
const draft=text=>{r('report-note').value=text;input({target:r('report-note')});};
const send=(id,text)=>{ctx.openReport(id);draft(text);ctx.sendReport();return pending.shift();};
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 for(const result of ['resolve','reject'])for(const nextID of ['L-001','L-002']){
  const req=send('L-001','First report');assert.equal(req.payload.question_id,'L-001');assert.equal(req.payload.note,'First report');
  r('report').hidden=true;ctx.openReport(nextID);draft('New draft');assert.equal(r('button').disabled,false);
  req[result](result==='reject'?'slow_down':undefined);await flush();
  assert.equal(r('report-status').textContent,'');assert.equal(r('report-note').value,'New draft');assert.equal(r('button').disabled,false);
 }
 // A response for A cannot enable B while B has its own request in flight.
 const a=send('L-001','Report A'),b=send('L-002','Report B');a.resolve();await flush();
 assert.equal(r('button').disabled,true);assert.equal(r('report-status').textContent,'Sending report...');
 b.resolve();await flush();assert.match(r('report-status').textContent,/received for question L-002/);assert.equal(r('button').disabled,false);
 // Editing during a request preserves a new draft, even if it is changed back to the submitted text.
 for(const result of ['resolve','reject']){
  const req=send('L-001','Original');draft('Edited');draft('Original');req[result]('slow_down');await flush();
  assert.equal(r('report-note').value,'Original');assert.equal(r('button').disabled,false);
 }
 const req=send('L-001','Unchanged');req.resolve();await flush();assert.equal(r('report-note').value,'');
 assert.match(r('report-status').textContent,/received for question L-001/);
 assert.equal(new URL(r('report-mail').href).searchParams.get('body'),'Question ID: L-001\nPage: /test.html\nReport: ');
 const closed=send('L-001','Closed');r('report').hidden=true;closed.reject('slow_down');await flush();
 ctx.openReport('L-002');assert.equal(r('button').disabled,false);assert.equal(r('report-status').textContent,'');
 console.log('Report response isolation, reopening, edited drafts, concurrency and retry checks passed.');
})().catch(e=>{console.error(e);process.exit(1);});
