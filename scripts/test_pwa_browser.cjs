// Installable app checks (issue #803): manifest, service worker, offline pages and an offline practice start.
const assert = require('assert');
const { chromium } = require('playwright');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 900 } });
  const page = await ctx.newPage();
  await page.addInitScript(() => { window.PTL_FORCE_SW = true; }); // automated browsers skip the worker unless a test opts in
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));

  await page.goto(origin + '/index.html');
  const manifest = await page.evaluate(() => fetch('/site.webmanifest').then((r) => r.json()));
  assert.strictEqual(manifest.display, 'standalone');
  assert.strictEqual(manifest.start_url, '/');
  assert(manifest.icons.some((i) => i.sizes === '192x192') && manifest.icons.some((i) => i.sizes === '512x512'), 'manifest icons');
  assert(manifest.icons.some((i) => i.purpose === 'maskable'), 'maskable icon');
  for (const i of manifest.icons) {
    const r = await page.evaluate((u) => fetch(u).then((x) => x.status), i.src);
    assert.strictEqual(r, 200, i.src);
  }
  assert.strictEqual(await page.evaluate(() => fetch('/sw.js').then((r) => r.status)), 200);

  await page.evaluate(() => navigator.serviceWorker.ready.then(() => 1));
  await page.waitForTimeout(1000);
  await page.goto(origin + '/series-7-practice-test.html');
  await page.waitForSelector('[data-quiz] button');
  await page.waitForTimeout(2500);

  await ctx.setOffline(true);
  await page.goto(origin + '/series-7-practice-test.html');
  await page.waitForSelector('[data-quiz] button');
  await page.locator('[data-quiz] button', { hasText: /start/i }).first().click();
  await page.waitForSelector('text=Question 1 of');
  await page.goto(origin + '/about.html');
  assert((await page.title()).includes('offline'), 'unvisited page shows the offline page');
  assert(await page.locator('a.btn').count() > 0);

  await ctx.setOffline(false);
  const body = await page.evaluate(() => fetch('/ads.txt').then((r) => r.text()));
  assert(body.includes('google.com'), 'ads.txt still served normally');
  assert.deepStrictEqual(errors.filter((e) => !/net::|Failed to fetch/.test(e)), []);
  await browser.close();
  console.log('Installable app checks passed: manifest, icons, service worker, offline pages and offline practice start.');
})().catch((e) => { console.error(e); process.exit(1); });
