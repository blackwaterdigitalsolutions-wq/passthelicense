// Browser checks for the NCLEX exam pages (#1604): nclex-rn-practice-test.html and nclex-pn-practice-test.html.
// Each page is hidden (noindex) until its exam's live flag is on (#1605, #1606), loads their exam's bank (assets/ngn-<slug>.js) before the practice
// module, and carry the at-a-glance facts (fee change, retakes), the scoring explainer, the eight test plan
// categories, the repeat-taker and international sections and the FAQs. With a bank in place (the sample items,
// routed in here so the check does not depend on what is published), the practice modes run, a weak-spot link
// from the progress box opens the topic quiz on that category, no ad sits inside the practice area, and the page
// fits a 360px phone.
// Run against a local build: python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const {chromium} = require('playwright');

const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
if (!['127.0.0.1', 'localhost'].includes(new URL(origin).hostname)) throw new Error('local origin only');
const prev = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site/content/ngn_preview.json'), 'utf8'));
const NEEDS = {MOC: 'Management of Care', SIPC: 'Safety and Infection Prevention and Control', HPM: 'Health Promotion and Maintenance',
               PSY: 'Psychosocial Integrity', BCC: 'Basic Care and Comfort', PPT: 'Pharmacological and Parenteral Therapies',
               RRP: 'Reduction of Risk Potential', PA: 'Physiological Adaptation'};
const LIVE = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site/content/fields.json'), 'utf8'))
  .exams.filter(x => x.engine === 'ngn').map(x => [x.slug, !!x.live]));
const sample = {exam: 'RN', slug: 'nclex-rn', needs: NEEDS, items: prev.items.concat(prev.case_items), cases: [prev.case]};

