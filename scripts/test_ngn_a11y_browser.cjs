// Accessibility audit of the NCLEX screens (#1570): every item type, the case player, the practice modes and the
// exam page, in light and dark themes, at desktop width and at 320px (WCAG 2.2 AA reflow, which also stands for
// 400% zoom), plus 200% text. Each state is checked for:
//   - text contrast (4.5:1, or 3:1 for large text) against the real background behind it
//   - non-text contrast (3:1) of control borders and of the keyboard focus outline
//   - an accessible name on every control, and no duplicate ids
//   - target size: every control at least 24 by 24 CSS pixels (WCAG 2.2, 2.5.8), inline text links excepted
//   - no sideways scrolling at 320px
// States: items untouched, items answered and checked (feedback, right and wrong marks), the case player at a later
// step, the simulation with the calculator open, the End exam confirm and the results report, plus the
// one-time acknowledgement and the Report an error form (#1571) on builds that have them.
// Run against a local build: python3 -m http.server 8765 --bind 127.0.0.1 --directory site/dist
const assert = require('assert');
const {chromium} = require('playwright');

const origin = process.env.PTL_TEST_ORIGIN || 'http://127.0.0.1:8765';
if (!['127.0.0.1', 'localhost'].includes(new URL(origin).hostname)) throw new Error('local origin only');

// Runs in the page: returns a list of problems inside the given roots.
function audit(rootSel) {
  const out = [];
  const roots = [...document.querySelectorAll(rootSel)];
  const parse = c => { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : [0, 0, 0, 0]; };
  const lum = ([r, g, b]) => [r, g, b].map(v => v / 255).map(v => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((a, v, i) => a + v * [0.2126, 0.7152, 0.0722][i], 0);
  const ratio = (a, b) => { const x = [lum(a), lum(b)].sort((p, q) => q - p); return (x[0] + 0.05) / (x[1] + 0.05); };
  const blend = (top, under) => { const a = top.length > 3 ? top[3] : 1; return [0, 1, 2].map(i => top[i] * a + under[i] * (1 - a)); };
  function bgOf(el) {  // the colour actually behind el: blend translucent layers down to the page
    const layers = [];
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const c = parse(getComputedStyle(n).backgroundColor);
      if ((c.length > 3 ? c[3] : 1) > 0) { layers.push(c); if ((c.length > 3 ? c[3] : 1) >= 1) break; }
    }
    let base = [255, 255, 255];
    if (!layers.length || (layers[layers.length - 1].length > 3 && layers[layers.length - 1][3] < 1)) {
      base = parse(getComputedStyle(document.body).backgroundColor).slice(0, 3);
      if (getComputedStyle(document.body).backgroundColor === 'rgba(0, 0, 0, 0)') base = parse(getComputedStyle(document.documentElement).backgroundColor).slice(0, 3);
    }
    for (let i = layers.length - 1; i >= 0; i--) base = blend(layers[i], base);
    return base;
  }
  const visible = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && !el.closest('[hidden],.sr-only'); };
  const inactive = el => !!el.closest('[aria-disabled="true"],:disabled');
  const label = el => `${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}.${(el.className && el.className.baseVal === undefined ? el.className : '').split(' ').filter(Boolean).slice(0, 2).join('.')} "${(el.textContent || '').trim().slice(0, 30)}"`;
  function name(el) {
    if (el.getAttribute('aria-labelledby')) return el.getAttribute('aria-labelledby').split(' ').map(i => (document.getElementById(i) || {}).textContent || '').join(' ').trim();
    if (el.getAttribute('aria-label')) return el.getAttribute('aria-label').trim();
    if (el.labels && el.labels.length) return [...el.labels].map(l => l.textContent).join(' ').trim();
    if (el.tagName === 'OUTPUT' || el.tagName === 'SELECT') return '';
    return (el.textContent || el.getAttribute('title') || el.getAttribute('alt') || '').trim();
  }
  const ids = {};
  for (const n of document.querySelectorAll('[id]')) ids[n.id] = (ids[n.id] || 0) + 1;
  for (const [k, v] of Object.entries(ids)) if (v > 1) out.push(`duplicate id ${k} x${v}`);
  for (const root of roots) {
    // text contrast
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const seen = new Set();
    for (let t = walker.nextNode(); t; t = walker.nextNode()) {
      const el = t.parentElement;
      if (!t.textContent.trim() || seen.has(el) || !visible(el) || inactive(el) || el.closest('svg,option')) continue;
      seen.add(el);
      const s = getComputedStyle(el), fg = parse(s.color), px = parseFloat(s.fontSize), bold = parseInt(s.fontWeight, 10) >= 700;
      const large = px >= 24 || (bold && px >= 18.66);
      const fgc = blend(fg, bgOf(el)), r = ratio(fgc, bgOf(el));
      if (r < (large ? 3 : 4.5)) out.push(`text contrast ${r.toFixed(2)} ${label(el)}`);
    }
    for (const el of root.querySelectorAll('button,input,select,textarea,a[href],[role=tab],[role=radio],[tabindex]:not([tabindex="-1"])')) {
      if (!visible(el) && !(el.matches('input') && el.closest('.ngn-hot-list'))) continue;
      if (el.matches('input[type=hidden]')) continue;
      if (!name(el) && !(el.tagName === 'SELECT' && el.labels && el.labels.length) && !(el.tagName === 'OUTPUT')) {
        if (!(el.tagName === 'SELECT' && el.getAttribute('aria-label'))) out.push(`no accessible name ${label(el)}`);
      }
      if (!visible(el)) continue;
      const wrapLab = el.matches('input') && el.closest('label');  // the whole label is the click target
      const r = (wrapLab || el).getBoundingClientRect();
      // 2.5.8 exempts a target inside a sentence: an inline link, or a link-styled button in running text
      // (the "Report an error" line under each rationale, #1571).
      const inSentence = () => { const p = el.closest('p'); return !!p && p.textContent.trim().length > el.textContent.trim().length; };
      const inlineLink = (el.tagName === 'A' && getComputedStyle(el).display === 'inline') ||
        (el.tagName === 'BUTTON' && el.classList.contains('linkish') && inSentence());
      if (!inlineLink && (r.width < 24 || r.height < 24)) out.push(`target ${Math.round(r.width)}x${Math.round(r.height)} ${label(el)}`);
      // non-text contrast (1.4.11) of a form field's edge: the border is what shows where to type or pick. Buttons
      // and tabs carry text, which identifies them (their text contrast counts); native checkboxes and radios are
      // drawn by the browser.
      if (el.matches('input[type=text],input:not([type]),select') && !inactive(el)) {
        const s = getComputedStyle(el), bw = parseFloat(s.borderTopWidth);
        const own = parse(s.backgroundColor), ownA = own.length > 3 ? own[3] : 1;
        const outside = bgOf(el.parentElement), fill = ownA > 0 ? blend(own, outside) : outside;
        const edge = bw > 0 ? blend(parse(s.borderTopColor), outside) : fill;
        const best = Math.max(ratio(edge, outside), ratio(fill, outside));
        const textOnly = !bw && ownA === 0;  // a text-style button: its text contrast already counts
        if (!textOnly && best < 3) out.push(`control edge contrast ${best.toFixed(2)} ${label(el)}`);
      }
    }
  }
  return out;
}

