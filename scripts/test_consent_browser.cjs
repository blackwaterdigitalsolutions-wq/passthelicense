// EEA/UK consent footer link (issue #843). Google's CMP is stubbed: the real one only loads on the live site.
// Checks: the link stays hidden with no CMP or when consent rules do not apply, shows when gdprApplies is true,
// and a click asks the CMP to reopen the consent message.
const assert = require('assert');
const { chromium } = require('playwright');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';

// Stand-in for Google's CMP arriving after the page: answers getTCData, then drains the queue the way
// the real CMP does and runs later pushes immediately.
function fakeCmp(applies) {
  window.__revoked = 0;
  window.__tcfapi = (cmd, ver, cb) => {
    if (cmd === 'getTCData' || cmd === 'addEventListener') cb({ gdprApplies: applies, eventStatus: 'cmpuishown', purpose: { consents: {} } }, true);
  };
  const fc = window.googlefc;
  fc.showRevocationMessage = () => { window.__revoked++; };
  const run = (item) => {
    if (typeof item === 'function') item();
    else if (item && item.CONSENT_DATA_READY) item.CONSENT_DATA_READY();
  };
  const pending = fc.callbackQueue.splice(0);
  fc.callbackQueue = { push: run };
  pending.forEach(run);
}

(async () => {
  const browser = await chromium.launch();
  const errors = [];
  for (const width of [1100, 390]) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 } });
    await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => r.abort());
    const page = await ctx.newPage();
    page.on('pageerror', (e) => errors.push(e.message));
    const link = page.locator('[data-privacy-choices]');

    // No CMP at all (ad blocker, message not published): stays hidden.
    await page.goto(origin + '/index.html');
    await page.waitForLoadState('load');
    assert.strictEqual(await link.count(), 1, 'footer link present');
    assert(!(await link.isVisible()), 'hidden without a CMP');

    // CMP loaded, visitor outside the consent regions: stays hidden.
    await page.evaluate(fakeCmp, false);
    assert(!(await link.isVisible()), 'hidden when gdprApplies is false');

    // CMP loaded, EEA/UK visitor: shows, and a click reopens the message.
    await page.goto(origin + '/privacy.html');
    await page.waitForLoadState('load');
    await page.evaluate(fakeCmp, true);
    assert(await link.isVisible(), `visible when gdprApplies is true (${width}px)`);
    // Styled like the footer links beside it, not a default browser button (review on #851).
    const look = await link.evaluate((el) => {
      const b = getComputedStyle(el);
      const a = getComputedStyle(el.parentElement.querySelector('a'));
      return { bg: b.backgroundColor, border: b.borderTopWidth, font: b.fontFamily === a.fontFamily && b.fontSize === a.fontSize, color: b.color === a.color, display: b.display };
    });
    assert.strictEqual(look.bg, 'rgba(0, 0, 0, 0)', 'no button background');
    assert.strictEqual(look.border, '0px', 'no button border');
    assert(look.font, 'same font as the footer links');
    assert(look.color, 'same color as the footer links');
    assert.strictEqual(look.display, 'block', 'stacks like the footer links');
    await link.click();
    assert.strictEqual(await page.evaluate(() => window.__revoked), 1, 'click reopens the consent message');
    await ctx.close();
  }
  assert.deepStrictEqual(errors, [], 'no page errors');
  await browser.close();
  console.log('consent footer link checks passed');
})().catch((e) => { console.error(e); process.exit(1); });
