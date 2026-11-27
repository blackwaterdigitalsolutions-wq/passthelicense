// Study plan in the progress save/load file (issue #856). Build first and serve site/dist on 127.0.0.1:8765, then run with Playwright installed.
// Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
assert.ok(['localhost', '127.0.0.1'].includes(new URL(origin).hostname), 'Run only against a local build.');
const pad = n => (n < 10 ? '0' : '') + n;
const ymd = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
const inDays = n => { const d = new Date(); return ymd(new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)); };
const mk = (o = {}) => Object.assign({v: 1, exam: 'sie', date: inDays(20), start: inDays(-2), days: 7, miss: {'1': 3, 'life-policy-types': 2}, done: {[inDays(-2)]: 1, [inDays(-1)]: 1}}, o);

(async () => {
  const browser = await chromium.launch({executablePath: process.env.PTL_TEST_BROWSER_PATH || chromium.executablePath(), headless: true, args: ['--no-sandbox', '--disable-gpu', '--no-zygote', '--single-process']});
  const errors = [];
  // One page, storage cleared between "devices" (single-process Chromium cannot open many contexts).
  const ctx = await browser.newContext({acceptDownloads: true});
  const pg = await ctx.newPage();
  pg.on('pageerror', e => errors.push(e.message));
  await pg.route('**/*', r => r.request().url().startsWith(origin) ? r.continue() : r.abort());
  const open = async () => {
    await pg.goto(origin + '/progress.html');
    await pg.evaluate(() => localStorage.clear());
    await pg.reload();
    await pg.locator('[data-pt-save]').waitFor();
    return pg;
  };
  const stored = pg => pg.evaluate(() => JSON.parse(localStorage.getItem('ptl-plan') || 'null'));
  const setPlan = (pg, v) => pg.evaluate(x => localStorage.setItem('ptl-plan', typeof x === 'string' ? x : JSON.stringify(x)), v);
  const load = async (pg, file) => {
    await pg.setInputFiles('[data-pt-file]', {name: 'p.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(file))});
    await pg.waitForFunction(() => document.querySelector('[data-pt-status]').textContent.length > 0 && document.querySelector('[data-pt-file]').value === '');
    return pg.locator('[data-pt-status]').innerText();
  };
  const fileWith = plan => ({format: 'passthelicense-progress', v: 1, saved: new Date().toISOString(), missed: [], history: [], runs: {}, feedback: false, fc: {}, plan});

  // Save: a plan alone is enough to save, and the file carries the plan and nothing personal.
  const a = await open();
  assert.match(await a.locator('[data-pt-count]').innerText(), /Nothing is saved/);
  await a.click('[data-pt-save]');
  assert.match(await a.locator('[data-pt-status]').innerText(), /Nothing to save yet/);
  const plan = mk();
  await setPlan(a, plan);
  await a.reload();
  assert.match(await a.locator('[data-pt-count]').innerText(), /a study plan/);
  const [dl] = await Promise.all([a.waitForEvent('download'), a.click('[data-pt-save]')]);
  const saved = JSON.parse(require('node:fs').readFileSync(await dl.path(), 'utf8'));
  assert.deepEqual(saved.plan, plan);

  // Load on a fresh device.
  const b = await open();
  let msg = await load(b, saved);
  assert.match(msg, /Loaded\. Added .*1 study plan/);
  assert.deepEqual(await stored(b), plan);
  assert.match(await b.locator('[data-pt-count]').innerText(), /a study plan/);

  // Loading the same file again changes nothing.
  msg = await load(b, saved);
  assert.match(msg, /already had everything/);
  assert.deepEqual(await stored(b), plan);

  // The same plan on both devices: ticked days are combined.
  await setPlan(b, mk({done: {[inDays(0)]: 1}}));
  msg = await load(b, fileWith(mk({done: {[inDays(-1)]: 1}})));
  assert.match(msg, /1 study plan/);
  assert.deepEqual(Object.keys((await stored(b)).done).sort(), [inDays(-1), inDays(0)].sort());

  // A plan built later replaces an older one; a plan built earlier does not replace a newer one.
  await setPlan(b, mk({start: inDays(-5), exam: 'series-7'}));
  msg = await load(b, fileWith(mk({start: inDays(-1)})));
  assert.match(msg, /1 study plan/);
  assert.equal((await stored(b)).exam, 'sie');
  await setPlan(b, mk({start: inDays(0), exam: 'series-7'}));
  msg = await load(b, fileWith(mk({start: inDays(-3)})));
  assert.match(msg, /not loaded: this device already has a newer one/);
  assert.equal((await stored(b)).exam, 'series-7');
  // Same build day, different settings: this device keeps its own.
  msg = await load(b, fileWith(mk({start: inDays(0), exam: 'sie'})));
  assert.match(msg, /not loaded/);
  assert.equal((await stored(b)).exam, 'series-7');

  // A plan whose exam date has passed (or is today) is not loaded.
  const c = await open();
  msg = await load(c, fileWith(mk({date: inDays(0)})));
  assert.match(msg, /not loaded/);
  assert.equal(await stored(c), null);

  // Damaged or hostile plans are dropped without touching anything else.
  const bad = [mk({exam: 'javascript:alert(1)'}), mk({exam: 'A B'}), mk({days: 99}), mk({days: '7'}), mk({date: 'soon'}), mk({start: '2026-02-30'}), mk({v: 2}),
    'nope', 5, [], {}];
  for (const p of bad) {
    const d = await open();
    await load(d, fileWith(p));
    assert.equal(await stored(d), null, JSON.stringify(p));
  }
  // Wrong-shaped miss or done fields are emptied; the rest of a valid plan still loads.
  let d = await open();
  await load(d, fileWith(mk({miss: [1, 2]})));
  assert.deepEqual((await stored(d)).miss, {});
  d = await open();
  await load(d, fileWith(mk({done: 'x'})));
  assert.deepEqual((await stored(d)).done, {});
  const e = await open();
  await load(e, fileWith(JSON.parse('{"v":1,"exam":"sie","date":"' + inDays(9) + '","start":"' + inDays(0) + '","days":6,"miss":{"__proto__":4,"ok-id":2,"neg":-1,"frac":1.5,"big":1e9,"<b>":3,"x":"y"},"done":{"__proto__":1,"2020-13-01":1,"' + inDays(1) + '":1,"' + inDays(2) + '":2}}')));
  const got = await stored(e);
  assert.deepEqual(got.miss, {'ok-id': 2});
  assert.deepEqual(got.done, {[inDays(1)]: 1});
  assert.equal(Object.prototype.polluted, undefined);

  // Many keys are capped.
  const many = {}; for (let i = 0; i < 500; i++) many['t' + i] = 1;
  const f = await open();
  await load(f, fileWith(mk({miss: many})));
  assert.equal(Object.keys((await stored(f)).miss).length, 200);

  // Files from before this change (no plan field) still load.
  const g = await open();
  msg = await load(g, {format: 'passthelicense-progress', v: 1, saved: new Date().toISOString(), missed: ['L-001'], history: [], runs: {}, feedback: false, fc: {}});
  assert.match(msg, /Added 1 missed question/);
  assert.equal(await stored(g), null);

  assert.deepEqual(errors, []);
  await browser.close();
  console.log('progress plan tests OK');
})().catch(e => { console.error(e); process.exit(1); });
