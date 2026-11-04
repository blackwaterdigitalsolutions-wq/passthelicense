// Production setup markup and selection logic; no browser dependencies.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(__dirname+'/../site/src/quiz.js','utf8');
for(const size of [6,10,20,25,30]){
  const ctx=vm.createContext({opts:{count:'all',mode:'practice'},GEN:Array.from({length:size},(_,id)=>({id})),
    fixedSec:'Annuities',lines:['Life'],lineCount:()=>size,title:'Annuities',esc:String,SEC:null});
  vm.runInContext(source.slice(source.indexOf('    function seg('),source.indexOf("    if(fixedSec){\n    h+='<p class=\"setup-summary\"")),ctx);
  for(const n of [10,25])assert.equal(ctx.h.includes('data-val="'+n+'"'),n<=size);
  assert.ok(ctx.h.includes('data-val="all" aria-pressed="true"'));
  vm.runInContext(source.slice(source.indexOf('  function selectSet('),source.indexOf('  function resumeScope(')),ctx);
  for(const count of ['10','25','all'])assert.equal(ctx.selectSet(ctx.GEN,[],'general',count).length,count==='all'?size:Math.min(+count,size));
}
console.log('Topic count fixtures passed: small pools, boundaries, default All and selected sizes.');
