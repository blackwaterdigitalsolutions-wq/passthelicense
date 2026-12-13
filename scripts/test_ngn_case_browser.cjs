// Browser checks for the NCLEX case study player (#1568) on the hidden preview page ngn-preview.html.
// The sample case RN-CS-901 runs all six steps: the client record shows only the tab versions each item's
// exhibit_refs names, tabs that are new or updated carry a visible New marker and are announced, the tab bar
// works by keyboard (arrow keys, Home, End), steps advance in NCJMM order with focus on the step heading, and
// the results table gives the points for each step.
// Run against a local build: python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
const assert = require('assert');
const {chromium} = require('playwright');

const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
if (!['127.0.0.1', 'localhost'].includes(new URL(origin).hostname)) throw new Error('local origin only');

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
  await page.goto(origin + '/ngn-preview.html');
  const c = page.locator('.ngn-case[data-case="RN-CS-901"]');
  await c.waitFor();

  const tabs = async () => c.locator('[role="tab"]').evaluateAll(ns => ns.map(n => n.getAttribute('data-tab') + (n.querySelector('.ngn-new') ? '*' : '')));
  const selected = () => c.locator('[role="tab"][aria-selected="true"]').getAttribute('data-tab');
  const panel = () => c.locator('[role="tabpanel"]').innerText();
  const heading = () => c.locator('.ngn-stephead').textContent();
  const check = async () => { await c.locator('.ngn-check').click(); return c.locator('.ngn-points').textContent(); };
  const next = async () => {
    await c.locator('.ngn-next').click();
    assert.ok(await c.locator('.ngn-stephead').evaluate(n => n === document.activeElement), 'focus on the step heading');
  };

  // Step 1: only the tabs it names, no New markers yet, one tab stop.
  assert.strictEqual(await heading(), 'Item 1 of 6: Recognize cues');
  assert.strictEqual(await c.locator('.ngn-steps li[aria-current="step"]').textContent(), 'Recognize cues');
  assert.deepStrictEqual(await tabs(), ["Nurses' Notes", 'Vital Signs', 'Orders']);
  assert.strictEqual(await c.locator('[role="tab"][tabindex="0"]').count(), 1, 'one tab stop');
  assert.match(await panel(), /1100[\s\S]*unsure of the date/);
  assert.doesNotMatch(await panel(), /1130/, 'later notes are not shown yet');

  // Keyboard: arrows, End and Home move between tabs and show them.
  await c.locator('[role="tab"][aria-selected="true"]').focus();
  await page.keyboard.press('ArrowRight');
  assert.strictEqual(await selected(), 'Vital Signs');
  assert.strictEqual(await c.locator('[role="tabpanel"] tbody tr').count(), 2, 'vital signs v2: two rows');
  await page.keyboard.press('End');
  assert.strictEqual(await selected(), 'Orders');
  assert.match(await panel(), /Hypoglycemia protocol/);
  await page.keyboard.press('ArrowRight');
  assert.strictEqual(await selected(), "Nurses' Notes", 'wraps around');
  await page.keyboard.press('Home');
  assert.strictEqual(await selected(), "Nurses' Notes");
  assert.strictEqual(await page.evaluate(() => document.activeElement.getAttribute('role')), 'tab');

  // Step 1 answer: Check answer stays disabled until a pick, then 4 of 4.
  assert.strictEqual(await c.locator('.ngn-check').getAttribute('aria-disabled'), 'true');
  for (const t of ['Client reports feeling shaky.', 'Skin cool and sweaty.', 'Answers questions slowly and is unsure of the date.',
                   'Ate a few bites of breakfast.']) await c.getByRole('button', {name: t}).click();
  assert.match(await check(), /4 of 4 points/);
  assert.strictEqual(await c.locator('.ngn-next').textContent(), 'Next item');
  await next();

  // Step 2: the lab tab appears, marked New, shown first and announced.
  assert.strictEqual(await heading(), 'Item 2 of 6: Analyze cues');
  assert.deepStrictEqual(await tabs(), ["Nurses' Notes", 'Vital Signs', 'Laboratory Results*', 'Orders']);
  assert.strictEqual(await selected(), 'Laboratory Results');
  assert.match(await panel(), /52 mg\/dL/);
  assert.match(await c.locator('[aria-live="polite"]').last().textContent(), /New information in the client record: Laboratory Results/);
  assert.strictEqual(await c.locator('.ngn-steps li.done').count(), 1);
  for (const l of ['Shakiness: Hypoglycemia', 'Cool, sweaty skin: Hypoglycemia', 'Confusion: Hypoglycemia', 'Crackles in the right lower lobe: Pneumonia'])
    await c.getByLabel(l).check();
  assert.match(await check(), /4 of 6 points/);
  await next();

  // Steps 3-5: nothing new in the record, the selected tab is kept.
  assert.deepStrictEqual(await tabs(), ["Nurses' Notes", 'Vital Signs', 'Laboratory Results', 'Orders']);
  await c.getByRole('tab', {name: 'Orders'}).click();
  await c.getByLabel('Drop-down 1 of 2').selectOption({label: 'hypoglycemia'});
  await c.getByLabel('Drop-down 2 of 2').selectOption({label: 'the low fingerstick glucose with new confusion'});
  assert.match(await check(), /1 of 1 point\./);
  await next();
  assert.strictEqual(await selected(), 'Orders', 'selection kept when nothing is new');
  for (const r of ['Give fast-acting carbohydrate by mouth', 'Recheck the fingerstick glucose after the protocol interval'])
    await c.getByLabel(r + ': Indicated').check();
  for (const r of ['Give the next sliding scale insulin dose now', 'Have the client walk to the bathroom alone'])
    await c.getByLabel(r + ': Not indicated').check();
  assert.match(await check(), /4 of 4 points/);
  await next();
  await c.getByLabel('Drop-down 1 of 2').selectOption({label: 'give juice or another fast-acting carbohydrate'});
  await c.getByLabel('Drop-down 2 of 2').selectOption({label: 'wait for the lunch tray'});
  assert.match(await check(), /1 of 2 points/);
  assert.strictEqual(await c.locator('.ngn-next').textContent(), 'Next item');
  await next();

  // Step 6: three tabs updated to a later version, Orders unchanged.
  assert.strictEqual(await heading(), 'Item 6 of 6: Evaluate outcomes');
  assert.deepStrictEqual(await tabs(), ["Nurses' Notes*", 'Vital Signs*', 'Laboratory Results*', 'Orders']);
  assert.strictEqual(await selected(), "Nurses' Notes");
  assert.match(await panel(), /1130[\s\S]*shakiness is gone/);
  for (const o of ['Alert and oriented', 'Skin dry', 'Fingerstick glucose above the protocol threshold', 'Pulse lower than at 1100'])
    await c.getByLabel(o).check();
  assert.match(await check(), /4 of 4 points/);
  assert.strictEqual(await c.locator('.ngn-next').textContent(), 'See results');
  await c.locator('.ngn-next').click();

  // Results: a row per step, the total, focus on the results.
  const res = c.locator('.ngn-results');
  assert.ok(await res.isVisible());
  assert.ok(await res.evaluate(n => n === document.activeElement), 'focus on the results');
  assert.strictEqual(await res.locator('tbody tr').count(), 6);
  assert.deepStrictEqual(await res.locator('tbody td:last-child').allTextContents(),
    ['4 of 4', '4 of 6', '1 of 1', '4 of 4', '1 of 2', '4 of 4']);
  assert.match(await res.locator('.ngn-total').textContent(), /18 of 21 points across the 6 items/);
  assert.strictEqual(await c.locator('.ngn-next').isVisible(), false);

  // Phone width: record above the item, no sideways page scroll.
  await page.setViewportSize({width: 360, height: 800});
  await page.waitForTimeout(200);
  const box = await c.locator('.ngn-record').boundingBox(), pane = await c.locator('.ngn-pane').boundingBox();
  assert.ok(box.y + box.height <= pane.y + 1, 'stacked on phones');
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  assert.ok(overflow <= 0, 'no sideways page scroll at 360px: ' + overflow);

  assert.deepStrictEqual(errors, []);
  await browser.close();
  console.log('ngn case browser checks passed');
})().catch(e => { console.error(e); process.exit(1); });
