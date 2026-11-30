// EEA/UK analytics consent (issue #853). Google's CMP is stubbed (the real one only loads on the live
// site) and every outside request is blocked but recorded, so "PostHog loaded" means the page asked for
// PostHog's script. GA4's consent state is read from the dataLayer commands the page queued.
// Checks, desktop and 390px mobile:
//   US time zone: PostHog starts once the page is loaded and idle (issue #966); no consent update is sent.
//   Europe time zone: GA4 defaults to denied for the consent countries; no PostHog request, no
//   analytics cookies before consent, also while the banner is up and if the CMP never loads.
//   Consent (TCF purposes 1 and 8): GA4 updated to granted and PostHog starts. Partial consent and
//   withdrawal keep or put both back off. CMP saying the rules do not apply: PostHog starts.
const assert = require('assert');
const { chromium } = require('playwright');
const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';

// Stand-in for Google's CMP: drains the googlefc queue like the real one, keeps the TCF listeners,
// and lets the test fire TCF events with window.__fireTcf(data).
function installCmp() {
  const listeners = [];
  window.__tcfapi = (cmd, ver, cb) => { if (cmd === 'addEventListener') listeners.push(cb); };
  window.__fireTcf = (data) => listeners.forEach((cb) => cb(data, true));
  const fc = window.googlefc;
  const run = (item) => {
    if (typeof item === 'function') item();
    else if (item && item.CONSENT_DATA_READY) item.CONSENT_DATA_READY();
  };
  const pending = fc.callbackQueue.splice(0);
  fc.callbackQueue = { push: run };
  pending.forEach(run);
}

function tc(status, purposes) {
  const consents = {};
  (purposes || []).forEach((p) => { consents[p] = true; });
  return { gdprApplies: true, eventStatus: status, purpose: { consents } };
}

// GA4 consent commands the page queued, in order: [['default', {...}], ['update', {...}], ...]
const consentCalls = (page) => page.evaluate(() =>
  (window.dataLayer || []).filter((a) => a && a[0] === 'consent').map((a) => [a[1], JSON.parse(JSON.stringify(a[2]))]));
const posthogCalls = (page) => page.evaluate(() =>
  Array.prototype.slice.call(window.posthog || []).map((c) => c[0]));

