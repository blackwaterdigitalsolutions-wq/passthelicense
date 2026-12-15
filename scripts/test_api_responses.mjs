// Exercise functions/api/responses.js (issue #1607) with a D1-shaped fake.
import assert from 'node:assert/strict';
import {onRequestPost} from '../functions/api/responses.js';

const ON={RESPONSES_ENABLED:'1'};
const A='0123456789abcdef0123456789abcdef';
const request=(body,origin='https://passthelicense.com',contentType='application/json')=>{
  const headers={Origin:origin,'CF-Connecting-IP':'203.0.113.10'};
  if (contentType!==null) headers['Content-Type']=contentType;
  return new Request('https://passthelicense.com/api/responses',{method:'POST',headers,body:typeof body==='string'?body:JSON.stringify(body)});
};
function database(count=0){
  const db={writes:[]};
  db.prepare=sql=>({bind(...values){return {run:async()=>({}),first:async()=>({n:count}),sql,values};}});
  db.batch=async entries=>{db.writes=entries;return [];};
  return db;
}
const good={attempt:A,exam:'RN',mode:'quiz',items:[{id:'RN-0201',p:1,m:1},{id:'RN-NGN-0003',p:3,m:5},{id:'RN-CS-012-4',p:0,m:2}]};
const run=(body,env={...ON,DB:database()},origin)=>onRequestPost({request:request(body,origin),env});

// Off by default: nothing is read or written until RESPONSES_ENABLED is "1".
let db=database();
let res=await onRequestPost({request:request(good),env:{DB:db}});
assert.equal(res.status,503);assert.deepEqual(await res.json(),{ok:false,error:'collection_off'});
assert.equal(db.writes.length,0);
res=await onRequestPost({request:request(good),env:{RESPONSES_ENABLED:'true',DB:db}});
assert.equal(res.status,503);
assert.equal((await onRequestPost({request:request(good),env:{...ON}})).status,503);

// A good attempt: one hits row, then one INSERT OR IGNORE per item, with only these six values.
db=database();res=await run(good,{...ON,DB:db});
assert.equal(res.status,200);assert.deepEqual(await res.json(),{ok:true,saved:3});
assert.equal(res.headers.get('Cache-Control'),'no-store');
assert.equal(db.writes.length,4);
assert.match(db.writes[0].sql,/INSERT INTO hits/);assert.deepEqual(db.writes[0].values.length,2);
for (const w of db.writes.slice(1)) assert.match(w.sql,/^INSERT OR IGNORE INTO item_responses \(attempt_id, exam, mode, item_id, points, max_points\)/);
assert.deepEqual(db.writes.map(w=>w.values).slice(1),[[A,'RN','quiz','RN-0201',1,1],[A,'RN','quiz','RN-NGN-0003',3,5],[A,'RN','quiz','RN-CS-012-4',0,2]]);
const all=JSON.stringify(db.writes.map(w=>w.values));
assert.ok(!all.includes('203.0.113.10'),'the IP address is never written');

// PN and the practice exam modes.
for (const mode of ['sim85','sim150','cases']) assert.equal((await run({...good,exam:'PN',mode,items:[{id:'PN-0101',p:0,m:1}]})).status,200);

// Anything off refuses the whole attempt and writes nothing.
const bad=[
  {...good,attempt:'abc'},{...good,attempt:A.toUpperCase()},{...good,exam:'LPN'},{...good,mode:'sim'},
  {...good,items:[]},{...good,items:'x'},{...good,items:[{id:'PN-0101',p:0,m:1}]},
  {...good,items:[{id:'RN-0201',p:2,m:1}]},{...good,items:[{id:'RN-0201',p:-1,m:1}]},{...good,items:[{id:'RN-0201',p:0,m:0}]},
  {...good,items:[{id:'RN-0201',p:0.5,m:1}]},{...good,items:[{id:'RN-0201',p:'1',m:1}]},{...good,items:[{id:'RN-0201',p:1,m:51}]},
  {...good,items:[{id:'RN-0201',p:1,m:1},{id:'RN-0201',p:1,m:1}]},{...good,items:[{id:'RN-201',p:1,m:1}]},
  {...good,items:[{id:"RN-0201'; DROP TABLE x",p:1,m:1}]},
  {...good,items:Array.from({length:161},(_,i)=>({id:'RN-'+String(i+1).padStart(4,'0'),p:1,m:1}))},
  null,[],'text',
];
for (const b of bad){db=database();res=await run(b,{...ON,DB:db});assert.equal(res.status,400,JSON.stringify(b).slice(0,80));assert.equal(db.writes.length,0);}
assert.equal((await run('{not json')).status,400);
// 160 items is fine (a 150-item exam fits).
assert.equal((await run({...good,items:Array.from({length:160},(_,i)=>({id:'RN-'+String(i+1).padStart(4,'0'),p:1,m:1}))})).status,200);

// Origin, content type, size, rate limit, database errors.
assert.equal((await run(good,undefined,'https://evil.example')).status,403);
assert.equal((await run(good,undefined,'http://passthelicense.com')).status,403);
assert.equal((await run(good,undefined,'https://preview-1.passthelicense.pages.dev')).status,200);
assert.equal((await onRequestPost({request:request(good,'https://passthelicense.com','text/plain'),env:{...ON,DB:database()}})).status,415);
assert.equal((await run({...good,pad:'x'.repeat(17000)})).status,413);
assert.equal((await run(good,{...ON,DB:database(30)})).status,429);
res=await run(good,{...ON,DB:{prepare(){throw new Error('D1_ERROR: no such table: hits');}}});
assert.equal(res.status,503);assert.deepEqual(await res.json(),{ok:false,error:'db_not_ready'});
res=await run(good,{...ON,DB:{prepare(){throw new Error('boom');}}});
assert.equal(res.status,500);
console.log('responses endpoint checks passed');
