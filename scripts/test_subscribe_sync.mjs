// Run with: node scripts/test_subscribe_sync.mjs (issue #352). Fake D1 and mocked Buttondown, no network.
import assert from 'node:assert/strict';
import { onRequestPost, syncToButtondown } from '../functions/api/subscribe.js';

function fakeDB() {
  const db = { subs: new Map(), hits: [] , updates: [], inserts: [] };
  db.prepare = sql => ({
    bind(...a) { return { sql, a, run: async () => run(sql, a), first: async () => ({ n: 0 }) }; },
  });
  const run = (sql, a) => {
    if (/^UPDATE subscribers/.test(sql)) db.updates.push({ status: a[0], error: a[1], email: a[3] });
    return {};
  };
  db.batch = async entries => {
    entries.forEach(e => { if (/^INSERT INTO subscribers/.test(e.sql)) db.inserts.push(e.a); });
    return [];
  };
  return db;
}
const req = (body = { email: 'A@Example.com', page: '/' }, contentType = 'application/json') => {
  const headers = { 'CF-Connecting-IP': '203.0.113.9', Origin: 'https://passthelicense.com' };
  if (contentType !== null) headers['Content-Type'] = contentType;
  return new Request('https://passthelicense.com/api/subscribe', {
    method: 'POST', headers, body: JSON.stringify(body),
  });
};
const realFetch = globalThis.fetch, realTimeout = globalThis.setTimeout;
globalThis.setTimeout = (fn) => realTimeout(fn, 0);
let calls;
const mock = (...seq) => { calls = 0; globalThis.fetch = async () => { const r = seq[Math.min(calls++, seq.length - 1)]; if (r instanceof Error) throw r; return new Response(r.body || '', { status: r.status }); }; };
const cases = [
  ['201 created', [{ status: 201 }], 'synced', null, 1],
  ['duplicate 400', [{ status: 400, body: '{"detail":"already subscribed"}' }], 'synced', null, 1],
  ['401 bad key', [{ status: 401 }], 'failed', 'http_401', 1],
  ['429 then 201', [{ status: 429 }, { status: 201 }], 'synced', null, 2],
  ['429 twice', [{ status: 429 }], 'pending', 'http_429', 2],
  ['500 twice', [{ status: 500 }], 'pending', 'http_500', 2],
  ['timeout', [Object.assign(new Error('t'), { name: 'TimeoutError' })], 'pending', 'timeout', 2],
];
for (const [name, seq, status, error, n] of cases) {
  mock(...seq);
  const db = fakeDB();
  const res = await onRequestPost({ request: req(), env: { DB: db, BUTTONDOWN_API_KEY: 'k' } });
  assert.equal(res.status, 200, name + ': signup always succeeds');
  assert.equal(res.headers.get("Strict-Transport-Security"), "max-age=31536000; includeSubDomains; preload", name);
  const body = await res.json();
  assert.equal(body.ok, true, name);
  assert.equal(body.sync, status === 'synced' ? 'confirm' : 'saved', name);
  assert.deepEqual(db.updates, [{ status, error, email: 'a@example.com' }], name);
  assert.equal(calls, n, name + ' attempts');
}
// no key: recorded as pending, no provider call
mock({ status: 201 });
assert.deepEqual(await syncToButtondown({}, req(), 'a@example.com'), { status: 'pending', error: 'no_api_key' });
assert.equal(calls, 0);
// missing sync columns must not break the signup
mock({ status: 201 });
const db = fakeDB(); const orig = db.prepare;
db.prepare = sql => /^UPDATE/.test(sql) ? { bind: () => ({ run: async () => { throw new Error('no such column: sync_status'); } }) } : orig(sql);
assert.equal((await onRequestPost({ request: req(), env: { DB: db, BUTTONDOWN_API_KEY: 'k' } })).status, 200);