(async () => {
  const browser = await chromium.launch();
  const errors = [];

  async function open(width, timezoneId) {
    const ctx = await browser.newContext({ viewport: { width, height: 900 }, timezoneId });
    const outside = [];
    await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, (r) => { outside.push(r.request().url()); return r.abort(); });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(origin + '/index.html');
    await page.waitForLoadState('load');
    const posthogRequested = () => outside.some((u) => /posthog\.com/.test(u));
    const analyticsCookies = async () => (await ctx.cookies()).filter((c) => /^(_ga|ph_)/.test(c.name));
    return { ctx, page, posthogRequested, analyticsCookies };
  }

  for (const width of [1100, 390]) {
    const tag = `(${width}px)`;

    // US visitor: exactly as before.
    {
      const { ctx, page, posthogRequested } = await open(width, 'America/New_York');
      assert.strictEqual(await page.evaluate(() => window.ptlConsentRegion), false, `US not held ${tag}`);
      // Issue #966: PostHog starts after load once the browser is idle (at most 2 s), not at parse time.
      for (let i = 0; i < 40 && !posthogRequested(); i++) await page.waitForTimeout(100);
      assert(posthogRequested(), `PostHog starts after load for US ${tag}`);
      assert.strictEqual(await page.evaluate(() => window.ptlPosthogStarted), true, `PostHog init ran for US ${tag}`);
      const calls = await consentCalls(page);
      assert.strictEqual(calls.length, 1, `only the region-scoped default ${tag}`);
      assert(!calls[0][1].region.includes('US'), `US is not in the consent regions ${tag}`);
      await ctx.close();
    }

    // EEA visitor: held before consent, released by consent, held again on withdrawal.
    {
      const { ctx, page, posthogRequested, analyticsCookies } = await open(width, 'Europe/Berlin');
      assert.strictEqual(await page.evaluate(() => window.ptlConsentRegion), true, `Berlin held ${tag}`);
      const def = (await consentCalls(page))[0];
      assert.strictEqual(def[0], 'default', `consent default set first ${tag}`);
      assert.strictEqual(def[1].analytics_storage, 'denied', `GA4 analytics_storage denied by default ${tag}`);
      for (const c of ['DE', 'FR', 'GB', 'CH', 'NO', 'IE']) assert(def[1].region.includes(c), `${c} in consent regions`);
      assert(!posthogRequested(), `no PostHog before the CMP answers ${tag}`);

      await page.evaluate(installCmp);
      await page.evaluate((d) => window.__fireTcf(d), tc('cmpuishown'));
      assert(!posthogRequested(), `no PostHog while the banner is up ${tag}`);
      assert(await page.locator('[data-privacy-choices]').isVisible(), `footer link shown ${tag}`);
      assert.deepStrictEqual(await analyticsCookies(), [], `no analytics cookies before consent ${tag}`);

      // "Manage options" with storage on but measurement off: still held.
      await page.evaluate((d) => window.__fireTcf(d), tc('useractioncomplete', [1, 3, 4]));
      assert(!posthogRequested(), `no PostHog without purpose 8 ${tag}`);
      let last = (await consentCalls(page)).pop();
      assert.strictEqual(last[1].analytics_storage, 'denied', `GA4 stays denied without purpose 8 ${tag}`);

      // "Consent": both start.
      await page.evaluate((d) => window.__fireTcf(d), tc('useractioncomplete', [1, 2, 3, 4, 7, 8, 9, 10]));
      await page.waitForTimeout(100);
      assert(posthogRequested(), `PostHog starts after consent ${tag}`);
      last = (await consentCalls(page)).pop();
      assert.deepStrictEqual(last, ['update', { analytics_storage: 'granted' }], `GA4 granted after consent ${tag}`);

      // Withdrawn through the footer link: GA4 denied, PostHog opted out.
      await page.evaluate((d) => window.__fireTcf(d), tc('useractioncomplete', []));
      last = (await consentCalls(page)).pop();
      assert.strictEqual(last[1].analytics_storage, 'denied', `GA4 denied after withdrawal ${tag}`);
      assert((await posthogCalls(page)).includes('opt_out_capturing'), `PostHog opted out after withdrawal ${tag}`);
      await ctx.close();
    }

    // Returning EEA visitor with a stored "Consent" choice: starts on tcloaded, no banner needed.
    {
      const { ctx, page, posthogRequested } = await open(width, 'Europe/Dublin');
      await page.evaluate(installCmp);
      await page.evaluate((d) => window.__fireTcf(d), tc('tcloaded', [1, 8]));
      await page.waitForTimeout(100);
      assert(posthogRequested(), `stored consent starts PostHog ${tag}`);
      await ctx.close();
    }

    // Europe time zone but the CMP says the rules do not apply (e.g. Serbia): PostHog starts.
    {
      const { ctx, page, posthogRequested } = await open(width, 'Europe/Belgrade');
      assert(!posthogRequested(), `held until the CMP answers ${tag}`);
      await page.evaluate(installCmp);
      await page.evaluate((d) => window.__fireTcf(d), { gdprApplies: false, eventStatus: 'tcloaded' });
      await page.waitForTimeout(100);
      assert(posthogRequested(), `released when gdprApplies is false ${tag}`);
      assert(!(await page.locator('[data-privacy-choices]').isVisible()), `no footer link when rules do not apply ${tag}`);
      await ctx.close();
    }

    // EEA time zone and the CMP never loads (ad blocker): stays held.
    {
      const { ctx, page, posthogRequested } = await open(width, 'Europe/Paris');
      await page.waitForTimeout(500);
      assert(!posthogRequested(), `no PostHog when the CMP never loads ${tag}`);
      await ctx.close();
    }
  }

  assert.deepStrictEqual(errors, [], 'no page errors');
  await browser.close();
  console.log('consent analytics checks passed');
})().catch((e) => { console.error(e); process.exit(1); });
