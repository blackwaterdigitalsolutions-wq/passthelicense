// Pure production selection/resume helpers, including future P&C state coverage.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(require('node:path').join(__dirname,'../site/src/quiz.js'),'utf8');
const ctx=vm.createContext({STATE_SHARE:0.25});
vm.runInContext(source.slice(source.indexOf('  /* applicability:start */'),source.indexOf('  /* applicability:end */')),ctx);
const copy=x=>JSON.parse(JSON.stringify(x));
for(const family of [['Life','Health'],['Property','Casualty']]){
  const [a,b]=family,g=[{line:a},{line:b}],state=lines=>({st:'CA',lines});
  const sa=state([a]),sb=state([b]),shared=state(family),unknown=state([]),old={st:'CA'};
  const eligible=(items,scope)=>items.filter(q=>ctx.appliesTo(q,scope,family));
  assert.deepEqual(eligible(g,[a]),[g[0]]);
  assert.deepEqual(eligible([sa,sb,shared,unknown,old],[a]),[sa,shared]);
  assert.deepEqual(eligible([sa,sb,shared,unknown,old],[b]),[sb,shared]);
  assert.equal(eligible([sa,sb,shared,unknown,old],family).length,5);
  assert.equal(ctx.selectSet([g[0]],[sa,shared],'mix','10').length,3,'Short pool never broadens');
  assert.equal(ctx.selectSet(g,[],'state','10').length,0);
  assert.equal(ctx.selectSet(g,[],'mix','10').length,2);
  assert.equal(ctx.selectSet(g,[shared],'mix','all').length,3);
  assert.equal(ctx.selectSet(Array(20).fill(g[0]),Array(20).fill(sa),'mix','10').filter(q=>q.st).length,3);
  const thinGeneral=Array.from({length:17},(_,i)=>({id:'g'+i}));
  const thinState=Array.from({length:2},(_,i)=>({id:'s'+i,st:'CA'}));
  for(const requested of ['10','25','50','100','all']){
    const set=ctx.selectSet(thinGeneral,thinState,'mix',requested);
    const expected=requested==='10'?10:19;
    assert.equal(set.length,expected,'Available total for '+requested);
    assert.equal(set.filter(q=>q.st).length,requested==='10'?2:2,'Actual state share for '+requested);
    assert.equal(ctx.selectSet(thinGeneral,thinState,'state',requested).length,2);
    assert.equal(ctx.selectSet(thinGeneral,thinState,'general',requested).length,Math.min(+requested||Infinity,17));
  }
  assert.equal(ctx.selectSet([],thinState,'mix','25').length,2,'Empty general pool uses only eligible state law');
  assert.equal(ctx.selectSet(thinGeneral,[],'state','100').length,0,'Empty state-only set cannot start');
  const d={scope:[a]},valid=ctx.resumeScope(d,[g[0],sa,shared],family);
  assert.deepEqual(copy(valid),{scope:[a],note:''});
  assert.deepEqual(copy(ctx.resumeScope(d,[sb],family).scope),family,'Changed applicability preserves original set with broader disclosure');
  assert.match(ctx.resumeScope({},[unknown],family).note,/Original saved set/);
  assert.deepEqual(copy(ctx.resumeScope({history:{lines:[a]}},[g[0]],family).scope),[a]);
}
console.log('Applicability selection, shared/unknown, shortage and resume fixtures passed.');