// Page sanitization test
mock({ status: 201 });
const sanitizeDb = fakeDB();
const sanitizeReq = req({ email: 'clean@example.com', page: '/guides/sie\r\n[INJECTED]' });
assert.equal((await onRequestPost({ request: sanitizeReq, env: { DB: sanitizeDb, BUTTONDOWN_API_KEY: 'k' } })).status, 200);
assert.deepEqual(sanitizeDb.inserts[0], ['clean@example.com', '/guides/sie  [INJECTED]']);

// Test unhandled main database error returning 500 server_error
const brokenDb = { prepare() { throw new Error('Fatal DB failure'); } };
const errRes = await onRequestPost({ request: req(), env: { DB: brokenDb } });
assert.equal(errRes.status, 500);
assert.deepEqual(await errRes.json(), { ok: false, error: 'server_error' });

// Content-Type validation checks
const noCtRes = await onRequestPost({ request: req({ email: 'a@example.com' }, null), env: { DB: fakeDB() } });
assert.equal(noCtRes.status, 415);
assert.deepEqual(await noCtRes.json(), { ok: false, error: 'unsupported_media_type' });

const wrongCtRes = await onRequestPost({ request: req({ email: 'a@example.com' }, 'text/plain'), env: { DB: fakeDB() } });
assert.equal(wrongCtRes.status, 415);
assert.deepEqual(await wrongCtRes.json(), { ok: false, error: 'unsupported_media_type' });

const formCtRes = await onRequestPost({ request: req({ email: 'a@example.com' }, 'application/x-www-form-urlencoded'), env: { DB: fakeDB() } });
assert.equal(formCtRes.status, 415);
assert.deepEqual(await formCtRes.json(), { ok: false, error: 'unsupported_media_type' });

mock({ status: 201 });
const charsetCtRes = await onRequestPost({ request: req({ email: 'a@example.com' }, 'application/json; charset=utf-8'), env: { DB: fakeDB(), BUTTONDOWN_API_KEY: 'k' } });
assert.equal(charsetCtRes.status, 200);

// Security test: email addresses containing null bytes or control characters must be rejected
for (const badEmail of ['user\x00@example.com', 'user\x1b@example.com', 'user\x07@example.com', 'user\x7f@example.com', 'user@ex\x00ample.com']) {
  const badRes = await onRequestPost({ request: req({ email: badEmail }), env: { DB: fakeDB(), BUTTONDOWN_API_KEY: 'k' } });
  assert.equal(badRes.status, 400, `email with control char ${JSON.stringify(badEmail)} must return 400`);
  assert.deepEqual(await badRes.json(), { ok: false, error: 'invalid_email' });
}

// Payload size limit tests (MAX_BODY = 16384)
const bigSubscribePayload = { email: 'valid@example.com', page: 'A'.repeat(16385) };
const bigSubscribeRes = await onRequestPost({ request: req(bigSubscribePayload), env: { DB: fakeDB(), BUTTONDOWN_API_KEY: 'k' } });
assert.equal(bigSubscribeRes.status, 413);
assert.deepEqual(await bigSubscribeRes.json(), { ok: false, error: 'payload_too_large' });

const headerOversizedSubscribeReq = new Request('https://passthelicense.com/api/subscribe', {
  method: 'POST',
  headers: {
    Origin: 'https://passthelicense.com',
    'CF-Connecting-IP': '203.0.113.9',
    'Content-Type': 'application/json',
    'Content-Length': '20000'
  },
  body: JSON.stringify({ email: 'valid@example.com' })
});
const headerOversizedSubscribeRes = await onRequestPost({ request: headerOversizedSubscribeReq, env: { DB: fakeDB(), BUTTONDOWN_API_KEY: 'k' } });
assert.equal(headerOversizedSubscribeRes.status, 413);
assert.deepEqual(await headerOversizedSubscribeRes.json(), { ok: false, error: 'payload_too_large' });

globalThis.fetch = realFetch; globalThis.setTimeout = realTimeout;
console.log('subscribe sync tests passed');
