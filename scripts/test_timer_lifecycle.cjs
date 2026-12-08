// Run production persistence and clock functions with a controlled wall clock.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const src=fs.readFileSync(__dirname+'/../site/src/quiz.js','utf8');
const block=(a,b)=>src.slice(src.indexOf(a),src.indexOf(b,src.indexOf(a)));
let now=1_000_000,stored=null,finished=false;const remembered=[];
const elements={};
const el=k=>elements[k]||(elements[k]={hidden:true,textContent:'',classList:{toggle(){},add(){}},setAttribute(){}});
const q={id:'L-001',c:['A','B','C','D'],a:0};
const ctx=vm.createContext({Date:{now:()=>now},JSON,Math,STATES:{},RUNKEY:'test',BYID:{'L-001':q},fixedSec:'',family:['Life','Health'],exam:'life-health',_resumeTried:{},GEN_IDX:null,genReady:()=>true,
 localStorage:{getItem:()=>stored,setItem:(k,v)=>{stored=v;},removeItem:()=>{stored=null;}},
 run:null,timer:null,opts:{state:''},r:el,$:()=>null,clearInterval(){},setInterval(){return 1;},say(){},view(){},render(){},quizToTop(){},
 fmt:s=>String(s),finish(){finished=true;ctx.run.done=true;},histKey:()=>'',historyScope:()=>null,
 resumeScope:()=>({scope:['Life','Health'],note:''}),
 root:{hasAttribute:()=>false},rememberExam(force){remembered.push(force);}});  // begin() saves a full test for Back to practice (#1430)
vm.runInContext(block('  function questionStamp(','  function showHomeContinue('),ctx);
vm.runInContext(block('    function elapsed(){','    var _resumeTried=')+block('    function begin(st){','    function showLeave(on){'),ctx);
const fresh=()=>({qs:[{src:q,order:[0,1,2,3],pick:0,flag:false}],i:0,mode:'exam',lim:600,el:0,scope:['Life','Health']});
ctx.begin(fresh());
assert.deepEqual(remembered,[true],'starting a full test saves it for Back to practice');
// Hidden but open: no rehydration, so wall time keeps counting.
now+=90_000;ctx.saveRun();now+=30_000;ctx.tick();
assert.equal(ctx.elapsed(),120_000);assert.equal(el('timer').textContent,'480 left');
// Save and leave snapshots elapsed time. Waiting beyond the original deadline does not expire it.
ctx.saveRun();const saved=JSON.parse(stored);now+=900_000;
assert.equal(ctx.loadRun().el,saved.el);ctx.begin(ctx.loadRun());
assert.equal(el('timer').textContent,'480 left');assert.equal(finished,false);
// Navigation, reload and closure rehydrate the saved snapshot through the same path.
for(const lifecycle of ['navigation','reload','tab closure','browser closure']){
 now+=10_000;ctx.saveRun();const before=JSON.parse(stored);ctx.run=null;now+=900_000;
 ctx.begin(ctx.loadRun());assert.equal(ctx.elapsed(),before.el,lifecycle);assert.equal(ctx.run.lim,600);
}
// An active test still expires; pausing does not grant a fresh time allowance.
now+=600_000;ctx.tick();assert.equal(finished,true);
assert.match(src,/clock keeps running while the test is open, including when you switch tabs/);
assert.match(src,/Save and leave pauses it/);
assert.match(src,/resume continues from the last saved time remaining/);
assert.doesNotMatch(src,/clock continues if you switch tabs or leave the page/);
console.log('Timer persistence, hidden-open clock, resume after deadline and active expiry passed.');
