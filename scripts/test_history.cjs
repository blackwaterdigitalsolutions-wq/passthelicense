// Run with: node scripts/test_history.cjs (Node's built-in modules only).
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../site/src/quiz.js'), 'utf8');
// Exercise the production helpers without exporting a test API to the browser.
const helpers = source.slice(source.indexOf('  var HKEY='), source.indexOf('  function loadMissed'));
const storage = new Map();
const ctx = vm.createContext({
  localStorage: {
    getItem: key => storage.get(key) || null,
    setItem: (key, value) => storage.set(key, value),
    removeItem: key => storage.delete(key)
  },
  STATES: {TX: 'Texas', NY: 'New York'},
  esc: value => String(value).replace(/[&<>"]/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]))
});
vm.runInContext(helpers, ctx);
const copy = x => JSON.parse(JSON.stringify(x));
const qs = (line, n, st = '') => Array.from({length:n}, (_, i) => ({id:line+i, line:st?'State Law':line, st}));
function attempt({exam='life-health', lines=['Life','Health'], state='', size=50, limit=3600, pct=80} = {}) {
  const nstate = state ? 12 : 0;
  const ng = size - nstate;
  const pool = lines.length===1 ? qs(lines[0],ng) : qs(lines[0],Math.ceil(ng/2)).concat(qs(lines[1],Math.floor(ng/2)));
  return Object.assign(copy(ctx.historyScope(pool.concat(qs('',nstate,state)),exam,lines,limit)), {d:'2026-10-20',pct});
}
const series7=attempt({exam:'series-7',lines:['Series 7'],size:125,limit:13500});
assert.ok(ctx.histKey(series7));
assert.notEqual(ctx.histKey(series7),ctx.histKey(attempt({exam:'series-6',lines:['Series 6'],size:50,limit:5400})));
ctx.saveHist([series7]);
assert.ok(ctx.histHTML('series-7').includes('Series 7'));
const combined = attempt();
const sie = attempt({exam:'sie',lines:['SIE'],size:75,limit:6300});
const series6 = attempt({exam:'series-6',lines:['Series 6'],size:50,limit:5400});
assert.ok(ctx.histKey(sie));
assert.notEqual(ctx.histKey(sie),ctx.histKey(series6));
assert.notEqual(ctx.histKey(sie),ctx.histKey(combined));
ctx.saveHist([combined,series6,sie]);
assert.ok(ctx.histHTML('sie').includes('SIE'));
assert.ok(!ctx.histHTML('sie').includes('Series 6'));
assert.ok(ctx.histKey(combined));
assert.equal(ctx.histKey(combined),ctx.histKey(attempt({pct:95})), 'different scores can compare');
const reordered = copy(combined);
reordered.lines.reverse();reordered.mix.reverse();
assert.equal(ctx.histKey(combined),ctx.histKey(reordered), 'field ordering is not a scope difference');
const incompatible = [
  attempt({lines:['Life']}),attempt({lines:['Health']}),attempt({state:'TX'}),
  attempt({size:100}),attempt({limit:0}),attempt({limit:4500}),
  attempt({exam:'property-casualty',lines:['Property','Casualty']})
];
for (const row of incompatible) assert.notEqual(ctx.histKey(combined),ctx.histKey(row));
const tx = attempt({state:'TX'});
assert.notEqual(ctx.histKey(tx),ctx.histKey(attempt({state:'NY'})), 'different states never compare');
const differentMix = copy(tx);differentMix.mix[0][1]--;differentMix.mix[1][1]++;
assert.notEqual(ctx.histKey(tx),ctx.histKey(differentMix), 'actual per-line mix must match');
const stateOnly = Object.assign(copy(ctx.historyScope(qs('',50,'TX'),'life-health',['Life','Health'],3600)),{d:'2026-10-20',pct:90});
assert.equal(stateOnly.content,'state');
assert.notEqual(ctx.histKey(tx),ctx.histKey(stateOnly));
for(const lines of [['Property'],['Casualty'],['Property','Casualty']]){
  const row=attempt({exam:'property-casualty',lines});
  assert.ok(ctx.histKey(row));
  assert.ok(ctx.histScopeLabel(row).includes(lines.length===1?lines[0]+' only':'Property + Casualty'));
}
const legacy={d:'2026-10-19',exam:'life-health',st:'TX',pct:100,n:100};
assert.equal(ctx.histKey(legacy),'');
for(const bad of [
  {...combined,lines:[]},{...combined,lines:['Life','Life']},{...combined,lines:['Property']},
  {...combined,n:100},{...combined,timed:false},{...combined,limit:-1},
  {...combined,mix:[['general:Life',50],['general:Life',1]]},
  {...combined,mix:[['unknown',50]]},{...combined,content:'state'}
]) assert.equal(ctx.histKey(bad),'','malformed scope is excluded');
ctx.saveHist([legacy,attempt({pct:60}),...incompatible,combined]);
let html=ctx.histHTML('life-health');
assert.ok(html.includes('Average 70% across 2 matching attempts'), 'incompatible and legacy rows do not affect the average');
assert.ok(!html.includes('full exam'));
assert.ok(!html.includes('80% or better'));
ctx.saveHist([attempt({lines:['Life']}),attempt({lines:['Health']})]);
html=ctx.histHTML('life-health');
assert.ok(html.includes('Life only') && html.includes('Health only'));
ctx.saveHist([combined,legacy]);
html=ctx.histHTML('life-health');
assert.ok(html.includes('Older/unspecified attempt'));
assert.ok(html.includes('Texas (recorded state)'));
assert.ok(html.includes('Lines, content mix and timing not recorded'));
assert.ok(!html.includes('Average '), 'unspecified latest attempt does not pick a misleading comparison group');
const unspecified={...legacy,st:'',n:undefined};
ctx.saveHist([unspecified]);
assert.ok(ctx.histHTML('life-health').includes('Question count not recorded'));
assert.ok(!ctx.histHTML('life-health').includes('General only'), 'legacy missing state is not invented as general scope');
ctx.saveHist([{...legacy,d:'<img src=x onerror=alert(1)>'}]);
assert.ok(!ctx.histHTML('life-health').includes('<img'), 'stored text is escaped');
ctx.saveHist(Array.from({length:30},(_,i)=>({...combined,pct:i})));
assert.equal(ctx.loadHist().length,20);
assert.equal(ctx.loadHist()[0].pct,10);
assert.equal(ctx.histFor('life-health').length,5);
assert.equal(ctx.histFor('property-casualty').length,0);
assert.ok(ctx.clearHist('life-health'));
assert.equal(ctx.histHTML('life-health'),'');
assert.equal(storage.has('ptl-history'),false);
const pc=attempt({exam:'property-casualty',lines:['Property','Casualty']});
const manyLife=Array.from({length:8},(_,i)=>({...combined,pct:i}));
ctx.saveHist([pc,...manyLife,legacy]);
assert.ok(ctx.histHTML('life-health').includes('Clear Life and Health history'));
assert.ok(ctx.histHTML('property-casualty').includes('Clear Property and Casualty history'));
assert.ok(ctx.clearHist('life-health'));
assert.deepEqual(copy(ctx.loadHist()),[pc], 'clear all family scores, including older and legacy attempts, preserving the other family');
assert.equal(ctx.histHTML('life-health'),'');
assert.ok(ctx.histHTML('property-casualty'));
ctx.saveHist([pc,legacy,combined]);
assert.ok(ctx.clearHist('property-casualty'));
assert.deepEqual(copy(ctx.loadHist()),[legacy,combined], 'reverse direction preserves Life and Health');
assert.equal(ctx.clearHist(),false,'missing family cannot clear everything');
assert.equal(ctx.clearHist('unknown'),false);
const before=storage.get('ptl-history'),setItem=ctx.localStorage.setItem;
ctx.localStorage.setItem=()=>{throw Error('denied');};
assert.equal(ctx.clearHist('property-casualty'),false,'failed partial write is reported');
assert.equal(storage.get('ptl-history'),before,'failed write preserves history');
ctx.localStorage.setItem=setItem;
storage.set('ptl-history','not JSON');
assert.equal(ctx.loadHist().length,0);
storage.set('ptl-history',JSON.stringify([null,7,{},combined]));
assert.equal(ctx.loadHist().length,1);
ctx.localStorage.removeItem=()=>{throw Error('denied');};
assert.equal(ctx.clearHist('life-health'),false, 'failed clearing is not reported as successful');
ctx.localStorage.removeItem=key=>storage.delete(key);
const oldNarrowState=attempt({lines:['Life'],state:'NY'});delete oldNarrowState.selection;
assert.equal(ctx.histKey(oldNarrowState),'','pre-fix narrow state history is not compared');
// Use the real saved-run readers/writers too: a refresh must not replace scope
// with whatever default buttons happen to be selected when the page remounts.
vm.runInContext(source.slice(source.indexOf('  function questionStamp('),source.indexOf('  function showHomeContinue(')),ctx);
vm.runInContext(source.slice(source.indexOf('    function saveRun(){'),source.indexOf('    function idState(')),ctx);
vm.runInContext(source.slice(source.indexOf('  /* applicability:start */'),source.indexOf('  /* applicability:end */')),ctx);
ctx.family=['Life','Health'];
vm.runInContext(source.slice(source.indexOf('    function idState('),source.indexOf('    var _resumeTried=')),ctx);
const pool=qs('Life',5).map(q=>({...q,c:['A','B','C','D'],a:0}));
ctx.BYID=Object.fromEntries(pool.map(q=>[q.id,q]));
ctx.exam='life-health';ctx.RUNKEY='ptl-run:/life-health-practice-test';
ctx.opts={state:'NY'};ctx.elapsed=()=>1000;ctx._resumeTried={};ctx.fixedSec=null;ctx.GEN_IDX=null;ctx.genReady=()=>true;ctx.stateLoaded=()=>true;
ctx.r=name=>({hidden:true,textContent:''});
ctx.run={done:false,mode:'exam',i:0,lim:360,savedState:'NY',history:copy(ctx.historyScope(pool,'life-health',['Life'],360)),
  qs:pool.map(q=>({src:q,order:[0,1,2,3],pick:0,flag:false}))};
ctx.saveRun();
let resumed=ctx.loadRun();
assert.equal(ctx.histKey(resumed.history),ctx.histKey(ctx.run.history),'saved/resumed scope survives setup defaults');
assert.deepEqual(copy(resumed.history.lines),['Life']);
let saved=JSON.parse(storage.get(ctx.RUNKEY));
delete saved.history;
storage.set(ctx.RUNKEY,JSON.stringify(saved));
assert.equal(ctx.loadRun().history,null,'old saved tests remain resumable with unspecified scope');
saved.history={...copy(ctx.run.history),limit:720};
storage.set(ctx.RUNKEY,JSON.stringify(saved));
assert.equal(ctx.loadRun().history,null,'mismatched saved metadata does not enter comparisons');
console.log('History fixtures passed: scope groups, legacy/invalid records, neutral reporting, escaping, 20-entry bound, clearing and new/legacy resume.');

