// Browser checks for the NCLEX practice modes (#1569) on the hidden page ngn-practice-preview.html.
// Simulation: the start screen offers the demo and 85-item forms (the samples cannot fill 85, so it says so),
// a started form shows the item counter, a 5-hour-style clock and the calculator, Next stays disabled until
// the item is answered, no rationale shows, a reload resumes where the user left off (mid-case too), End exam
// asks first, time running out ends the exam, and the results report gives points by client need and by
// clinical judgment step with pretest items apart and no pass prediction. Progress lands in the shared
// on-device keys. Topic quizzes filter the bank and show rationales; case study practice plays a case.
// Run against a local build: python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
const assert = require('assert');
const {chromium} = require('playwright');

const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
if (!['127.0.0.1', 'localhost'].includes(new URL(origin).hostname)) throw new Error('local origin only');
const URL_ = origin + '/ngn-practice-preview.html';
const SKEY = 'ptl-ngn-sim:ngn-practice-preview';

// Make any sample item answerable (not necessarily right): the sim only needs the answer rule met.
function answerIn(sel) {
  const root = document.querySelector(sel);
  const hl = root.querySelectorAll('button[aria-pressed]');
  if (hl.length) { hl[0].click(); return 'highlight'; }
  const sels = root.querySelectorAll('select');
  if (sels.length) { sels.forEach(s => { s.selectedIndex = 1; s.dispatchEvent(new Event('change', {bubbles: true})); }); return 'select'; }
  const txt = root.querySelector('input[inputmode]');
  if (txt) { txt.value = '0.5'; txt.dispatchEvent(new Event('input', {bubbles: true})); return 'calc'; }
  const radios = [...root.querySelectorAll('input[type=radio]')];
  if (radios.length) { const seen = {}; radios.forEach(r => { if (!seen[r.name]) { seen[r.name] = 1; r.click(); } }); return 'radio'; }
  const boxes = [...root.querySelectorAll('input[type=checkbox]')];
  if (root.querySelector('table')) boxes.forEach(b => b.click()); else boxes[0].click();
  return 'checkbox';
}

