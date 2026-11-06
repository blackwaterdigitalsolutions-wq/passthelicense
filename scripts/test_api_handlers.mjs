// Exercise the production feedback endpoint with a D1-shaped fake.
import assert from 'node:assert/strict';
import {onRequestPost} from '../functions/api/feedback.js';

const request=(body,origin='https://passthelicense.com',contentType='application/json')=>{
  const headers={Origin:origin,'CF-Connecting-IP':'203.0.113.10'};
  if (contentType!==null) headers['Content-Type']=contentType;
  return new Request('https://passthelicense.com/api/feedback',{
    method:'POST',headers,body:JSON.stringify(body)
  });
};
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
// Strict HTTPS check: reject plaintext http on production domains
assert.equal((await run({rating:'good'},database(),'http://passthelicense.com')).status,403);
assert.equal((await run({rating:'good'},database(),'http://www.passthelicense.com')).status,403);
assert.equal((await run({rating:'good'},database(),'http://preview.passthelicense.pages.dev')).status,403);
// Local development allows http
assert.equal((await run({rating:'good'},database(),'http://localhost')).status,200);
assert.equal((await run({rating:'good'},database(),'http://127.0.0.1')).status,200);
// Port check: reject origins with non-standard ports, allow explicit 443 or default
assert.equal((await run({rating:'good'},database(),'https://passthelicense.com:8443')).status,403);
assert.equal((await run({rating:'good'},database(),'https://passthelicense.com:443')).status,200);
// Pages deployment subdomains allow valid https
assert.equal((await run({rating:'good'},database(),'https://preview-123.passthelicense.pages.dev')).status,200);
assert.equal((await run({rating:'good'},database(),'https://attacker-passthelicense.pages.dev')).status,403);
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

// Content-Type validation checks
const noCtRes = await onRequestPost({request:request({rating:'good'},'https://passthelicense.com',null),env:{DB:database()}});
assert.equal(noCtRes.status,415);
assert.deepEqual(await noCtRes.json(),{ok:false,error:'unsupported_media_type'});

const wrongCtRes = await onRequestPost({request:request({rating:'good'},'https://passthelicense.com','text/plain'),env:{DB:database()}});
assert.equal(wrongCtRes.status,415);
assert.deepEqual(await wrongCtRes.json(),{ok:false,error:'unsupported_media_type'});

const formCtRes = await onRequestPost({request:request({rating:'good'},'https://passthelicense.com','application/x-www-form-urlencoded'),env:{DB:database()}});
assert.equal(formCtRes.status,415);
assert.deepEqual(await formCtRes.json(),{ok:false,error:'unsupported_media_type'});

const charsetCtRes = await onRequestPost({request:request({rating:'good'},'https://passthelicense.com','application/json; charset=utf-8'),env:{DB:database()}});
assert.equal(charsetCtRes.status,200);

// Payload size limit tests (MAX_BODY = 16384)
const bigPayload = {rating:'good',note:'A'.repeat(16385)};
const bigPayloadRes = await onRequestPost({request:request(bigPayload),env:{DB:database()}});
assert.equal(bigPayloadRes.status,413);
assert.deepEqual(await bigPayloadRes.json(),{ok:false,error:'payload_too_large'});

const headerOversizedReq = new Request('https://passthelicense.com/api/feedback',{
  method:'POST',
  headers:{
    Origin:'https://passthelicense.com',
    'CF-Connecting-IP':'203.0.113.10',
    'Content-Type':'application/json',
    'Content-Length':'20000'
  },
  body:JSON.stringify({rating:'good'})
});
const headerOversizedRes = await onRequestPost({request:headerOversizedReq,env:{DB:database()}});
assert.equal(headerOversizedRes.status,413);
assert.deepEqual(await headerOversizedRes.json(),{ok:false,error:'payload_too_large'});

console.log('Feedback API validation, origin, rate limit and D1 writes passed.');
