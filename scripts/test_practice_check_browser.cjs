// Issue #1753: the practice check card on exam pages. Build first, serve site/dist on 127.0.0.1:8765.
// Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH, PTL_SHOTS (folder for screenshots).
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const {customize} = require('./test_quiz_controls.cjs');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
assert.ok(['localhost', '127.0.0.1'].includes(new URL(origin).hostname), 'Run only against a local build.');
(async () => {
  const browser = await chromium.launch({executablePath: process.env.PTL_TEST_BROWSER_PATH || chromium.executablePath(), headless: true, args: ['--no-sandbox', '--disable-gpu', '--no-zygote', '--single-process']});
  const page = await browser.newPage({viewport: {width: 375, height: 812}});
  const errors = [], sent = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.route('**/*', r => {
    const q = r.request();
    if (q.method() !== 'GET') sent.push(q.url());
    return q.url().startsWith(origin) ? r.continue() : r.abort();
  });
  const card = page.locator('.prog-check');
  const open = async (path, topics, history) => {
    await page.goto(origin + path);
    await page.evaluate(([t, h]) => { localStorage.clear();
      if (t) localStorage.setItem('ptl-topics', JSON.stringify(t));
      if (h) localStorage.setItem('ptl-history', JSON.stringify(h)); }, [topics, history]);
    await page.reload();
    await page.locator('[data-act=start], .ngn-legal, [data-sim]').first().waitFor({state: 'attached'}).catch(() => {});
  };
  const tiles = () => card.locator('.check-tiles>div').evaluateAll(ds => ds.map(d => [...d.children].map(x => x.textContent)));
  const fits = async () => assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scroll');
  const shot = async n => { if (process.env.PTL_SHOTS) await page.locator('[data-progress]').screenshot({path: process.env.PTL_SHOTS + '/' + n + '.png'}); };

  // First visit: nothing
  await open('/series-7-practice-test.html');
  assert.equal(await card.count(), 0); assert.ok(await page.locator('[data-progress]').isHidden());

  // Weighted exam: F3 is 91 of 125 questions
  const h = (pct, n, x) => Object.assign({exam: 'series-7', d: '2026-12-01', pct, n}, x);
  await open('/series-7-practice-test.html', {'series-7': {F1: [3, 4], F3: [60, 80]}}, [h(62, 50), h(95, 10, {section: 'F1'}), h(71, 125)]);
  let t = await tiles();
  assert.deepEqual(t[0], ['Outline practiced', '73%', '1 of 4 topics with 10 or more answers']);
  assert.deepEqual(t[1].slice(0, 2), ['Answered right', '75%']);
  assert.deepEqual(t[2], ['Recent scores', '62%, 71%', 'Oldest first: 50, 125 questions']);
  assert.match(await card.innerText(), /not an official score and does not predict your exam result/);
  assert.match(await card.locator('.check-next').innerText(), /^Next: practice Transaction instructions and processing\. You have not answered any questions there yet\.$/);
  // Both details open by keyboard; the explainer says how the numbers are made
  for (const s of await card.locator('summary').all()) { await s.focus(); await page.keyboard.press('Enter'); }
  assert.match(await card.locator('.check-topics').innerText(), /60 of 80 right \(75%\)/);
  assert.match(await card.locator('.check-topics').innerText(), /3 of 4 right, 6 more to count/);
  assert.match(await card.locator('.check-how').innerText(), /share of the exam outline/);
  await fits(); await shot('series7-phone');
  await page.setViewportSize({width: 1280, height: 900}); await fits(); await shot('series7-desktop');
  await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'dark')); await shot('series7-dark');
  await page.setViewportSize({width: 375, height: 812});
  // The next step opens a one-topic practice
  await card.locator('.check-next a').click();
  assert.match(page.url(), /\?topic=F4#practice$/);
  await page.getByText('Practicing one topic: Transaction instructions and processing.').waitFor();

  // Under half the outline: no combined figure
  await open('/series-7-practice-test.html', {'series-7': {F1: [10, 10]}});
  assert.deepEqual((await tiles())[1], ['Answered right', '-', 'Shown once half the outline is practiced']);

  // Insurance state page: equal topics, and the state law note
  await open('/states/texas-life-and-health-practice-exam.html', {'life-health': {'General Concepts': [5, 10]}});
  assert.match(await card.locator('.check-how').textContent(), /Every topic counts the same.*Texas state law questions are not part/);
  await fits();

  // One-topic exam: plain counts, no topic list
  await open('/cdl-tank-practice-test.html', {'cdl-tank': {Tank: [3, 4]}});
  assert.deepEqual((await tiles()).map(x => x[0]), ['Questions answered', 'Answered right']);
  assert.match(await card.locator('.check-next').innerText(), /answer 6 more questions/);
  assert.equal(await card.locator('.check-topics').count(), 0);

  // NCLEX page uses the same card
  await open('/nclex-rn-practice-test.html', {'nclex-rn': {MOC: [8, 12]}});
  assert.equal(await card.count(), 1); await fits();

  // Real answers feed it: finish a 10-question set, reload, and the count is 10
  await open('/cdl-tank-practice-test.html');
  await customize(page);
  await page.locator('.seg[data-key="mode"] button[data-val="practice"]').click();
  await page.locator('.seg[data-key="count"] button[data-val="10"]').click();
  await page.locator('[data-act=start]').click();
  for (let i = 0; i < 10; i++) { await page.locator('[data-k="0"]').click(); if (i < 9) await page.locator('[data-act=next]').click(); }
  await page.reload();
  t = await tiles();
  assert.deepEqual(t[0], ['Questions answered', '10']); assert.match(t[1][1], /^\d+%$/);

  assert.deepEqual(sent, [], 'nothing is sent'); assert.deepEqual(errors, []);
  await browser.close();
  console.log('practice check browser test passed');
})().catch(e => { console.error(e); process.exit(1); });