(async () => {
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
  const store = k => page.evaluate(key => JSON.parse(localStorage.getItem(key) || 'null'), k);
  const posts = [];  // anonymous answer data (#1607): none unless the page turns collection on
  page.on('request', r => { if (r.url().includes('/api/responses')) posts.push(r); });
  await page.goto(URL_);
  await page.locator('.ngn-sim-start').waitFor();

  // 1. Start screen: forms, shortage note, quiz filters.
  assert.strictEqual(await page.locator('#ngn-form-demo').isChecked(), true, 'demo form picked first');
  assert.strictEqual(await page.locator('.ngn-short').innerText(), '', 'demo form fits the samples');
  await page.locator('label[for="ngn-form-85"]').click();
  assert.match(await page.locator('.ngn-short').innerText(), /still growing: this form will have \d+ of its 85 items/, 'shortage note');
  await page.locator('label[for="ngn-form-demo"]').click();
  assert.match(await page.locator('.ngn-count-note').innerText(), /^18 items match\./, 'all standalone samples match');
  assert.strictEqual(await page.locator('#ngn-q-system option').count(), 5, 'body systems present in the samples, plus Any');
  await page.selectOption('#ngn-q-system', 'cardiovascular');
  assert.match(await page.locator('.ngn-count-note').innerText(), /^2 items match; the quiz will use all 2\./, 'system filter');
  await page.selectOption('#ngn-q-system', '');
  await page.locator('#ngn-q-ngn').check();
  const ngnCount = Number((await page.locator('.ngn-count-note').innerText()).match(/^(\d+)/)[1]);
  assert.ok(ngnCount > 0 && ngnCount < 18, 'NGN-only narrows the pool');
  await page.locator('#ngn-q-ngn').uncheck();
  await page.selectOption('#ngn-q-type', 'calc_fib');
  await page.selectOption('#ngn-q-need', 'MOC');
  assert.strictEqual(await page.locator('.ngn-count-note').innerText(), 'No items match these choices yet.', 'empty filter');
  assert.strictEqual(await page.locator('.ngn-quiz-go').getAttribute('aria-disabled'), 'true', 'empty quiz cannot start');
  await page.selectOption('#ngn-q-need', '');
  await page.selectOption('#ngn-q-type', '');

  // 2. Start the demo form: counter, clock, forced response, calculator, nothing revealed.
  await page.locator('.ngn-sim-go').click();
  await page.locator('.ngn-run').waitFor();
  assert.strictEqual(await page.locator('.ngn-counter').innerText(), 'Item 1 of 13', 'counter');
  assert.match(await page.locator('.ngn-clock-val').innerText(), /^0:(20:00|19:5\d)$/, 'clock counts down from 20 minutes');
  assert.strictEqual(await page.locator('.ngn-clock-val').getAttribute('role'), 'timer', 'timer role');
  const saved = await store(SKEY);
  assert.strictEqual(saved.units.filter(u => u.t === 'c').length, 1, 'one case in the demo form');
  assert.strictEqual(saved.units.filter(u => u.pre).length, 1, 'one pretest item');
  const firstNext = page.locator('.ngn-sim-next, .ngn-case .ngn-check').first();
  assert.strictEqual(await firstNext.getAttribute('aria-disabled'), 'true', 'Next disabled until answered');
  assert.ok((await page.locator('.ngn-need').first().innerText()).length > 0, 'says what is needed');
  assert.strictEqual(await page.locator('.ngn-feedback').count(), 0, 'no feedback in simulation');
  // Calculator: buttons, then the keyboard, then Escape back to the toggle.
  const calcBtn = page.locator('.ngn-calc-btn');
  await calcBtn.click();
  assert.strictEqual(await calcBtn.getAttribute('aria-expanded'), 'true', 'calculator open');
  for (const k of ['2', '/', '4', '=']) await page.locator(`.ngn-key[data-key="${k}"]`).click();
  assert.strictEqual(await page.locator('.ngn-pad-disp').innerText(), '0.5', 'calculator buttons');
  await page.locator('.ngn-key[data-key="C"]').focus();
  await page.keyboard.press('Delete');
  await page.keyboard.type('12*3');
  await page.keyboard.press('Equal');
  assert.strictEqual(await page.locator('.ngn-pad-disp').innerText(), '36', 'calculator keyboard');
  assert.strictEqual(await page.locator('.ngn-key[aria-label="Divide"]').count(), 1, 'symbol keys are named');
  await page.keyboard.press('Escape');
  assert.strictEqual(await page.locator('#ngn-calc').isHidden(), true, 'Escape closes');
  assert.strictEqual(await page.evaluate(() => document.activeElement.className), 'btn ngn-calc-btn', 'focus back on the toggle');

  // 3. Reload: resume or discard.
  await page.reload();
  assert.match(await page.locator('.ngn-resume p').innerText(), /in progress: 0 of 13 items answered, 0:(20:00|19:5\d) left/, 'resume offer');
  await page.locator('.ngn-discard').click();
  assert.strictEqual(await store(SKEY), null, 'discarded');
  assert.strictEqual(await page.locator('.ngn-sim-go').count(), 1, 'back to the start button');

  // 4. A known form: mc, a pretest calc item, the case study, a highlight table.
  const run = {v: 1, exam: 'RN', form: 'demo', items: 9, pos: 0, step: 0, res: {}, elapsed: 0, limit: 20 * 60000, at: Date.now(),
               units: [{t: 'i', id: 'RN-9901'}, {t: 'i', id: 'RN-9914', pre: true}, {t: 'c', id: 'RN-CS-901'}, {t: 'i', id: 'RN-9910'}]};
  await page.evaluate(([k, v]) => localStorage.setItem(k, JSON.stringify(v)), [SKEY, run]);
  await page.reload();
  await page.locator('.ngn-resume-btn').click();
  for (const want of ['Item 1 of 9', 'Item 2 of 9']) {
    assert.strictEqual(await page.locator('.ngn-counter').innerText(), want, want);
    await page.evaluate(answerIn, '.ngn-sim-item');
    const nb = page.locator('.ngn-sim-next');
    assert.strictEqual(await nb.getAttribute('aria-disabled'), 'false', 'Next enabled once answered');
    assert.strictEqual(await page.locator('.ngn-feedback').count(), 0, 'still no feedback');
    await nb.click();
  }
  // Case study, simulation mode: Next instead of Check answer, no feedback, no results table between steps.
  const cs = page.locator('.ngn-case[data-case="RN-CS-901"]');
  await cs.waitFor();
  for (let s = 1; s <= 2; s++) {
    assert.strictEqual(await page.locator('.ngn-counter').innerText(), `Item ${2 + s} of 9`, `counter in case step ${s}`);
    assert.strictEqual(await cs.locator('.ngn-check').innerText(), 'Next', 'case button says Next');
    await page.evaluate(answerIn, '.ngn-case-item');
    await cs.locator('.ngn-check').click();
  }
  assert.strictEqual(await page.locator('.ngn-feedback').count(), 0, 'no case feedback');
  // Reload mid-case: resumes at step 3 of the case.
  let mid = await store(SKEY);
  assert.deepStrictEqual([mid.pos, mid.step, Object.keys(mid.res).length], [2, 2, 4], 'saved mid-case');
  await page.reload();
  assert.match(await page.locator('.ngn-resume p').innerText(), /4 of 9 items answered/, 'resume count');
  await page.locator('.ngn-resume-btn').click();
  await cs.waitFor();
  assert.strictEqual(await page.locator('.ngn-counter').innerText(), 'Item 5 of 9', 'resumed counter');
  assert.match(await cs.locator('.ngn-stephead').innerText(), /Item 3 of 6/i, 'resumed at case step 3');
  for (let s = 3; s <= 6; s++) {
    await page.evaluate(answerIn, '.ngn-case-item');
    if (s === 6) assert.strictEqual(await cs.locator('.ngn-check').innerText(), 'Finish case', 'last case step');
    await cs.locator('.ngn-check').click();
  }
  assert.strictEqual(await page.locator('.ngn-counter').innerText(), 'Item 9 of 9', 'after the case');
  await page.evaluate(answerIn, '.ngn-sim-item');
  assert.strictEqual(await page.locator('.ngn-sim-next').innerText(), 'Finish exam', 'last item');
  await page.locator('.ngn-sim-next').click();

  // 5. Results report.
  await page.locator('.ngn-report').waitFor();
  assert.strictEqual(await page.evaluate(() => document.activeElement.id), 'ngn-report-h', 'focus on the results heading');
  const rep = await page.locator('.ngn-report').innerText();
  assert.match(rep, /You earned \d+ of \d+ points \(\d+ percent\) on the 8 scored items\./, 'total line');
  assert.match(rep, /You answered 9 of 9 items/, 'answered line');
  assert.match(rep, /Pretest-style items \(not in your score\): \d+ of 1 points across 1 item\./, 'pretest apart');
  assert.match(rep, /not a prediction/, 'disclaimer');
  assert.ok(!/chance of passing is|likely to pass|pass probability/i.test(rep.replace(/we do not estimate your chance of passing/, '')), 'no pass prediction');
  const needRows = await page.locator('.ngn-report table').first().locator('tbody th').allInnerTexts();
  assert.ok(needRows.includes('Safety and Infection Prevention and Control') && needRows.includes('Physiological Adaptation'), 'category names');
  const stepRows = await page.locator('.ngn-report table').nth(1).locator('tbody th').allInnerTexts();
  assert.deepStrictEqual(stepRows, ['Recognize cues', 'Analyze cues', 'Prioritize hypotheses', 'Generate solutions', 'Take action', 'Evaluate outcomes'], 'steps');
  assert.strictEqual(await store(SKEY), null, 'finished run cleared');
  const hist = (await store('ptl-history')).filter(h => h.exam === 'ngn-practice-preview');
  assert.strictEqual(hist[hist.length - 1].mode, 'sim-demo', 'history entry');
  const topics = (await store('ptl-topics'))['ngn-practice-preview'];
  assert.strictEqual(Object.values(topics).reduce((a, c) => a + c[1], 0), 8, 'weak-spot tallies for the 8 scored items');

  // 5a. Share your score (#1747): the share row under the report, with the NCLEX line and no score in the URL.
  const sh = await page.evaluate(() => { const row = document.querySelector('.ngn-report .share-row');
    const x = row && row.querySelector('[data-share=x]');
    return row ? {label: row.getAttribute('aria-label'), x: x.getAttribute('href'), n: row.querySelectorAll('[data-share]').length} : null; });
  assert.ok(sh && sh.label === 'Share your score' && sh.n >= 3, 'share row on the practice exam results: ' + JSON.stringify(sh));
  assert.match(new URL(sh.x).searchParams.get('text'), /^I earned \d+% of the points on an? \d+-item NCLEX-(RN|PN) practice exam at passthelicense\.com$/);
  assert.ok(!/\?/.test(new URL(sh.x).searchParams.get('url')), 'shared URL has no query string');

  // 6. Time runs out.
  await page.evaluate(([k, v]) => localStorage.setItem(k, JSON.stringify(v)), [SKEY, Object.assign({}, run, {elapsed: run.limit - 1500})]);
  await page.reload();
  await page.locator('.ngn-resume-btn').click();
  await page.locator('.ngn-timeout').waitFor({timeout: 5000});
  assert.match(await page.locator('.ngn-report').innerText(), /You answered 0 of 9 items/, 'timed out with nothing answered');

  // 7. End exam asks first.
  await page.locator('.ngn-home').click();
  await page.locator('.ngn-sim-go').click();
  await page.locator('.ngn-end').click();
  assert.strictEqual(await page.locator('.ngn-confirm').isVisible(), true, 'confirm shown');
  assert.strictEqual(await page.evaluate(() => document.activeElement.className), 'btn ngn-end-yes', 'focus on the confirm');
  await page.locator('.ngn-end-no').click();
  assert.strictEqual(await page.locator('.ngn-confirm').isHidden(), true, 'keep going');
  await page.locator('.ngn-end').click();
  await page.locator('.ngn-end-yes').click();
  assert.match(await page.locator('.ngn-report').innerText(), /You answered 0 of 13 items/, 'ended early');

  // 8. Topic quiz: practice mode with rationales.
  await page.locator('.ngn-home').click();
  await page.selectOption('#ngn-q-type', 'mc');
  await page.locator('.ngn-quiz-go').click();
  assert.strictEqual(await page.locator('.ngn-counter').innerText(), 'Item 1 of 1', 'one mc sample');
  await page.evaluate(answerIn, '.ngn-quiz .ngn-stage');
  await page.locator('.ngn-quiz .ngn-check').click();
  assert.strictEqual(await page.locator('.ngn-feedback').count(), 1, 'quiz shows feedback');
  await page.locator('.ngn-quiz .ngn-next').click();
  assert.match(await page.locator('.ngn-report').innerText(), /Topic quiz results[\s\S]*on 1 item\./, 'quiz results');
  // GA4 events (#1743): start and complete with a score band, and nothing that identifies answers or items.
  const ga = await page.evaluate(() => (window.dataLayer || []).filter(a => a && a[0] === 'event').map(a => [a[1], a[2]]));
  const qs = ga.filter(e => e[1].test_kind === 'quiz');
  assert.deepStrictEqual(qs.map(e => e[0]), ['practice_test_start', 'practice_test_complete'], 'quiz start and complete events');
  assert.match(qs[1][1].score_band, /^(0-49|50-59|60-69|70-79|80-89|90-100)$/, 'score band');
  ga.forEach(e => assert.deepStrictEqual(Object.keys(e[1]).filter(k => !['exam_id', 'test_mode', 'test_kind', 'question_count', 'score_band'].includes(k)), [], 'only allowed event fields'));
  assert.ok(ga.some(e => e[0] === 'practice_test_start' && /^sim-/.test(e[1].test_kind)), 'sim start event');

  // 9. Case study practice.
  await page.locator('.ngn-home').click();
  await page.locator('.ngn-cases-go').click();
  assert.strictEqual(await page.locator('.ngn-counter').innerText(), 'Case study 1 of 1', 'case practice');
  assert.strictEqual(await page.locator('.ngn-case .ngn-check').innerText(), 'Check answer', 'practice mode case');

  // 10. Phone width: no sideways scroll on the start screen or in a run with the calculator open.
  const p2 = page;
  await p2.evaluate(k => localStorage.removeItem(k), SKEY);
  await p2.setViewportSize({width: 360, height: 740});
  await p2.goto(URL_);
  await p2.locator('.ngn-sim-start').waitFor();
  const over = () => p2.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  assert.ok(await over() <= 0, 'start screen fits 360px');
  await p2.locator('.ngn-sim-go').click();
  await p2.locator('.ngn-calc-btn').click();
  assert.ok(await over() <= 0, `run fits 360px (${await over()})`);

  // 11. Anonymous answer data (#1607): this preview page has no data-ngn-collect, so nothing was sent above.
  //     Mounted with collect on, a finished topic quiz posts one attempt: a fresh 32-hex ID, the exam, the
  //     mode and {id, p, m} per answered item, with no credentials; a second quiz gets a new ID.
  assert.strictEqual(posts.length, 0, 'nothing sent while collection is off');
  await p2.setViewportSize({width: 1280, height: 900});
  await page.route('**/api/responses', r => r.fulfill({status: 200, contentType: 'application/json', body: '{"ok":true}'}));
  const quizWithCollect = async () => {
    await page.goto(URL_);
    await page.locator('.ngn-sim-start').waitFor();
    await page.evaluate(() => {
      const host = document.querySelector('[data-ngn-sim]');
      const data = JSON.parse(document.getElementById(host.getAttribute('data-ngn-sim')).textContent);
      host.textContent = '';
      window.ptlAnalyticsConsent = true;  // CI runs in UTC, which counts as a possible consent region
      window.PTL_NGN_SIM.mount(host, data, {collect: true});
    });
    await page.selectOption('#ngn-q-type', 'mc');
    await page.locator('.ngn-quiz-go').click();
    await page.evaluate(answerIn, '.ngn-quiz .ngn-stage');
    await page.locator('.ngn-quiz .ngn-check').click();
    const sent = page.waitForRequest(r => r.url().includes('/api/responses'));
    await page.locator('.ngn-quiz .ngn-next').click();
    const req = await sent;
    assert.strictEqual(req.method(), 'POST');
    assert.match(req.headers()['content-type'], /^application\/json/);
    assert.ok(!req.headers().cookie, 'no cookies sent');
    return req.postDataJSON();
  };
  const b1 = await quizWithCollect(), b2 = await quizWithCollect();
  assert.deepStrictEqual(Object.keys(b1).sort(), ['attempt', 'exam', 'items', 'mode'], 'only these fields');
  assert.match(b1.attempt, /^[0-9a-f]{32}$/);
  assert.notStrictEqual(b1.attempt, b2.attempt, 'fresh attempt ID per attempt');
  assert.strictEqual(b1.mode, 'quiz');
  assert.strictEqual(b1.items.length, 1);
  assert.deepStrictEqual(Object.keys(b1.items[0]).sort(), ['id', 'm', 'p']);
  assert.ok(b1.items[0].id.startsWith(b1.exam + '-') && b1.items[0].p <= b1.items[0].m, 'item row');
  assert.match(await page.locator('.ngn-report').innerText(), /Topic quiz results/, 'results still shown');

  assert.deepStrictEqual(errors, [], 'no page errors');
  await browser.close();
  console.log('ngn sim browser checks passed');
})().catch(e => { console.error(e); process.exit(1); });
