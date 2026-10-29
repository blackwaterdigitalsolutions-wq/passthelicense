// Exercise the production feedback endpoint with a D1-shaped fake.
import assert from 'node:assert/strict';
import {onRequestPost} from '../functions/api/feedback.js';

const request=(body,origin='https://passthelicense.com')=>new Request('https://passthelicense.com/api/feedback',{
  method:'POST',headers:{Origin:origin,'CF-Connecting-IP':'203.0.113.10'},body:JSON.stringify(body)
});
function database(count=0){
  const db={writes:[],queries:[]};
  db.prepare=sql=>({bind(...values){
    db.queries.push({sql,values});
    return {run:async()=>({}),first:async()=>({n:count}),sql,values};
  }});
  db.batch=async entries=>{db.writes=entries;return [];};
  return db;
}
const run=(body,db=database(),origin)=>onRequestPost({request:request(body,origin),env:{DB:db}});
let db=database(),res=await run({rating:'question report',question_id:'CA-025',note:'  Wrong explanation  ',page:'/states/california'},db);
assert.equal(res.status,200);
assert.equal(res.headers.get("Strict-Transport-Security"),"max-age=31536000; includeSubDomains; preload");
assert.equal(db.writes.length,2);
assert.match(db.writes[1].sql,/INSERT INTO feedback/);
assert.deepEqual(db.writes[1].values,['/states/california','question report',null,'Question ID: CA-025\nWrong explanation']);
assert.equal((await run({rating:'question report',question_id:'bad',note:'Problem'})).status,400);
assert.equal((await run({rating:'good'},database(),'https://evil.example')).status,403);
assert.equal((await run({rating:'good'},database(),'javascript://passthelicense.com')).status,403);
assert.equal((await run({rating:'good'},database(20))).status,429);
db=database();res=await run({rating:'good',score:83,page:'/'},db);
assert.equal(res.status,200);assert.deepEqual(db.writes[1].values,['/','good',83,'']);
// Sanitization of control characters and CRLF in page and null bytes in note
db=database();res=await run({rating:'good',page:'/states/ca\r\n[INJECTED]',note:'great\x00note'},db);
assert.equal(res.status,200);assert.deepEqual(db.writes[1].values,['/states/ca  [INJECTED]','good',null,'greatnote']);
const brokenDb={prepare(){throw new Error('Fatal DB crash');}};
res=await onRequestPost({request:request({rating:'good'}),env:{DB:brokenDb}});
assert.equal(res.status,500);
assert.deepEqual(await res.json(),{ok:false,error:'server_error'});
console.log('Feedback API validation, origin, rate limit and D1 writes passed.');
