// License cost calculator (#1754). Build first and serve site/dist on 127.0.0.1:8765, then run with Playwright installed.
// Optional: PTL_TEST_ORIGIN, PTL_TEST_BROWSER_PATH.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const cost = require('../site/src/license-cost.js');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
assert.ok(['localhost', '127.0.0.1'].includes(new URL(origin).hostname), 'Run only against a local build.');
const DIST = path.join(__dirname, '../site/dist');

assert.equal(cost.money(123456789), '$1,234,567.89'); assert.equal(cost.money(5), '$0.05'); assert.equal(cost.span(100, 100), '$1');
const L = (name, status, lo, hi) => ({name, status, lo, hi});
assert.deepEqual(cost.total({lo: 5000, hi: 9000, lines: [L('State exam', 'ok', 5000, 5000), L('Prints', 'missing')]}), {label: 'Total so far', value: 'At least $50', left: ['prints']});
assert.equal(cost.total({lo: 0, hi: 0, lines: [L('A', 'missing')]}).value, 'Not on file');

(async () => {
  const browser = await chromium.launch({executablePath: process.env.PTL_TEST_BROWSER_PATH || chromium.executablePath(), headless: true, args: ['--no-sandbox', '--disable-gpu', '--no-zygote', '--single-process']});
  const page = await browser.newPage({viewport: {width: 360, height: 780}});
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  await page.route('**/*', r => r.request().url().startsWith(origin) ? r.continue() : r.abort());
  const go = async q => { await page.goto(origin + '/license-cost.html' + q); await page.locator('[data-cost-form]').waitFor(); };

  await go('');
  const data = await page.evaluate(() => window.PTL_COST);
  assert.deepEqual(data.exams.map(x => x.slug), ['life-health', 'property-casualty']);
  assert.equal(await page.locator('[data-cost-out]').isVisible(), false, 'nothing shown before a state is picked');
  assert.equal(await page.locator('[data-cost-nojs]').isVisible(), false);
  const hidden = await page.locator('meta[name=robots][content=noindex]').count();
  assert.equal(fs.readFileSync(path.join(DIST, 'sitemap.xml'), 'utf8').includes('/license-cost<'), !hidden, 'in the sitemap only when live');
  assert.equal(await page.locator('footer a[href="/license-cost"]').count() > 0, !hidden, 'linked only when live');

  // Every state: links resolve, sources are https, and the total is exactly the counted lines.
  for (const x of data.exams) {
    assert.equal(x.states.length, 51);
    for (const s of x.states) {
      if (s.page) assert.ok(fs.existsSync(path.join(DIST, s.page + '.html')), s.page);
      assert.match(s.dept.url, /^https?:\/\//);
      const ok = s.lines.filter(l => l.status === 'ok');
      assert.equal(s.lo, ok.reduce((a, l) => a + l.lo, 0), x.slug + ' ' + s.code);
      assert.equal(s.hi, ok.reduce((a, l) => a + l.hi, 0), x.slug + ' ' + s.code);
      s.lines.concat({facts: s.education}).forEach(l => l.facts.forEach(f => assert.match(f.url, /^https:\/\//)));
    }
  }
  // State pages link here, opened on their state, with the same total (nothing links while hidden).
  for (const x of data.exams) for (const s of x.states) {
    if (!s.page) continue;
    const html = fs.readFileSync(path.join(DIST, s.page + '.html'), 'utf8'), found = html.match(/<p class="cost-link">.*?<\/p>/g) || [];
    assert.equal(found.length, hidden ? 0 : 1, s.page);
    if (hidden) continue;
    assert.ok(found[0].includes(`license-cost#exam=${x.slug}&amp;state=${s.code}"`), s.page);
    const t = cost.total(s), want = t.left.length ? '' : s.lo === s.hi ? cost.money(s.lo) : cost.money(s.lo) + ' and ' + cost.money(s.hi);
    assert.equal((found[0].match(/<strong>(.*?)<\/strong>/) || ['', ''])[1], want, s.page);
  }
  await page.goto('about:blank'); await go('#exam=property-casualty&state=GA');
  assert.equal(await page.locator('[data-cost-exam]').inputValue(), 'property-casualty', 'a # address picks the exam');
  assert.match(await page.locator('[data-cost-out] h2').textContent(), /^Georgia property and casualty/, 'and the state');
  await page.goto('about:blank'); await go('');

  // Show each distinct kind of state once and compare the page with the data.
  const seen = new Set();
  for (const x of data.exams) for (const s of x.states) {
    const kind = x.slug + s.lines.map(l => l.status + (l.lo !== l.hi)).join() + !!s.education.length;
    if (seen.has(kind)) continue; seen.add(kind);
    await page.locator('[data-cost-exam]').selectOption(x.slug);
    await page.locator('[data-cost-state]').selectOption(s.code);
    const t = cost.total(s);
    assert.equal(await page.locator('.cost-total strong').innerText(), t.value, s.name);
    assert.deepEqual(await page.locator('.cost-table .cost-amt').evaluateAll(a => a.slice(0, 3).map(n => n.textContent)), s.lines.map(cost.amount));
    assert.equal(await page.locator('.cost-out .plan-note').count(), t.left.length ? 1 : 0);
    assert.match(await page.locator('[data-cost-live]').textContent(), new RegExp('^' + s.name));
    const miss = s.lines.filter(l => l.status === 'missing' || l.status === 'open').length + (s.education.length ? 0 : 1);
    assert.equal(await page.locator('.cost-missing').count(), miss);
    assert.equal(await page.locator(`.cost-missing a[href="${s.dept.url}"]`).count() >= miss, true, 'a missing cost links to the regulator');
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), s.name + ' fits a phone');
  }
  assert.ok(seen.size >= 4);

  // Switching exam keeps the state; a link opens on its answer; bad values are ignored.
  await go('?exam=property-casualty&state=fl');
  assert.equal(await page.locator('[data-cost-state]').inputValue(), 'FL');
  assert.match(await page.locator('.cost-out h2').innerText(), /^Florida property and casualty license$/);
  await page.locator('[data-cost-exam]').selectOption('life-health');
  assert.match(await page.locator('.cost-out h2').innerText(), /^Florida life and health license$/);
  await go('?exam=nope&state=%3Cimg%3E');
  assert.equal(await page.locator('[data-cost-exam]').inputValue(), 'life-health');
  assert.equal(await page.locator('[data-cost-out]').isVisible(), false);

  // The compare tables work without JavaScript and give the same totals.
  for (const [i, x] of data.exams.entries()) {
    const rows = await page.locator('.cost-states').nth(i).locator('tbody tr').evaluateAll(r => r.map(t => [t.cells[0].textContent, t.cells[4].textContent]));
    assert.deepEqual(rows, x.states.map(s => [s.name, cost.total(s).value]));
  }
  await page.locator('.cost-compare summary').first().click();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'the wide table scrolls inside its box');
  assert.deepEqual(errors, []);
  await browser.close();
  console.log('License cost calculator: ' + seen.size + ' kinds of state checked.');
})().catch(e => { console.error(e); process.exit(1); });
