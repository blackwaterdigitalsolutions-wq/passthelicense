// Issue #1806: text follows the browser's default text size, and doubling it never makes a page scroll sideways.
// Chrome's own font-size setting is used (not zoom, not a style override), so em breakpoints are tested too.
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const { chromium } = require('playwright');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8769';
const pages = ['index', 'exams', 'states', 'insurance', 'securities', 'real-estate', 'life-health-practice-test', 'real-estate/texas',
  'states/ohio-life-and-health-practice-exam', 'nclex-rn-practice-test', 'cdl-practice-tests', 'flashcards/index', 'flashcards/series-7',
  'glossary/securities', 'cheat-sheets/index', 'cheat-sheets/series-7', 'study-plan', 'guides/index', 'about'];

// Every screen font size is relative. Print blocks keep fixed sizes, and the logo holds its size when the header is tight.
const css = fs.readFileSync(path.join(__dirname, '../site/src/site.css'), 'utf8');
let screen = '', i = 0;
for (const m of css.matchAll(/@media print[^{]*\{/g)) {
  if (m.index < i) continue;
  screen += css.slice(i, m.index);
  let depth = 1; i = m.index + m[0].length;
  while (depth) { depth += css[i] === '{' ? 1 : css[i] === '}' ? -1 : 0; i++; }
}
screen += css.slice(i);
const fixed = (screen.match(/[^{}]*\{[^{}]*font-size:[^;}]*\dpx/g) || []).filter(r => !r.includes('header.top .logo'));
assert.deepEqual(fixed, [], 'use rem for font sizes');

async function open(ctx, name, size) {
  const page = await ctx.newPage(), cdp = await ctx.newCDPSession(page);
  await cdp.send('Page.enable');
  await cdp.send('Page.setFontSizes', { fontSizes: { standard: size, fixed: size } });
  await page.goto(`${origin}/${name}.html`);
  return page;
}
const extra = page => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
const body = page => page.evaluate(() => getComputedStyle(document.body).fontSize);

async function run(width) {
  const browser = await chromium.launch();
  try {
    const ctx = await browser.newContext({ viewport: { width, height: 800 } });
    await ctx.route('**/*', r => r.request().url().startsWith(origin) ? r.continue() : r.abort());
    let page = await open(ctx, 'index', 16);
    assert.equal(await body(page), '16px', 'default size is unchanged');
    await page.close();
    for (const name of pages) {
      page = await open(ctx, name, 32);
      assert.equal(await body(page), '32px', name + ' follows the text size');
      assert.ok(await extra(page) <= 0, `${name} at ${width}px scrolls sideways by ${await extra(page)}px`);
      await page.close();
    }
    page = await open(ctx, 'life-health-practice-test', 32);
    await page.locator('[data-act=start]').first().click();
    await page.waitForFunction(() => /Question 1 of/.test(document.body.innerText));
    assert.ok(await extra(page) <= 0, 'question screen');
    await page.keyboard.press('1');
    await page.waitForTimeout(300);
    assert.ok(await extra(page) <= 0, 'answered question screen');
    const next = await page.locator('button', { hasText: /^Next/ }).first().boundingBox();
    assert.ok(next && next.x >= 0 && next.x + next.width <= width && next.y + next.height <= 800, 'Next stays on screen');
  } finally { await browser.close(); }
}
Promise.all([390, 1280].map(run)).then(() => console.log('text size checks passed'), e => { console.error(e); process.exit(1); });