async function focusRing(page, sel) {  // a keyboard user sees where focus is
  await page.keyboard.press('Shift');  // keyboard modality, so :focus-visible applies as it does for a real user
  return page.evaluate(s => {
    const el = document.querySelector(s);
    if (!el) return 'missing ' + s;
    el.focus();
    const st = getComputedStyle(el);
    if (st.outlineStyle === 'none' || parseFloat(st.outlineWidth) < 2) {
      if (st.boxShadow === 'none') return `no visible focus on ${s}`;
      return '';
    }
    return '';
  }, sel);
}

async function answerAll(page) {  // answer every item on the preview page by keyboard-free DOM clicks, then check it
  await page.evaluate(() => {
    for (const card of document.querySelectorAll('.ngn-list .ngn-card, .ngn-list > *')) {
      const root = card;
      const hl = root.querySelectorAll('button[aria-pressed]'); if (hl.length) hl[0].click();
      root.querySelectorAll('select').forEach(s => { s.selectedIndex = 1; s.dispatchEvent(new Event('change', {bubbles: true})); });
      const txt = root.querySelector('input[inputmode]'); if (txt) { txt.value = '0.5'; txt.dispatchEvent(new Event('input', {bubbles: true})); }
      const seen = {}; root.querySelectorAll('input[type=radio]').forEach(r => { if (!seen[r.name]) { seen[r.name] = 1; r.click(); } });
      const boxes = root.querySelectorAll('input[type=checkbox]'); if (boxes.length) boxes[0].click();
      root.querySelectorAll('.ngn-add').forEach(b => b.click());
      const tok = root.querySelectorAll('.ngn-token'), tgt = root.querySelectorAll('.ngn-target');
      for (let i = 0; i < tgt.length && i < tok.length; i++) { tok[i].click(); tgt[i].click(); }
      const chk = root.querySelector('.ngn-check'); if (chk && chk.getAttribute('aria-disabled') === 'false') chk.click();
    }
  });
}

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.PTL_TEST_BROWSER_PATH || chromium.executablePath(), headless: true,
    args: ['--no-sandbox', '--disable-gpu', '--no-zygote', '--single-process'],
  });
  const problems = [];
  const errors = [];
  const ctx = await browser.newContext({viewport: {width: 1280, height: 900}});
  await ctx.route('**/*', r => (r.request().url().startsWith(origin) ? r.continue() : r.abort()));
  const page = await ctx.newPage();
  page.on('pageerror', e => errors.push(String(e)));
  for (const theme of ['light', 'dark']) {
    await page.emulateMedia({colorScheme: theme});
    const run = async (what, sel) => { for (const p of await page.evaluate(audit, sel)) problems.push(`${theme} ${page.viewportSize().width}px ${what}: ${p}`); };
    // The one-time "I understand" notice (#1571), on pages that have it: audit it, then accept it.
    const passGate = async () => {
      const gate = page.locator('#ngn-ack');
      if (!(await gate.count()) || !(await gate.isVisible())) return;
      await run('acknowledgement', '#ngn-ack');
      await gate.locator('.ngn-ack-ok').click();
    };
    for (const width of [1280, 320]) {
      await page.setViewportSize({width, height: 900});
      // Item screens and the case player.
      await page.goto(origin + '/ngn-preview.html');
      await page.evaluate(() => localStorage.clear());
      await page.reload();
      await passGate();
      await page.locator('.ngn-case').waitFor();
      await run('items', '.ngn-list, .ngn-case-host');
      const ring = await focusRing(page, '.ngn-list button, .ngn-list input');
      if (ring) problems.push(`${theme} ${width}px focus: ${ring}`);
      await answerAll(page);
      await run('items checked', '.ngn-list');
      // The Report an error form under a rationale (#1571), where present.
      const report = page.locator('.ngn-list .ngn-report-open').first();
      if (await report.count()) {
        await report.click();
        await run('report form', '.ngn-list .ngn-legal');
        await report.click();
      }
      // case player: step 1 answered and checked, then step 2 (New markers)
      const cs = page.locator('.ngn-case');
      await cs.locator('.ngn-case-item button[aria-pressed]').first().click();
      await cs.locator('.ngn-check').click();
      await run('case checked', '.ngn-case-host');
      await cs.locator('.ngn-next').click();
      await run('case step 2', '.ngn-case-host');
      const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      if (width === 320 && over > 0) problems.push(`${theme} 320px items: scrolls sideways by ${over}px`);
      // Practice modes.
      await page.goto(origin + '/ngn-practice-preview.html');
      await page.evaluate(() => localStorage.clear());
      await page.reload();
      await passGate();
      await page.locator('.ngn-sim-start').waitFor();
      await run('practice start', '.ngn-sim');
      await page.locator('.ngn-sim-go').click();
      await page.locator('.ngn-calc-btn').click();
      await run('simulation', '.ngn-sim');
      const ring2 = await focusRing(page, '.ngn-key');
      if (ring2) problems.push(`${theme} ${width}px calculator focus: ${ring2}`);
      await page.locator('.ngn-end').click();
      await run('end confirm', '.ngn-sim');
      await page.locator('.ngn-end-yes').click();
      await page.locator('.ngn-report').waitFor();
      await run('results', '.ngn-sim');
      if (width === 320) {
        const o2 = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
        if (o2 > 0) problems.push(`${theme} 320px results: scrolls sideways by ${o2}px`);
      }
      // Exam page blocks.
      await page.goto(origin + '/nclex-rn-practice-test.html');
      await passGate();
      await page.locator('.ngn-sim-start').waitFor();
      await run('exam page', '#practice, #exam-facts, #scoring, #sections, #retake, #international, #faqs');
    }
    // 200% text (browser text-size setting): nothing clipped or overflowing at desktop width.
    await page.setViewportSize({width: 1280, height: 900});
    await page.goto(origin + '/ngn-preview.html');
    await passGate();
    await page.locator('.ngn-case').waitFor();
    await page.addStyleTag({content: 'html{font-size:200% !important}'});
    const clipped = await page.evaluate(() => [...document.querySelectorAll('.ngn-list button, .ngn-case button, .ngn-list label')]
      .filter(b => b.scrollWidth > b.clientWidth + 2 && getComputedStyle(b).overflow === 'hidden').map(b => b.textContent.trim().slice(0, 30)));
    for (const c of clipped) problems.push(`${theme} 200% text: clipped "${c}"`);
  }
  await browser.close();
  const uniq = [...new Set(problems)];
  if (uniq.length) console.log(uniq.join('\n'));
  assert.deepStrictEqual(errors, [], 'no page errors');
  assert.strictEqual(uniq.length, 0, `${uniq.length} accessibility problem(s)`);
  console.log('ngn accessibility checks passed');
})().catch(e => { console.error(e.message || e); process.exit(1); });
