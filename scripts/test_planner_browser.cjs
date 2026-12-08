// Study plan page (issue #848). Build first and serve site/dist on 127.0.0.1:8765, then run with Playwright installed.
// Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
assert.ok(['localhost', '127.0.0.1'].includes(new URL(origin).hostname), 'Run only against a local build.');
const DIST = path.join(__dirname, '../site/dist');
const pad = n => (n < 10 ? '0' : '') + n;
const ymd = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
const inDays = n => { const d = new Date(); return ymd(new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)); };

(async () => {
  const browser = await chromium.launch({executablePath: process.env.PTL_TEST_BROWSER_PATH || chromium.executablePath(), headless: true, args: ['--no-sandbox', '--disable-gpu', '--no-zygote', '--single-process']});
  const page = await browser.newPage({viewport: {width: 375, height: 812}});
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  await page.route('**/*', r => r.request().url().startsWith(origin) ? r.continue() : r.abort());
  const go = async p => { await page.goto(origin + p); await page.locator('[data-plan-form]').waitFor(); };

  // The data file and every link in it point at pages that exist in the build.
  await go('/study-plan.html');
  const data = await page.evaluate(() => window.PTL_PLAN);
  assert.ok(data.exams.length >= 8, 'all live exams are listed');
  const exists = u => { const f = u.split('#')[0].replace(/^\//, ''); return fs.existsSync(path.join(DIST, f + '.html')) || fs.existsSync(path.join(DIST, f, 'index.html')); };
  for (const x of data.exams) {
    assert.ok(exists(x.url), x.url);
    if (x.fc) assert.ok(exists(x.fc), x.fc);
    assert.ok(x.topics.length >= 2, x.slug + ' has topics');  // Series 57 has two functions (#1346)
    const seen = new Set();
    for (const t of x.topics) {
      assert.ok(exists(t.url), t.url);
      assert.ok(t.w > 0 && t.n > 0 && t.ids.length === t.n, x.slug + ' ' + t.id);
      t.ids.forEach(id => { assert.ok(!seen.has(id), 'id in one topic only: ' + id); seen.add(id); });
    }
  }
  assert.equal(await page.locator('[data-plan-exam] option').count(), data.exams.length);
  assert.equal(await page.locator('[data-plan-date]').getAttribute('min'), inDays(1));
  assert.equal(await page.locator('[data-plan-out]').isHidden(), true);
  assert.ok(await page.locator('[data-plan-weak]').innerText().then(t => /No missed questions/.test(t)));

  // Missed questions on this device make that topic come first and show up in the note.
  const lh = data.exams.find(x => x.slug === 'life-health');
  const weak = lh.topics[5];
  const ids = weak.ids.slice(0, 8);
  await page.evaluate(v => localStorage.setItem('ptl-missed', JSON.stringify(v)), ids.concat(['S6-001', 5, null]));
  await go('/study-plan.html?exam=life-health');
  assert.equal(await page.locator('[data-plan-exam]').inputValue(), 'life-health');
  assert.match(await page.locator('[data-plan-weak]').innerText(), /^8 missed questions for this exam are saved/);

  await page.locator('[data-plan-date]').fill(inDays(30));
  await page.locator('[data-plan-form] button[type=submit]').click();
  await page.locator('.plan-day').first().waitFor();
  assert.equal(await page.locator('.plan-day').count(), 30);
  assert.equal(await page.locator('.plan-day.today').count(), 1);
  assert.match(await page.locator('.plan-day.today .plan-date').innerText(), /\(today\)/);
  assert.equal(await page.locator('.plan-day').nth(29).locator('.plan-tag').textContent(), 'Final review');
  assert.equal(await page.locator('.plan-day').first().locator('.plan-items a').first().innerText(), weak.name);
  assert.equal(await page.locator('.plan-day').first().locator('.plan-items a').first().getAttribute('href'), weak.url);
  assert.ok(await page.locator('.plan-items a').evaluateAll(as => as.every(a => /^\/[^/]/.test(a.getAttribute('href')))));
  assert.ok(await page.locator('.plan-day.plan-practice').count() >= 1);
  assert.equal(await page.evaluate(() => document.activeElement && document.activeElement.id), 'plan-title');
  assert.ok(!/guarantee|will pass/i.test(await page.locator('[data-plan-out]').innerText()));
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'no sideways scroll at 375px');

  // The plan and the ticked days survive a reload.
  await page.locator('.plan-day').nth(2).locator('input[type=checkbox]').check();
  await page.reload();
  await page.locator('.plan-day').first().waitFor();
  assert.equal(await page.locator('.plan-day').count(), 30);
  assert.equal(await page.locator('.plan-day').nth(2).locator('input[type=checkbox]').isChecked(), true);
  assert.equal(await page.locator('.plan-day').nth(1).locator('input[type=checkbox]').isChecked(), false);
  const stored = await page.evaluate(() => JSON.parse(localStorage.getItem('ptl-plan')));
  assert.equal(stored.v, 1);
  assert.equal(stored.exam, 'life-health');
  assert.ok(!JSON.stringify(stored).includes('http'), 'the saved plan holds settings only, no links');

  // Rebuilding keeps the ticks for days that are still ahead.
  await page.getByRole('button', {name: 'Rebuild from today'}).click();
  await page.locator('.plan-day').first().waitFor();
  assert.equal(await page.locator('.plan-day').nth(2).locator('input[type=checkbox]').isChecked(), true);

  // A date that is today or earlier, or more than a year out, is refused with a message.
  await page.locator('[data-plan-date]').fill(inDays(0));
  await page.locator('[data-plan-form] button[type=submit]').click();
  assert.match(await page.locator('[data-plan-msg]').innerText(), /from tomorrow/);
  await page.locator('[data-plan-date]').fill(inDays(400));
  await page.locator('[data-plan-form] button[type=submit]').click();
  assert.match(await page.locator('[data-plan-msg]').innerText(), /within the next year/);
  await page.locator('[data-plan-date]').fill('');
  await page.locator('[data-plan-form] button[type=submit]').click();
  assert.match(await page.locator('[data-plan-msg]').innerText(), /Enter your exam date/);

  // A short plan (exam in 3 days), a securities exam, and five days a week.
  await page.locator('[data-plan-exam]').selectOption('series-65');
  await page.locator('[data-plan-days]').selectOption('5');
  await page.locator('[data-plan-date]').fill(inDays(21));
  await page.locator('[data-plan-form] button[type=submit]').click();
  await page.locator('#plan-title').waitFor();
  assert.equal(await page.locator('#plan-title').innerText(), 'Series 65 plan');
  assert.equal(await page.locator('.plan-day').count(), 21);
  assert.ok(await page.locator('.plan-day.plan-rest').count() >= 4);
  assert.match(await page.locator('.plan-items a').first().innerText(), /^[IV]+: /);
  await page.locator('[data-plan-exam]').selectOption('sie');
  await page.locator('[data-plan-date]').fill(inDays(3));
  await page.locator('[data-plan-form] button[type=submit]').click();
  await page.locator('#plan-title').waitFor();
  assert.equal(await page.locator('.plan-day').count(), 3);

  // Delete removes the plan from this device.
  await page.getByRole('button', {name: 'Delete my plan'}).click();
  assert.equal(await page.locator('[data-plan-out]').isHidden(), true);
  assert.equal(await page.evaluate(() => localStorage.getItem('ptl-plan')), null);
  assert.ok(await page.evaluate(() => localStorage.getItem('ptl-missed') !== null), 'deleting a plan keeps missed questions');

  // Tampered or stale saved data is ignored: no crash, no plan, no script URL turned into a link.
  for (const bad of ['{"v":1,"exam":"javascript:alert(1)","date":"2099-01-01","start":"2026-01-01","days":7}',
                     '{"v":1,"exam":"sie","date":"not a date","start":"2026-01-01","days":7}',
                     '{"v":1,"exam":"sie","date":"' + inDays(10) + '","start":"' + inDays(0) + '","days":99}',
                     'not json']) {
    await page.evaluate(v => localStorage.setItem('ptl-plan', v), bad);
    await go('/study-plan.html');
    assert.equal(await page.locator('[data-plan-out]').isHidden(), true, bad);
  }
  await page.evaluate(v => localStorage.setItem('ptl-plan', v), '{"v":1,"exam":"sie","date":"2020-01-01","start":"2019-12-01","days":7}');
  await go('/study-plan.html');
  assert.match(await page.locator('[data-plan-msg]').innerText(), /has passed/);
  assert.equal(await page.evaluate(() => localStorage.getItem('ptl-plan')), null);
  // Hostile keys in saved counts and ticks do not break anything.
  await page.evaluate(v => localStorage.setItem('ptl-plan', v), '{"v":1,"exam":"sie","date":"' + inDays(12) + '","start":"' + inDays(0) + '","days":7,"miss":{"__proto__":5,"1":3,"x":"y"},"done":{"__proto__":1,"2020-01-01":1,"bad":1}}');
  await go('/study-plan.html');
  await page.locator('.plan-day').first().waitFor();
  assert.equal(await page.locator('.plan-day').count(), 12);
  await page.evaluate(() => localStorage.removeItem('ptl-plan'));

  // Linked from exam pages, topic pages, the progress page, the footer and the Study menu.
  for (const [p, exam] of [['/series-65-practice-test.html', 'series-65'], ['/life-health-practice-test.html', 'life-health'],
                           ['/property-casualty-practice-test.html', 'property-casualty'], ['/topics/series-7-seeking-business.html', 'series-7']]) {
    await page.goto(origin + p);
    assert.equal(await page.locator('a[href="/study-plan?exam=' + exam + '"]').count(), 1, p);
  }
  await page.goto(origin + '/progress.html');
  assert.ok(await page.locator('main a[href="/study-plan"]').count() >= 1);
  assert.ok(await page.locator('footer a[href="/study-plan"]').count() >= 1);
  assert.ok(await page.locator('nav.main a[href="/study-plan"]').count() >= 1);

  // Issues #1117, #1437: ad slots below the generator (none above it), holding the responsive unit; ads.txt untouched.
  await go('/study-plan.html');
  assert.ok(await page.locator('.ad-slot').count() >= 1);
  assert.ok(await page.evaluate(() => [...document.querySelectorAll('.ad-slot')].every(s =>
    document.querySelector('[data-plan-form]').compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING)), 'no slot above the planner');
  assert.equal(await page.locator('.ad-slot[data-ad="plan-below"] ins.adsbygoogle[data-ad-slot="7357786153"]').count(), 1);
  assert.deepEqual(errors, []);
  await browser.close();
  console.log('planner browser tests OK');
})().catch(e => { console.error(e); process.exit(1); });
