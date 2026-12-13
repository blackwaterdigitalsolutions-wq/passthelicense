// Browser checks for the NCLEX item screens, sets 1 and 2 and the older formats (#1565, #1566, #1567), on the hidden preview page ngn-preview.html.
// Each of the seventeen types (plus a trend item): Check answer stays disabled until the answer rule is met, the response is scored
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

  // NCLEX legal notices (#1571): the banner shows, and the practice tools wait behind the one-time acknowledgement.
  await page.waitForSelector('#ngn-ack', {state: 'visible'});
  assert.match(await page.locator('.nclex-banner').textContent(), /Educational exam practice only\. Pass the License is not affiliated with or endorsed by NCSBN\./);
  assert.match(await page.locator('#ngn-ack').textContent(), /have not been reviewed by a licensed nurse or other clinician\./);
  assert.ok(await page.locator('[data-ngn]').isHidden(), 'items hidden until acknowledged');
  assert.ok(await page.locator('[data-ngn-case]').isHidden(), 'case hidden until acknowledged');
  assert.match(await page.locator('.nclex-tm').textContent(), /NCLEX\u00ae, NCLEX-RN\u00ae and NCLEX-PN\u00ae are registered trademarks of NCSBN/);
  await page.locator('.ngn-ack-ok').click();
  assert.ok(await page.locator('#ngn-ack').isHidden(), 'acknowledgement closes');
  assert.ok(await page.locator('[data-ngn]').isVisible(), 'items show after I understand');
  await page.reload();
  await page.waitForSelector('.ngn-card');
  assert.ok(await page.locator('#ngn-ack').isHidden(), 'acknowledgement remembered on this device');

  const head = await page.content();
  assert.match(head, /<meta name="robots" content="noindex/, 'preview page is noindex');
  assert.strictEqual(await page.locator('.ngn-card').count(), 18, 'eighteen sample items');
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

  // The line under the rationale and its Report an error form, which posts a question report (#1571).
  const fb1 = card('RN-9901').locator('.ngn-feedback');
  assert.strictEqual(await fb1.locator('.ngn-legal-line').textContent(), 'Practice content, not clinical advice. Report an error.');
  assert.ok(await fb1.locator('.ngn-report').isHidden(), 'report form starts closed');
  let sent = null;
  await page.route('**/api/feedback', r => { sent = r.request().postDataJSON(); return r.fulfill({status: 200, contentType: 'application/json', body: '{"ok":true}'}); });
  await fb1.locator('.ngn-report-open').click();
  assert.strictEqual(await fb1.locator('.ngn-report-open').getAttribute('aria-expanded'), 'true');
  await fb1.locator('.ngn-report-send').click();
  assert.match(await fb1.locator('.ngn-report-status').textContent(), /Describe the problem/);
  await fb1.getByLabel('What is wrong with item RN-9901?', {exact: false}).fill('Test report');
  await fb1.locator('.ngn-report-send').click();
  await fb1.locator('.ngn-report-status', {hasText: 'Report received for item RN-9901.'}).waitFor();
  assert.deepStrictEqual(sent, {rating: 'question report', question_id: 'RN-9901', note: 'Test report', page: '/ngn-preview.html'});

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

  // 11. MR grouping: at least one per group; plus/minus floored per group.
  const mg = card('RN-9911');
  await mg.getByLabel('New crackles in both lung bases').check();
  await mg.getByLabel('New irregular pulse').check();
  assert.ok(await disabled('RN-9911'));
  assert.match(await mg.locator('.ngn-need').textContent(), /each group/);
  await mg.getByLabel('Brisk capillary refill').check();
  await mg.getByLabel('New confusion').check();
  assert.match(await check('RN-9911'), /2 of 3 points/);   // cardiovascular: 1 - 1 = 0
  assert.deepStrictEqual(await mg.locator('.ngn-units li').allTextContents(), ['Respiratory: 1 of 1', 'Cardiovascular: 0 of 1', 'Neurological: 1 of 1']);
  assert.strictEqual(await whyCount('RN-9911'), 9);

  // 12. Drag-and-drop cloze by keyboard: word then blank, blank then word, send back, Escape.
  const dc2 = card('RN-9912');
  const word = (c, t) => c.locator('.ngn-token', {hasText: t});
  const blank = (c, n) => c.locator('.ngn-target').nth(n);
  await word(dc2, 'a diuretic').focus();
  await page.keyboard.press('Enter');
  assert.strictEqual(await word(dc2, 'a diuretic').getAttribute('aria-pressed'), 'true');
  assert.match(await dc2.locator('.ngn-live').textContent(), /Picked "a diuretic"/);
  await blank(dc2, 0).focus();
  await page.keyboard.press('Enter');
  assert.strictEqual(await blank(dc2, 0).getAttribute('aria-label'), 'Blank 1 of 2: a diuretic');
  assert.ok(await word(dc2, 'a diuretic').isHidden(), 'a placed word leaves the list');
  await word(dc2, 'hearing').focus();
  await page.keyboard.press('Space');
  await page.keyboard.press('Escape');
  assert.strictEqual(await word(dc2, 'hearing').getAttribute('aria-pressed'), 'false', 'Escape lets go');
  await blank(dc2, 1).click();                           // target first, then the word
  assert.strictEqual(await blank(dc2, 1).getAttribute('aria-pressed'), 'true');
  await word(dc2, 'hearing').click();
  assert.strictEqual(await blank(dc2, 1).getAttribute('aria-label'), 'Blank 2 of 2: hearing');
  assert.ok(!(await disabled('RN-9912')));
  await blank(dc2, 1).click();                           // a filled blank with nothing held: the word goes back
  assert.strictEqual(await blank(dc2, 1).getAttribute('aria-label'), 'Blank 2 of 2: empty');
  assert.ok(await word(dc2, 'hearing').isVisible());
  assert.ok(await disabled('RN-9912'));
  assert.match(await dc2.locator('.ngn-need').textContent(), /Fill every target/);
  await word(dc2, 'body weight').click();
  await blank(dc2, 1).click();
  assert.match(await check('RN-9912'), /2 of 2 points/);
  assert.strictEqual(await whyCount('RN-9912'), 6);
  await word(dc2, 'hearing').click({force: true});
  assert.strictEqual(await word(dc2, 'hearing').getAttribute('aria-pressed'), 'false', 'locked after check');

  // 13. Drag-and-drop rationale with a mouse drag; a wrong pair scores 0 and shows the right word.
  const dr2 = card('RN-9913');
  await word(dr2, 'respiratory depression').dragTo(blank(dr2, 0));
  assert.strictEqual(await blank(dr2, 0).getAttribute('aria-label'), 'Blank 1 of 2: respiratory depression');
  await word(dr2, 'diarrhea').click();
  await blank(dr2, 1).click();
  assert.match(await check('RN-9913'), /0 of 1 point\./);
  assert.match(await blank(dr2, 1).textContent(), /Correct answer: a low respiratory rate with heavy sedation/);

  // 14. Bow-tie: words only fit their own side; a new word replaces the old one; actions fit either box.
  const bt = card('RN-NGN-9901');
  const put = async (w, i) => { await word(bt, w).click(); await bt.locator('.ngn-target').nth(i).click(); };
  await word(bt, 'Anaphylaxis').click();
  await bt.locator('.ngn-target').nth(0).click();          // an action box
  assert.match(await bt.locator('.ngn-live').textContent(), /does not go in action to take 1 of 2/);
  assert.strictEqual(await bt.locator('.ngn-target').nth(0).getAttribute('aria-label'), 'Action to take 1 of 2: empty');
  await bt.locator('.ngn-target').nth(2).click();          // the condition box (the word is still held)
  await put('Encourage oral fluids', 0);
  await put('Give epinephrine as ordered', 0);             // replaces, oral fluids goes back
  assert.ok(await word(bt, 'Encourage oral fluids').isVisible());
  assert.ok(await disabled('RN-NGN-9901'));
  assert.match(await bt.locator('.ngn-need').textContent(), /Fill all five places/);
  await put('Stop the antibiotic infusion', 1);
  await put('Breathing and airway sounds', 3);
  await put('Blood pressure', 4);
  assert.match(await check('RN-NGN-9901'), /5 of 5 points/);
  assert.strictEqual(await bt.locator('.ngn-target.right').count(), 5);
  assert.strictEqual(await whyCount('RN-NGN-9901'), 14);

  // 15. Calculation: a missing leading zero is flagged as typed; trailing zeros are fine.
  const calc = card('RN-9914');
  const box = calc.getByLabel('Answer (mL)');
  await box.fill('.5');
  assert.strictEqual(await box.getAttribute('aria-invalid'), 'true');
  assert.match(await calc.locator('.ngn-calc-err').textContent(), /leading zero/);
  assert.match(await calc.locator('.ngn-rule').textContent(), /nearest tenth/);
  await box.fill('0.50');
  assert.strictEqual(await box.getAttribute('aria-invalid'), null);
  assert.match(await check('RN-9914'), /1 of 1 point\./);
  assert.ok(await box.isDisabled());

  // 16. Ordered response by keyboard: add every option, move one down three times; focus follows it.
  const ord = card('RN-9915');
  assert.ok(await disabled('RN-9915'));
  for (const o of ['Gloves', 'Gown', 'Mask or respirator', 'Goggles or face shield']) {
    await ord.getByRole('button', {name: `Add ${o} to the order`}).focus();
    await page.keyboard.press('Enter');
  }
  assert.ok(!(await disabled('RN-9915')));
  await ord.getByRole('button', {name: 'Move Gloves down'}).focus();
  for (let i = 0; i < 3; i++) {
    await page.keyboard.press('Enter');
    await page.waitForTimeout(20);
  }
  assert.strictEqual(await page.evaluate(() => document.activeElement.getAttribute('aria-label')), 'Move Gloves up', 'focus stays with the moved option');
  assert.deepStrictEqual(await ord.locator('.ngn-ord .ngn-t').allTextContents(), ['Gown', 'Mask or respirator', 'Goggles or face shield', 'Gloves']);
  assert.match(await ord.locator('.ngn-live').textContent(), /Gloves moved to position 4 of 4/);
  await ord.getByRole('button', {name: 'Take Gown out of the order'}).click();
  assert.ok(await disabled('RN-9915'), 'every option must be placed');
  await ord.getByRole('button', {name: 'Add Gown to the order'}).click();
  for (let i = 0; i < 3; i++) await ord.getByRole('button', {name: 'Move Gown up'}).click();
  assert.match(await check('RN-9915'), /1 of 1 point\./);
  assert.strictEqual(await ord.locator('.ngn-ord.right').count(), 4);
  assert.strictEqual(await ord.getByRole('button', {name: /Move/}).count(), 0, 'read-only after check');

  // 17. Hot spot: a click on the image and the named radio for keyboard users pick the same area.
  const hot = card('RN-9916');
  await hot.locator('.ngn-region[data-id="p1"]').click();
  assert.ok(await hot.getByLabel("Client's right of the sternum, second intercostal space").isChecked());
  await hot.getByLabel("Client's right of the sternum, second intercostal space").focus();
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('ArrowDown');
  assert.ok(await hot.getByLabel("Client's left midclavicular line, fifth intercostal space").isChecked());
  assert.match(await hot.locator('.ngn-region[data-id="p4"]').getAttribute('class'), /picked/);
  assert.match(await hot.locator('.ngn-region[data-id="p4"]').getAttribute('class'), /focus/);
  assert.match(await check('RN-9916'), /1 of 1 point\./);
  assert.match(await hot.locator('.ngn-hot-pick').textContent(), /Correct area: Client's left midclavicular line/);
  assert.ok(await hot.locator('img').evaluate(n => n.complete && n.naturalWidth > 0), 'image loads');

  // 18. Trend item: the exhibit table shows the readings over time above the question.
  const tr = card('RN-NGN-9902');
  assert.strictEqual(await tr.locator('.ngn-exhibit tbody tr').count(), 3);
  for (const o of ['Pulse is rising', 'Blood pressure is falling', 'Urine output is falling', 'Breathing rate is rising']) await tr.getByLabel(o).check();
  assert.match(await check('RN-NGN-9902'), /4 of 4 points/);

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