(async () => {
  const pnItems = sample.items.map(it => Object.assign({}, it, {exam: 'PN', client_need: {MOC: 'CC', PPT: 'PT'}[it.client_need] || it.client_need}));
  const pnSample = Object.assign({}, sample, {exam: 'PN', slug: 'nclex-pn', items: pnItems,
    needs: Object.assign({CC: 'Coordinated Care', PT: 'Pharmacological Therapies'}, NEEDS)});
  const browser = await chromium.launch({
    executablePath: process.env.PTL_TEST_BROWSER_PATH || chromium.executablePath(), headless: true,
    args: ['--no-sandbox', '--disable-gpu', '--no-zygote', '--single-process'],
  });
  const errors = [];
  const ctx = await browser.newContext({viewport: {width: 1280, height: 900}});
  await ctx.route('**/*', r => (r.request().url().startsWith(origin) ? r.continue() : r.abort()));
  await ctx.addInitScript(() => { try { localStorage.setItem('ptl-nclex-ack', '1'); } catch (e) {} });  // past the one-time notice (#1571)
  const page = await ctx.newPage();
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });

  // 1. Both pages: hidden, scripts in order, the content blocks.
  for (const [slug, name, other] of [['nclex-rn', 'NCLEX-RN', 'NCLEX-PN'], ['nclex-pn', 'NCLEX-PN', 'NCLEX-RN']]) {
    await page.goto(`${origin}/${slug}-practice-test.html`);
    await page.locator('.ngn-sim-start').waitFor();
    assert.strictEqual(await page.locator('meta[name="robots"]').count() > 0 &&
                       await page.locator('meta[name="robots"]').getAttribute('content') === 'noindex', !LIVE[slug], `${slug} noindex only until launch`);
    const srcs = await page.locator('script[src*="assets/ngn-"]').evaluateAll(ns => ns.map(n => n.getAttribute('src').replace(/\?.*/, '').replace(/^.*assets\//, '')));
    assert.deepStrictEqual(srcs, ['ngn-legal.js', 'ngn-score.js', 'ngn-render.js', 'ngn-case.js', `ngn-${slug}.js`, 'ngn-sim.js'], `${slug} script order`);
    assert.strictEqual(await page.locator('.nclex-banner').count(), 1, `${slug} disclaimer banner (#1571)`);
    assert.strictEqual(await page.locator('.nclex-tm').count(), 1, `${slug} trademark footer (#1571)`);
    // #1793: the full text is in the banner's fold-out and the Before you start card, and not repeated down the page.
    const full = 'have not been reviewed by a licensed nurse or other clinician';
    assert.ok((await page.locator('.nclex-banner details').textContent()).includes(full), `${slug} banner opens the full text`);
    assert.ok((await page.locator('#ngn-ack').textContent()).includes(full), `${slug} Before you start has the full text`);
    assert.strictEqual((await page.content()).split(full).length - 1, 2, `${slug} full disclaimer is not repeated`);
    assert.strictEqual(await page.locator('.nclex-tm').locator('xpath=..').locator('a[href*="disclaimer"]').count(), 1, `${slug} links the full disclaimer`);
    await page.setViewportSize({width: 390, height: 844});
    await page.evaluate(() => scrollTo(0, 0));
    const start = await page.locator('.ngn-sim-go').boundingBox();
    assert.ok(start.y + start.height <= 844, `${slug} Start is on a phone's first screen: ${start.y + start.height}`);
    await page.setViewportSize({width: 1280, height: 900});
    assert.strictEqual(await page.locator('h1').innerText(), `${name} practice test`);
    assert.strictEqual(await page.locator('.quiz-loading').count(), 0, 'loading note replaced');
    const facts = await page.locator('#exam-facts').innerText();
    for (const want of ['85 to 150 items', '5 hours, including all breaks', '$200', 'February 1, 2027', '45 test-free days', 'no set percentage'])
      assert.ok(facts.includes(want), `${slug} facts: ${want}`);
    assert.match(await page.locator('#scoring').innerText(), /Plus\/minus[\s\S]*One point per part[\s\S]*Paired/, 'scoring explainer');
    assert.strictEqual(await page.locator('#sections .fn').count(), 8, 'eight client need categories');
    assert.match(await page.locator('#retake').innerText(), /in 2025, \d+\.\d% of U\.S\.-educated candidates retaking/, 'repeat takers');
    assert.match(await page.locator('#international').innerText(), /internationally educated candidates/, 'international');
    assert.ok((await page.locator('#how-to-use').innerText()).includes(`Studying for the ${other} instead?`), 'points to the other exam');
    assert.strictEqual(await page.locator('#faqs details').count(), 8, 'FAQs');
    assert.strictEqual(await page.locator('.ngn-sim-host .ad-slot, #practice .ad-slot').count(), 0, 'no ad inside the practice area');
    for (const a of await page.locator('#exam-facts a[target="_blank"], #scoring a, #retake a').evaluateAll(ns => ns.map(n => n.href)))
      assert.ok(a.startsWith('https://'), `official https source: ${a}`);
  }

  // 2. With a bank: the practice modes run on this exam's items.
  await page.route('**/assets/ngn-nclex-rn.js*', r => r.fulfill({contentType: 'application/javascript',
    body: 'window.PTL_NGN_DATA={"nclex-rn":' + JSON.stringify(sample) + '};'}));
  await page.goto(`${origin}/nclex-rn-practice-test.html`);
  await page.locator('.ngn-sim-start').waitFor();
  assert.match(await page.locator('.ngn-short').innerText(), /this form will have \d+ of its 85 items/, 'real 85 form, bank still growing');
  assert.strictEqual(await page.locator('.ngn-count-note').innerText(), '18 items match.', 'quiz pool');
  await page.selectOption('#ngn-q-type', 'mc');
  await page.locator('.ngn-quiz-go').click();
  await page.locator('.ngn-quiz input[type=radio]').first().check();
  await page.locator('.ngn-quiz .ngn-check').click();
  await page.locator('.ngn-quiz .ngn-next').click();
  await page.locator('.ngn-report').waitFor();
  const topics = await page.evaluate(() => JSON.parse(localStorage.getItem('ptl-topics'))['nclex-rn']);
  assert.deepStrictEqual(Object.keys(topics), ['SIPC'], 'tally under this exam and category');

  // 3. The progress box's weak-spot link opens the quiz on that category.
  await page.evaluate(() => localStorage.setItem('ptl-topics', JSON.stringify({'nclex-rn': {PA: [1, 5]}})));
  await page.goto(`${origin}/nclex-rn-practice-test.html`);
  const weak = page.locator('.prog-weak-list a').first();
  await weak.waitFor();
  assert.strictEqual(await weak.getAttribute('aria-label'), 'Practice Physiological Adaptation', 'weak spot named');
  await weak.click();
  await page.waitForURL(/\?topic=PA#practice$/);
  await page.locator('.ngn-quiz-start').waitFor();
  assert.strictEqual(await page.locator('#ngn-q-need').inputValue(), 'PA', 'quiz preset to the weak category');
  assert.strictEqual(await page.evaluate(() => document.activeElement.id), 'ngn-quiz-h', 'focus on the topic quiz');

  // 4. Phone width.
  await page.setViewportSize({width: 360, height: 740});
  await page.goto(`${origin}/nclex-rn-practice-test.html`);
  await page.locator('.ngn-sim-start').waitFor();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth) <= 0, 'fits 360px');

  // 5. #1788: starting any mode puts its counter just under the sticky header (and a top anchor ad) and focuses it.
  await page.route('**/assets/ngn-nclex-pn.js*', r => r.fulfill({contentType: 'application/javascript',
    body: 'window.PTL_NGN_DATA={"nclex-pn":' + JSON.stringify(pnSample) + '};'}));
  for (const [w, h] of [[390, 844], [1280, 800]]) {
    await page.setViewportSize({width: w, height: h});
    for (const slug of ['nclex-rn', 'nclex-pn']) {
      for (const [mode, go] of [['practice exam', '.ngn-sim-go'], ['topic quiz', '.ngn-quiz-go'], ['case studies', '.ngn-cases-go']]) {
        for (const ad of [0, 100]) {
          await page.goto(`${origin}/404.html`);  // leaving a running exam saves it, so clear storage from another page
          await page.evaluate(() => localStorage.clear());
          await page.goto(`${origin}/${slug}-practice-test.html`);
          await page.locator(go).waitFor();
          if (ad) {
            await page.evaluate(px => { const i = document.createElement('ins'); i.className = 'adsbygoogle';
              i.style.cssText = `display:block;position:fixed;left:0;right:0;top:0;height:${px}px`; document.body.appendChild(i); }, ad);
            await page.waitForFunction(px => getComputedStyle(document.documentElement).getPropertyValue('--ad-top').trim() === px + 'px', ad);
          }
          await page.locator(go).click();
          await page.locator('.ngn-counter').waitFor();
          const g = await page.evaluate(() => ({top: document.querySelector('.ngn-counter').getBoundingClientRect().top,
            head: document.querySelector('header.top').getBoundingClientRect().bottom, focus: document.activeElement.className}));
          const tag = `${slug} ${mode} at ${w}px${ad ? ' with a top ad' : ''}: ${JSON.stringify(g)}`;
          assert.ok(g.top >= g.head && g.top <= g.head + 40, 'counter just under the header, ' + tag);
          assert.strictEqual(g.focus, 'ngn-counter', 'focus on the counter, ' + tag);
        }
      }
    }
  }

  assert.deepStrictEqual(errors, [], 'no page errors');
  await browser.close();
  console.log('ngn exam page browser checks passed');
})().catch(e => { console.error(e); process.exit(1); });
