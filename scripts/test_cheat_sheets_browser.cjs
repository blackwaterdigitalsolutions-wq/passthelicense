// Printable cheat sheets (issue #850). For every live exam's sheet:
//   prints on exactly one Letter page (Chromium PDF), with the page chrome and source links hidden;
//   reads on a 390px phone with no sideways scroll; carries ad slots around the sheet (#1117, #1437), never in it and never printed; the print button prints.
// And every exam page links its sheet with "Print cheat sheet" while keeping its own ad slots.
const assert = require('assert');
const { chromium } = require('playwright');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';

const SHEETS = {
  'life-health': ['life-health-practice-test.html', 'life-insurance-practice-test.html', 'health-insurance-practice-test.html'],
  'property-casualty': ['property-casualty-practice-test.html', 'property-insurance-practice-test.html', 'casualty-insurance-practice-test.html'],
  sie: ['sie-practice-test.html'],
  'series-6': ['series-6-practice-test.html'],
  'series-7': ['series-7-practice-test.html'],
  'series-63': ['series-63-practice-test.html'],
  'series-65': ['series-65-practice-test.html'],
  'series-66': ['series-66-practice-test.html'],
  'series-24': ['series-24-practice-test.html'],
  'drivers-permit': ['drivers-permit-practice-test.html'],
  'series-57': ['series-57-practice-test.html'],
  // NCLEX (#1603): built as hidden previews until launch (#1605, #1606), so the hub does not list their topic sheets yet.
  'nclex-rn': ['nclex-rn-practice-test.html'],
  'nclex-pn': ['nclex-pn-practice-test.html'],
};
const PREVIEW_TOPICS = ['lab-values', 'acid-base-vitals-glucose', 'medications', 'infection-prevention', 'delegation-client-rights', 'clinical-judgment-ngn', 'emergencies'].flatMap((t) => [`nclex-rn-${t}`, `nclex-pn-${t}`]);
// Built only after launch; skipped while the sheet is not published (Series 57 launched in #1346).
const LAUNCH_GATED = new Set([]);

const pdfPages = (buf) => (buf.toString('latin1').match(/\/Type\s*\/Page(?!s)/g) || []).length;

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.PTL_TEST_BROWSER_PATH || undefined });
  const errors = [];
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 900 } });
  await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => r.abort());
  const page = await ctx.newPage();
  page.on('pageerror', (e) => errors.push(e.message));
  const phoneCtx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  await phoneCtx.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => r.abort());
  const phone = await phoneCtx.newPage();

  // Topic sheets (#1014) are found from the hub, so a new one is checked without editing this file.
  await page.goto(`${origin}/cheat-sheets/index.html`);
  const topics = await page.locator('a.cs-topic-link').evaluateAll((a) => a.map((x) => x.getAttribute('href').replace(/^.*cheat-sheets\//, '').replace(/\.html$/, '')));
  assert(topics.length >= 3, `hub lists the topic sheets (${topics.length})`);
  const all = Object.entries(SHEETS).concat([...new Set(topics.concat(PREVIEW_TOPICS))].map((t) => [t, []]));

  for (const [slug, examPages] of all) {
    const topic = !(slug in SHEETS);
    const url = `${origin}/cheat-sheets/${slug}.html`;
    const res = await page.goto(url);
    if (LAUNCH_GATED.has(slug) && res.status() === 404) { console.log(`${slug}: not launched, skipped`); continue; }
    await page.waitForLoadState('load');
    const items = await page.locator('.cs-item').count();
    assert(items >= (topic ? 12 : 20), `${slug}: has its entries (${items})`);
    if (topic) {
      const figs = await page.locator('.cs-fig').count();
      assert(figs >= 3, `${slug}: has its charts (${figs})`);
      assert(await page.locator('.cs-more a').count() >= 1, `${slug}: links its exam's other sheets`);
    }
    // Issues #1117, #1437: slots around the sheet (no per-page cap), holding the responsive unit; the print check below proves none prints.
    assert.ok(await page.locator('.ad-slot').count() >= 1, `${slug}: ad slots`);
    assert.strictEqual(await page.locator('.cs .ad-slot').count(), 0, `${slug}: ad slot is outside the printed sheet`);
    assert.strictEqual(await page.locator('.ad-slot[data-ad="sheet-below"] ins.adsbygoogle[data-ad-slot="7357786153"]').count(), 1, `${slug}: ad slot holds the unit`);

    // Print button calls the browser's print.
    await page.evaluate(() => { window.__printed = 0; window.print = () => { window.__printed++; }; });
    await page.locator('[data-print-sheet]').click();
    assert.strictEqual(await page.evaluate(() => window.__printed), 1, `${slug}: print button prints`);

    // One printed page, chrome and source links hidden in print.
    await page.emulateMedia({ media: 'print' });
    const hidden = await page.evaluate(() => ['header.top', 'footer.site', '.cs-page .page-head', '.cs-src', '.cs-more']
      .map((s) => [...document.querySelectorAll(s)].every((el) => getComputedStyle(el).display === 'none')));
    assert(hidden.every(Boolean), `${slug}: page chrome and source links hidden in print`);
    await page.emulateMedia({ media: null });
    const pages = pdfPages(await page.pdf({ preferCSSPageSize: true }));
    assert.strictEqual(pages, 1, `${slug}: prints on one page (got ${pages})`);

    // Readable on a phone before printing.
    await phone.goto(url);
    await phone.waitForLoadState('load');
    const overflow = await phone.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    assert(overflow <= 0, `${slug}: no sideways scroll at 390px (${overflow}px)`);
    const size = await phone.evaluate(() => parseFloat(getComputedStyle(document.querySelector('.cs-item dd')).fontSize));
    assert(size >= 15, `${slug}: body text readable on a phone (${size}px)`);

    // Linked from each exam page, whose own ad slots stay put.
    for (const exam of examPages) {
      await page.goto(`${origin}/${exam}`);
      await page.waitForLoadState('load');
      const link = page.locator(`a[href$="cheat-sheets/${slug}"]`, { hasText: 'Print cheat sheet' });
      assert(await link.count() >= 1, `${exam}: links the ${slug} cheat sheet`);
      assert(await page.locator('.ad-slot').count() >= 1, `${exam}: keeps its ad slots`);
    }
  }

  assert.deepStrictEqual(errors, [], 'no page errors');
  await browser.close();
  console.log('cheat sheet checks passed');
})().catch((e) => { console.error(e); process.exit(1); });
