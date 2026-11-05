const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(require('node:path').join(__dirname,'../site/src/quiz.js'),'utf8');
const ctx=vm.createContext({});
vm.runInContext(source.slice(source.indexOf('  /* securities:start */'),source.indexOf('  /* securities:end */')),ctx);
const spec={questions:50,functions:{F1:{count:12},F2:{count:8},F3:{count:25},F4:{count:5}}};
const pool=[];
for(const sec of Object.keys(spec.functions))for(let n=0;n<spec.functions[sec].count+3;n++)pool.push({id:sec+'-'+n,sec});
let set=ctx.securitiesSet(pool,spec);
assert.equal(set.length,50);assert.equal(new Set(set.map(q=>q.id)).size,50);assert.ok(ctx.securitiesFull(set,spec));
assert.deepEqual(Object.fromEntries(Object.keys(spec.functions).map(sec=>[sec,set.filter(q=>q.sec===sec).length])),{F1:12,F2:8,F3:25,F4:5});
assert.equal(ctx.securitiesSet(pool.filter(q=>q.sec!=='F4'),spec).length,0,'Never borrow from another function');
assert.equal(ctx.securitiesSet([],spec).length,0);
assert.equal(ctx.securitiesFull(set.slice(1),spec),false);
assert.equal(ctx.securitiesFull(set.slice(0,49).concat({id:'extra',sec:'F1'}),spec),false);
console.log('Series 6 weighted selection and insufficient-bank fixtures passed.');


const sie={questions:75,functions:{'1':{count:12},'2':{count:33},'3':{count:23},'4':{count:7}}};
const siePool=[];
for(const sec of Object.keys(sie.functions))for(let n=0;n<sie.functions[sec].count+2;n++)siePool.push({id:'SIE-'+sec+'-'+n,sec});
for(let i=0;i<20;i++){
 const selected=ctx.securitiesSet(siePool,sie);
 assert.equal(selected.length,75);assert.equal(new Set(selected.map(q=>q.id)).size,75);
 assert.ok(ctx.securitiesFull(selected,sie));
 assert.deepEqual(Object.fromEntries(Object.keys(sie.functions).map(sec=>[sec,selected.filter(q=>q.sec===sec).length])),{'1':12,'2':33,'3':23,'4':7});
}
assert.equal(ctx.securitiesSet(siePool.filter(q=>q.sec!=='4'),sie).length,0);
console.log('SIE numeric section allocation, uniqueness and thin-pool fixtures passed.');

const s7=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'../site/content/exams.json'),'utf8')).securities_defs.find(d=>d.prefix==='S7');
const s7Pool=[];
for(const sec of Object.keys(s7.functions))for(let n=0;n<s7.functions[sec].count+2;n++)s7Pool.push({id:'S7-'+sec+'-'+n,sec});
for(let i=0;i<20;i++){
 const selected=ctx.securitiesSet(s7Pool,s7);
 assert.equal(selected.length,125);assert.equal(new Set(selected.map(q=>q.id)).size,125);
 assert.ok(ctx.securitiesFull(selected,s7));
 assert.deepEqual(Object.fromEntries(Object.keys(s7.functions).map(sec=>[sec,selected.filter(q=>q.sec===sec).length])),{F1:9,F2:11,F3:91,F4:14});
}
assert.equal(ctx.securitiesSet(s7Pool.filter(q=>q.sec!=='F4'),s7).length,0);
console.log('Series 7: exact 9/11/91/14 weights, uniqueness and thin-pool rejection passed.');

const nasaa=JSON.parse(fs.readFileSync(require('node:path').join(__dirname,'../site/content/exams.json'),'utf8')).securities_defs.filter(d=>d.shared_bank);
const expected={S63:[3,3,7,8,5,7,12,15],S65:[20,32,39,39],S66:[8,17,30,45]};
for(const spec of nasaa){
 assert.deepEqual(Object.values(spec.functions).map(f=>f.count),expected[spec.prefix]);
 const pool=[];
 for(const sec of Object.keys(spec.functions))for(let n=0;n<spec.functions[sec].count+2;n++)pool.push({id:spec.prefix+'-'+sec+'-'+n,sec});
 for(let i=0;i<20;i++){
  const selected=ctx.securitiesSet(pool,spec);
  assert.equal(selected.length,spec.questions);assert.equal(new Set(selected.map(q=>q.id)).size,spec.questions);
  assert.ok(ctx.securitiesFull(selected,spec));
  assert.deepEqual(Object.keys(spec.functions).map(sec=>selected.filter(q=>q.sec===sec).length),expected[spec.prefix]);
  assert.equal(ctx.securitiesPassing(spec.passing_count-1,selected,spec),false);
  assert.equal(ctx.securitiesPassing(spec.passing_count,selected,spec),true);
  assert.equal(ctx.securitiesPassing(spec.passing_count+1,selected,spec),true);
  assert.equal(ctx.securitiesPassing(10,selected.slice(0,10),spec),null,'Short sets have no full-exam passing verdict');
 }
 assert.equal(ctx.securitiesSet(pool.filter(q=>q.sec!=='IV'),spec).length,0);
}
console.log('NASAA: three exact allocations, unique draws, thin pools and raw passing-count boundaries passed.');
