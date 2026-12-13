// Browser checks for the NCLEX item screens, set 1 (#1565), on the hidden preview page ngn-preview.html.
// Each of the ten types: Check answer stays disabled until the answer rule is met, the response is scored
// by the scoring library (points out of max), the rationale for every option shows, and the controls lock.
// Keyboard paths: radios with Space and arrow keys, highlight toggles with Enter, focus moves to the feedback.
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
  const ctx = await browser.newContext({viewport: {width: 1100, height: 900}});
  await ctx.route('**/*', r => (r.request().url().startsWith(origin) ? r.continue() : r.abort()));
  const page = await ctx.newPage();
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(m.text()); });
  await page.goto(origin + '/ngn-preview.html');
  await page.waitForSelector('.ngn-card');

  const head = await page.content();
  assert.match(head, /<meta name="robots" content="noindex/, 'preview page is noindex');
  assert.strictEqual(await page.locator('.ngn-card').count(), 10, 'ten sample items');
  assert.strictEqual(await page.locator('.ad-slot').count(), 0, 'no ad slots on the preview');

  const card = id => page.locator('.ngn-card', {has: page.locator(`[data-item="${id}"]`)});
  const btn = id => card(id).locator('.ngn-check');
  const disabled = async id => (await btn(id).getAttribute('aria-disabled')) === 'true';
  const check = async id => {
    assert.ok(!(await disabled(id)), id + ' is ready');
    await btn(id).click();
    return card(id).locator('.ngn-points').textContent();
  };
  const whyCount = id => card(id).locator('.ngn-why li').count();

  // 1. Multiple choice: disabled until a pick; full marks; every option's rationale; inputs lock.
  assert.ok(await disabled('RN-9901'));
  await btn('RN-9901').click({force: true});  // aria-disabled stays focusable and says what is missing
  assert.match(await card('RN-9901').locator('.ngn-need').textContent(), /Select an answer/);
  await card('RN-9901').getByLabel('Place the bed in its lowest position', {exact: false}).check();
  assert.match(await check('RN-9901'), /1 of 1 point\./);
  assert.strictEqual(await whyCount('RN-9901'), 4);
  assert.ok(await card('RN-9901').locator('input').first().isDisabled(), 'locked after check');
  assert.strictEqual(await page.evaluate(() => document.activeElement.className), 'ngn-feedback explain ok', 'focus on feedback');

  // 2. SATA, plus/minus: one right and one wrong pick nets 0 of 4.
  await card('RN-9902').getByLabel('Shakiness').check();
  await card('RN-9902').getByLabel('Fruity breath odor').check();
  assert.match(await check('RN-9902'), /0 of 4 points/);
  assert.strictEqual(await whyCount('RN-9902'), 6);
  assert.strictEqual(await card('RN-9902').locator('.ngn-choice.right').count(), 4);
  assert.strictEqual(await card('RN-9902').locator('.ngn-choice.wrong').count(), 1);

  // 3. Select N: the third pick is refused and announced; Check needs exactly 2.
  const sn = card('RN-9903');
  await sn.getByLabel('Restlessness').check();
  assert.ok(await disabled('RN-9903'));
  await sn.getByLabel('Increased heart rate').check();
  await sn.getByLabel('Bradycardia').click();
  assert.strictEqual(await sn.getByLabel('Bradycardia').isChecked(), false, 'pick N+1 refused');
  assert.match(await sn.locator('.ngn-live').textContent(), /only 2/);
  assert.match(await check('RN-9903'), /2 of 2 points/);

  // 4. Matrix MC with the keyboard: Space picks, an arrow key moves within the row; one per row before Check.
  const mm = card('RN-9904');
  await mm.getByLabel('Pulmonary tuberculosis: Airborne').focus();
  await page.keyboard.press('Space');
  assert.ok(await mm.getByLabel('Pulmonary tuberculosis: Airborne').isChecked());
  await page.keyboard.press('ArrowRight');
  assert.ok(await mm.getByLabel('Pulmonary tuberculosis: Droplet').isChecked(), 'arrow key moves within the row');
  await page.keyboard.press('ArrowLeft');
  await mm.getByLabel('Influenza: Droplet').check();
  await mm.getByLabel('Clostridioides difficile infection: Contact').check();
  assert.ok(await disabled('RN-9904'), 'one row still empty');
  assert.match(await mm.locator('.ngn-need').textContent(), /each row/);
  await mm.getByLabel('Measles: Droplet').check();
  assert.match(await check('RN-9904'), /3 of 4 points/);
  assert.strictEqual(await mm.locator('.ngn-units li').count(), 4, 'a line per row');
  assert.strictEqual(await whyCount('RN-9904'), 4);

  // 5. Matrix MR: at least one per column; floored per column.
  const mr = card('RN-9905');
  await mr.getByLabel('Sweating: Hypoglycemia').check();
  assert.ok(await disabled('RN-9905'));
  assert.match(await mr.locator('.ngn-need').textContent(), /each column/);
  await mr.getByLabel('Frequent urination: Hyperglycemia').check();
  await mr.getByLabel('Sweating: Hyperglycemia').check();
  assert.match(await check('RN-9905'), /1 of 4 points/);  // column 1: 1; column 2: 1 - 1 = 0

  // 6. Drop-down cloze: every drop-down filled; a wrong pick shows the correct answer.
  const dc = card('RN-9906');
  await dc.getByLabel('Drop-down 1 of 2').selectOption({label: 'an airborne infection isolation room'});
  assert.ok(await disabled('RN-9906'));
  await dc.getByLabel('Drop-down 2 of 2').selectOption({label: 'a surgical mask'});
  assert.match(await check('RN-9906'), /1 of 2 points/);
  assert.match(await dc.locator('.ngn-tag').nth(1).textContent(), /Correct answer: a fit-tested N95 respirator/);
  assert.strictEqual(await whyCount('RN-9906'), 6);

  // 7. Drop-down table.
  const dt = card('RN-9907');
  assert.strictEqual(await dt.locator('table select').count(), 2);
  await dt.getByLabel('Drop-down 1 of 2').selectOption({label: 'fluid volume excess'});
  await dt.getByLabel('Drop-down 2 of 2').selectOption({label: 'fluid volume deficit'});
  assert.match(await check('RN-9907'), /2 of 2 points/);

  // 8. Drop-down rationale: one point only when both parts are right.
  const dr = card('RN-9908');
  await dr.getByLabel('Drop-down 1 of 2').selectOption({label: 'aspiration'});
  await dr.getByLabel('Drop-down 2 of 2').selectOption({label: 'a reddened area over the sacrum'});
  assert.match(await check('RN-9908'), /0 of 1 point\./);
  assert.match(await dr.locator('.ngn-model').textContent(), /both parts/);

  // 9. Highlight text with the keyboard: Enter toggles aria-pressed; plus/minus.
  const ht = card('RN-9909');
  for (const t of ['Alert and oriented to person only.', 'New weakness of the right arm.', 'Skin warm and dry.']) {
    await ht.getByRole('button', {name: t}).focus();
    await page.keyboard.press('Enter');
    assert.strictEqual(await ht.getByRole('button', {name: t}).getAttribute('aria-pressed'), 'true');
  }
  await ht.getByRole('button', {name: 'Skin warm and dry.'}).click();   // toggles back off
  await ht.getByRole('button', {name: 'Lungs clear.'}).click();
  assert.match(await check('RN-9909'), /1 of 3 points/);  // 2 right - 1 wrong
  assert.strictEqual(await whyCount('RN-9909'), 6);
  await ht.getByRole('button', {name: /Ate all of breakfast/}).click({force: true});
  assert.strictEqual(await ht.getByRole('button', {name: /Ate all of breakfast/}).getAttribute('aria-pressed'), 'false', 'locked');

  // 10. Highlight table: the row's toggle is named by the whole row.
  const hb = card('RN-9910');
  assert.ok(await disabled('RN-9910'));
  await hb.getByRole('button', {name: 'Oxygen saturation, 86% on room air'}).click();
  assert.match(await check('RN-9910'), /1 of 1 point\./);

  // Every form control has an accessible name.
  const unnamed = await page.evaluate(() => [...document.querySelectorAll('.ngn-item input, .ngn-item select, .ngn-item button')]
    .filter(n => !(n.getAttribute('aria-label') || (n.labels && n.labels.length) || n.textContent.trim())).length);
  assert.strictEqual(unnamed, 0, 'every control is named');

  // Phone width: the page does not scroll sideways (wide tables scroll inside their own region).
  await page.setViewportSize({width: 360, height: 800});
  await page.waitForTimeout(300);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  const wide = await page.evaluate(() => [...document.querySelectorAll('body *')].filter(n => n.getBoundingClientRect().right > document.documentElement.clientWidth + 1 && !n.closest('.ngn-scroll')).map(n => n.tagName + '.' + n.className).slice(0, 5));
  assert.ok(overflow <= 0, 'no sideways page scroll at 360px: ' + overflow + ' ' + wide.join(' '));

  assert.deepStrictEqual(errors, []);
  await browser.close();
  console.log('ngn preview browser checks passed');
})().catch(e => { console.error(e); process.exit(1); });
