/* NCLEX practice modes (issue #1569, master plan #1560): full-length simulation and topic quizzes.
 *
 * Simulation: a fixed form built from the test plan blueprint (docs/nclex-research.md section 8), 85 or 150
 * items: content items by client need category, 3 case studies (18 items) and 15 pretest-style items (scored
 * for practice, shown apart and left out of the score). 5-hour clock, on-screen calculator, no back button,
 * forced response (Next stays disabled until the item's answer rule is met), no rationales or other practice
 * aids until the end. Results are a practice readout in the style of NCSBN's Candidate Performance Report:
 * points and percent by client need category and by clinical judgment step. Never a pass prediction.
 *
 * Topic quizzes: 10-25 standalone items filtered by client need, clinical judgment step, item type, body
 * system, or NGN items only; or case-study-only practice. Practice mode: Check answer shows the rationales.
 * Each page is one exam (RN or PN items only), so PN scope comes from the page.
 *
 * Progress stays on this device (no accounts), in the shared keys the other exams use:
 *   ptl-topics[slug][client need] = [items fully right, items seen]  (the "weak spots" box)
 *   ptl-history                     one entry per finished simulation or quiz
 *   ptl-ngn-sim:<slug>              a simulation in progress (resumes after a reload, clock paused while away)
 *
 * Usage:  PTL_NGN_SIM.mount(el, {exam, slug, needs: {code: name}, items, cases, forms?})
 * Needs ngn-score.js, ngn-render.js and ngn-case.js first. Text is set with textContent only. ES5.
 * The pure parts (buildForm, report, filterPool, calcPress) also run under Node for scripts/test_ngn_sim.cjs.
 */
(function (root) {
  'use strict';

  var ORDER = {RN: ['MOC', 'SIPC', 'HPM', 'PSY', 'BCC', 'PPT', 'RRP', 'PA'],
               PN: ['CC', 'SIPC', 'HPM', 'PSY', 'BCC', 'PT', 'RRP', 'PA']};
  // Content items per category at the test plan midpoints, in ORDER (research doc section 8).
  var BLUEPRINT = {RN: {'85': [9, 7, 5, 5, 5, 8, 6, 7], '150': [21, 15, 11, 10, 10, 19, 14, 17]},
                   PN: {'85': [11, 7, 5, 6, 5, 7, 6, 5], '150': [25, 15, 10, 14, 12, 15, 14, 12]}};
  var STEPS = ['recognize_cues', 'analyze_cues', 'prioritize_hypotheses', 'generate_solutions', 'take_action',
               'evaluate_outcomes'];
  var STEP_NAMES = {recognize_cues: 'Recognize cues', analyze_cues: 'Analyze cues',
                    prioritize_hypotheses: 'Prioritize hypotheses', generate_solutions: 'Generate solutions',
                    take_action: 'Take action', evaluate_outcomes: 'Evaluate outcomes'};
  var TYPE_NAMES = {mc: 'Multiple choice', sata: 'Select all that apply', select_n: 'Select N',
                    mr_grouping: 'Grouping', matrix_mc: 'Matrix (one per row)', matrix_mr: 'Matrix (multiple)',
                    dropdown_cloze: 'Drop-down sentence', dropdown_table: 'Drop-down table',
                    dropdown_rationale: 'Drop-down rationale', dnd_cloze: 'Drag-and-drop sentence',
                    dnd_rationale: 'Drag-and-drop rationale', highlight_text: 'Highlight text',
                    highlight_table: 'Highlight table', bowtie: 'Bow-tie', ordered_response: 'Ordered response',
                    calc_fib: 'Calculation', hotspot_image: 'Hot spot'};
  // Item types that only exist on the Next Generation NCLEX (the older formats are mc, sata, ordered, calc, hot spot).
  var NGN_TYPES = {select_n: 1, mr_grouping: 1, matrix_mc: 1, matrix_mr: 1, dropdown_cloze: 1, dropdown_table: 1,
                   dropdown_rationale: 1, dnd_cloze: 1, dnd_rationale: 1, highlight_text: 1, highlight_table: 1,
                   bowtie: 1};
  var BODY_SYSTEMS = {cardiovascular: 'Cardiovascular', respiratory: 'Respiratory', neurological: 'Neurological',
                      gastrointestinal: 'Gastrointestinal', renal_urinary: 'Renal and urinary',
                      endocrine: 'Endocrine', musculoskeletal: 'Musculoskeletal', integumentary: 'Integumentary',
                      hematologic_immune: 'Hematologic and immune', reproductive: 'Reproductive and maternity',
                      sensory: 'Eyes, ears and senses', mental_health: 'Mental health'};
  var QUIZ_SIZES = [10, 15, 20, 25];
  var SIM_MINUTES = 300;

  /* ---------- pure helpers ---------- */

  function rngFrom(seed) {  // mulberry32: a seeded shuffle keeps tests repeatable
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function shuffle(list, rng) {
    var a = list.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(rng() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  function isNgnStandalone(it) { return /-NGN-/.test(it.item_id) || it.item_type === 'highlight_text' || it.item_type === 'highlight_table'; }
  function isNgn(it) { return !!it.case_id || /-NGN-/.test(it.item_id) || NGN_TYPES[it.item_type] === 1; }

  /* The two fixed forms for one exam. */
  function forms(exam) {
    var out = [];
    ['85', '150'].forEach(function (size) {
      var counts = {};
      ORDER[exam].forEach(function (code, i) { counts[code] = BLUEPRINT[exam][size][i]; });
      out.push({id: size, label: size + ' items', counts: counts, cases: 3, pretest: 15,
                minNgn: size === '85' ? 8 : 18, minutes: SIM_MINUTES});
    });
    return out;
  }

  /* Build one form from the bank. Returns {units: [{t: 'i', id, pre} | {t: 'c', id}], items: count, short: [...]}.
     A category the bank cannot fill yet is listed in short (the form is then shorter, never padded). */
  function buildForm(items, cases, form, rng) {
    var stand = items.filter(function (it) { return !it.case_id; });
    var have = {}, taken = {}, content = [], short = [], code;
    items.forEach(function (it) { have[it.item_id] = 1; });
    var quota = {};
    for (code in form.counts) if (Object.prototype.hasOwnProperty.call(form.counts, code)) quota[code] = form.counts[code];
    function take(it) { taken[it.item_id] = 1; content.push(it.item_id); quota[it.client_need]--; }
    // Standalone NGN items first, up to the form's minimum, inside their category's quota.
    var ngnGot = 0, ngn = shuffle(stand.filter(isNgnStandalone), rng);
    for (var i = 0; i < ngn.length && ngnGot < form.minNgn; i++) {
      if (quota[ngn[i].client_need] > 0) { take(ngn[i]); ngnGot++; }
    }
    var pool = shuffle(stand, rng);
    Object.keys(form.counts).forEach(function (c) {
      for (var j = 0; j < pool.length && quota[c] > 0; j++) {
        if (pool[j].client_need === c && !taken[pool[j].item_id]) take(pool[j]);
      }
      if (quota[c] > 0) short.push({kind: 'need', code: c, wanted: form.counts[c], got: form.counts[c] - quota[c]});
    });
    if (ngnGot < form.minNgn) short.push({kind: 'ngn', wanted: form.minNgn, got: ngnGot});
    var pre = pool.filter(function (it) { return !taken[it.item_id]; }).slice(0, form.pretest).map(function (it) { return it.item_id; });
    if (pre.length < form.pretest) short.push({kind: 'pretest', wanted: form.pretest, got: pre.length});
    var full = cases.filter(function (c) {
      return (c.item_ids || []).length === 6 && c.item_ids.every(function (id) { return have[id]; });
    });
    var cs = shuffle(full, rng).slice(0, form.cases);
    if (cs.length < form.cases) short.push({kind: 'cases', wanted: form.cases, got: cs.length});
    var preSet = {};
    pre.forEach(function (id) { preSet[id] = 1; });
    var units = shuffle(content.concat(pre), rng).map(function (id) { return preSet[id] ? {t: 'i', id: id, pre: true} : {t: 'i', id: id}; });
    var singles = units.length;
    for (var k = 0; k < cs.length; k++) {  // case studies spread evenly through the form
      units.splice(Math.round((k + 1) * singles / (cs.length + 1)) + k, 0, {t: 'c', id: cs[k].case_id});
    }
    return {form: form.id, units: units, items: singles + 6 * cs.length, short: short};
  }

  function pct(p, m) { return m ? Math.round(100 * p / m) : 0; }

  /* Results for a finished (or timed-out) form. results: {item_id: {points, max}}; an item with no result scores 0
     of its maximum. Pretest-style items are reported apart and left out of the score. */
  function report(units, results, byId, caseById, exam, maxFn) {
    var scored = [], pretest = [];
    units.forEach(function (u) {
      if (u.t === 'c') (caseById[u.id].item_ids || []).forEach(function (id) { scored.push(id); });
      else (u.pre ? pretest : scored).push(u.id);
    });
    function line(ids) {
      var p = 0, m = 0, done = 0;
      ids.forEach(function (id) {
        var r = results[id];
        if (r) { p += r.points; m += r.max; done++; } else m += maxFn(byId[id]);
      });
      return {n: ids.length, answered: done, points: p, max: m, pct: pct(p, m)};
    }
    var byNeed = ORDER[exam].map(function (code) {
      var o = line(scored.filter(function (id) { return byId[id].client_need === code; }));
      o.code = code;
      return o;
    }).filter(function (o) { return o.n > 0; });
    var byStep = STEPS.map(function (fn) {
      var o = line(scored.filter(function (id) { return byId[id].ncjmm_function === fn; }));
      o.step = fn;
      return o;
    }).filter(function (o) { return o.n > 0; });
    var all = line(scored), pre = line(pretest);
    return {total: all, byNeed: byNeed, byStep: byStep, pretest: pre,
            answered: all.answered + pre.answered, items: scored.length + pretest.length};
  }

  /* Standalone items matching a topic quiz filter {need, step, type, system, ngn}. */
  function filterPool(items, f) {
    f = f || {};
    return items.filter(function (it) {
      return !it.case_id && (!f.need || it.client_need === f.need) && (!f.step || it.ncjmm_function === f.step) &&
        (!f.type || it.item_type === f.type) && (!f.system || it.body_system === f.system) && (!f.ngn || isNgn(it));
    });
  }

  /* On-screen calculator, immediate execution like a basic handheld one. State {disp, acc, op, fresh}. */
  function calcNum(x) {
    if (!isFinite(x)) return 'Error';
    var s = String(parseFloat(x.toPrecision(12)));
    return s.length > 14 ? x.toExponential(6) : s;
  }
  function calcPress(st, key) {
    st = st || {disp: '0', acc: null, op: null, fresh: true};
    var s = {disp: st.disp, acc: st.acc, op: st.op, fresh: st.fresh};
    if (key === 'C') return {disp: '0', acc: null, op: null, fresh: true};
    if (s.disp === 'Error') s = {disp: '0', acc: null, op: null, fresh: true};
    function apply() {
      var a = s.acc, b = parseFloat(s.disp), r = b;
      if (s.op === '+') r = a + b; else if (s.op === '-') r = a - b;
      else if (s.op === '*') r = a * b; else if (s.op === '/') r = b === 0 ? NaN : a / b;
      return calcNum(r);
    }
    if (/^[0-9]$/.test(key)) {
      if (s.fresh) { s.disp = key; s.fresh = false; } else if (s.disp.replace(/[-.]/g, '').length < 12) s.disp = s.disp === '0' ? key : s.disp + key;
    } else if (key === '.') {
      if (s.fresh) { s.disp = '0.'; s.fresh = false; } else if (s.disp.indexOf('.') < 0) s.disp += '.';
    } else if (key === 'back') {
      if (!s.fresh) { s.disp = s.disp.length > 1 && s.disp !== '-0' ? s.disp.slice(0, -1) : '0'; if (s.disp === '-') s.disp = '0'; }
    } else if (key === 'neg') {
      if (s.disp !== '0') s.disp = s.disp.charAt(0) === '-' ? s.disp.slice(1) : '-' + s.disp;
    } else if (key === '+' || key === '-' || key === '*' || key === '/') {
      if (s.op && !s.fresh) s.disp = apply();
      s.acc = parseFloat(s.disp); s.op = s.disp === 'Error' ? null : key; s.fresh = true;
    } else if (key === '=') {
      if (s.op) { s.disp = apply(); s.acc = null; s.op = null; s.fresh = true; }
    }
    return s;
  }

  function clock(ms) {
    var t = Math.max(0, Math.ceil(ms / 1000)), h = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), sec = t % 60;
    return h + ':' + (m < 10 ? '0' : '') + m + ':' + (sec < 10 ? '0' : '') + sec;
  }

  /* ---------- on-device storage (always in try/catch) ---------- */

  function load(k, d) { try { var v = JSON.parse(localStorage.getItem(k) || 'null'); return v == null ? d : v; } catch (e) { return d; } }
  function save(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function localDate() { var d = new Date(); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  function tally(slug, need, ok) {
    var o = load('ptl-topics', {});
    if (!o || typeof o !== 'object' || Array.isArray(o)) o = {};
    var t = o[slug];
    if (!t || typeof t !== 'object' || Array.isArray(t)) t = o[slug] = {};
    var c = Array.isArray(t[need]) && t[need].length === 2 ? t[need] : [0, 0];
    t[need] = [Math.min(c[0] + (ok ? 1 : 0), 9999), Math.min(c[1] + 1, 9999)];
    save('ptl-topics', o);
  }
  // GA4 practice-test events (#1743): exam id, mode, set kind, size and a 10-point score band only. No answers,
  // no question ids, no raw score. gtag applies the page's consent mode (EEA/UK: cookieless until consent).
  function band(p) { if (!(p >= 0)) return ''; if (p >= 90) return '90-100'; if (p < 50) return '0-49'; var b = Math.floor(p / 10) * 10; return b + '-' + (b + 9); }
  function track(name, p) { try { if (typeof window.gtag === 'function') window.gtag('event', name, p); } catch (e) {} }
  function addHistory(slug, p, n, mode) {
    track('practice_test_complete', {exam_id: slug, test_mode: mode.indexOf('sim') === 0 ? 'exam' : 'practice', test_kind: mode, question_count: n, score_band: band(p)});
    var a = load('ptl-history', []);
    if (!Array.isArray(a)) a = [];
    a.push({exam: slug, d: localDate(), pct: p, n: n, mode: mode});
    save('ptl-history', a.slice(-20));
  }

  /* ---------- DOM ---------- */

  function el(tag, attrs, text) {
    var n = document.createElement(tag);
    for (var k in attrs || {}) {
      if (!Object.prototype.hasOwnProperty.call(attrs, k) || attrs[k] == null || attrs[k] === false) continue;
      if (k === 'className') n.className = attrs[k];
      else n.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    }
    if (text != null) n.textContent = String(text);
    return n;
  }
  function add(parent) { for (var i = 1; i < arguments.length; i++) if (arguments[i]) parent.appendChild(arguments[i]); return parent; }
  function option(value, text) { var o = el('option', {value: value}, text); return o; }
  // #1788: put a run's top line just under the sticky header (and any top anchor ad, --ad-top) and move focus to its
  // counter. Starting used to keep the old scroll position, so people landed partway down the item or past it.
  function toTop(line, counter) {
    var head = document.querySelector('header.top');
    var ad = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--ad-top')) || 0;
    var gap = line.getBoundingClientRect().top - (ad + (head ? head.getBoundingClientRect().height : 0) + 8);
    if (Math.abs(gap) > 4) window.scrollTo({top: Math.max(0, window.scrollY + gap), behavior: 'instant'});
    counter.focus({preventScroll: true});
  }
  function plural(n, one, many) { return n + ' ' + (n === 1 ? one : many); }

  /* #1747: the score line a visitor can share. Says what was measured, never pass, fail or readiness (#297).
     kind: 'exam' for a full practice exam, otherwise a topic quiz or case study set. */
  function shareText(exam, pct, n, kind) {
    var name = 'NCLEX-' + exam;
    if (kind === 'exam') {
      var art = /^(8|11$|18$)/.test(String(n)) ? 'an ' : 'a ';
      return 'I earned ' + pct + '% of the points on ' + art + n + '-item ' + name + ' practice exam at passthelicense.com';
    }
    return 'I earned ' + pct + '% of the points on ' + plural(n, name + ' practice item', name + ' practice items') + ' at passthelicense.com';
  }

  function resultTable(caption, head, rows) {
    var tbl = el('table', {className: 'ngn-rtable'}), tr = el('tr');
    add(tbl, el('caption', null, caption));
    head.forEach(function (h) { add(tr, el('th', {scope: 'col'}, h)); });
    add(tbl, add(el('thead'), tr));
    var tb = el('tbody');
    rows.forEach(function (r) {
      var row = add(el('tr'), el('th', {scope: 'row'}, r[0]));
      for (var i = 1; i < r.length; i++) add(row, el('td', null, r[i]));
      add(tb, row);
    });
    add(tbl, tb);
    return add(el('div', {className: 'ngn-scroll', role: 'region', tabindex: '0', 'aria-label': caption}), tbl);
  }

  /* Anonymous answer data for item calibration (issue #1607). Off unless the exam page says so (data-ngn-collect,
     from the exam's collect_responses date in fields.json) and the server's RESPONSES_ENABLED switch is on.
     One request per finished attempt: item ID and points out of the maximum for each answered item, under a
     random attempt ID made fresh here (never stored, never reused). Nothing else about the visitor is sent.
     Skipped when Global Privacy Control or Do Not Track is on, and, where the consent rules may apply
     (ptlConsentRegion), unless consent.js has reported analytics consent (ptlAnalyticsConsent). */
  var RESEARCH_MAX = 160;
  function researchPayload(exam, mode, res, attempt) {
    var items = [];
    Object.keys(res || {}).sort().forEach(function (id) {
      var r = res[id];
      if (items.length >= RESEARCH_MAX || !r || id.slice(0, 3) !== exam + '-') return;
      var p = Math.round(r.points), m = Math.round(r.max);
      if (m >= 1 && p >= 0 && p <= m) items.push({id: id, p: p, m: m});
    });
    return items.length ? {attempt: attempt, exam: exam, mode: mode, items: items} : null;
  }
  function researchAllowed(w) {
    if (!w) return false;
    var n = w.navigator || {};
    if (n.globalPrivacyControl === true || n.doNotTrack === '1' || w.doNotTrack === '1') return false;
    if (w.ptlConsentRegion && w.ptlAnalyticsConsent !== true) return false;
    return true;
  }
  function attemptId(w) {
    var c = w && (w.crypto || w.msCrypto);
    if (!c || typeof c.getRandomValues !== 'function') return null;
    var b = new Uint8Array(16), out = '';
    c.getRandomValues(b);
    for (var i = 0; i < b.length; i++) out += ('0' + b[i].toString(16)).slice(-2);
    return out;
  }

  function mount(host, data, opts) {
    opts = opts || {};
    var R = root.PTL_NGN_RENDER, S = root.PTL_NGN_SCORE, C = root.PTL_NGN_CASE;
    var exam = data.exam, slug = data.slug, needs = data.needs || {};
    var allItems = data.items || [], cases = data.cases || [];
    var byId = {}, caseById = {};
    allItems.forEach(function (it) { byId[it.item_id] = it; });
    cases.forEach(function (c) { caseById[c.case_id] = c; });
    var formList = data.forms || forms(exam);
    var SKEY = 'ptl-ngn-sim:' + slug;
    var now = opts.now || function () { return Date.now(); };
    var wrap = el('div', {className: 'ngn-sim'});
    host.appendChild(wrap);
    var timer = null, topicParam = '';
    try { topicParam = new URLSearchParams(location.search).get('topic') || ''; } catch (e) { topicParam = ''; }

    function needName(code) { return needs[code] || code; }
    function maxOf(it) { return S.maxPoints(it); }
    function stop() { if (timer) { clearInterval(timer); timer = null; } }
    function sendResearch(mode, res) {  // fire and forget (#1607); never blocks or changes the results screen
      if (!opts.collect || typeof fetch !== 'function' || !researchAllowed(root)) return;
      var id = attemptId(root), body = id && researchPayload(exam, mode, res, id);
      if (!body) return;
      try {
        fetch('/api/responses', {method: 'POST', headers: {'Content-Type': 'application/json'}, credentials: 'omit',
                                 keepalive: true, body: JSON.stringify(body)})['catch'](function () {});
      } catch (e) {}
    }

    /* ----- start screen ----- */
    function home(focusSel) {
      stop();
      wrap.textContent = '';
      var simBox = el('section', {className: 'ngn-sim-start', 'aria-labelledby': 'ngn-sim-h'});
      add(simBox, el('h2', {id: 'ngn-sim-h', tabindex: '-1'}, 'Full-length practice exam'),
          el('p', null, 'A 5-hour clock and no going back, like the real exam. Rationales wait until the end.'));
      var saved = loadRun();
      if (saved) {
        var done = countDone(saved);
        add(simBox, add(el('div', {className: 'ngn-resume'}),
          el('p', null, 'You have a practice exam in progress: ' + done + ' of ' + saved.items + ' items answered, ' +
             clock(saved.limit - saved.elapsed) + ' left on the clock.'),
          btn('Resume practice exam', 'btn go ngn-resume-btn', function () { runSim(saved); }),
          btn('Discard it', 'linkbtn ngn-discard', function () { save(SKEY, null); home('#ngn-sim-h'); })));
      } else {
        var fs = el('fieldset', {className: 'ngn-form-pick'});
        add(fs, el('legend', null, 'Length'));
        formList.forEach(function (f, i) {
          var id = 'ngn-form-' + f.id;
          var r = el('input', {type: 'radio', name: 'ngn-form', id: id, value: f.id});
          if (i === 0) r.checked = true;
          add(fs, add(el('div', {className: 'ngn-radio'}), r, el('label', {'for': id}, f.label)));
        });
        var shortNote = el('p', {className: 'ngn-short', 'aria-live': 'polite'});
        fs.addEventListener('change', showShort);
        add(simBox, fs, shortNote, btn('Start practice exam', 'btn go ngn-sim-go', function () {
          var f = pickedForm(), built = buildForm(allItems, cases, f, Math.random);
          if (!built.items) { shortNote.textContent = 'The question bank has no items for this exam yet.'; return; }
          var run = {v: 1, exam: exam, form: f.id, units: built.units, items: built.items, pos: 0, step: 0, res: {},
                     elapsed: 0, limit: f.minutes * 60000, at: now()};
          saveRun(run);
          track('practice_test_start', {exam_id: slug, test_mode: 'exam', test_kind: 'sim-' + f.id, question_count: built.items});
          runSim(run);
        }));
        // The details sit under Start so the button is on a phone's first screen (#1793).
        add(simBox, el('p', {className: 'ngn-form-note'}, 'A fixed form built from the NCLEX test plan: content items in each ' +
          'client need category, 3 case studies and 15 pretest-style items. There is an on-screen calculator, and every item ' +
          'must be answered before Next.'));
        showShort();
      }
      var quiz = quizBox();
      add(wrap, simBox, quiz);
      var f0 = focusSel && wrap.querySelector(focusSel);
      if (f0) f0.focus();

      function pickedForm() {
        var r = simBox.querySelector('input[name="ngn-form"]:checked'), id = r ? r.value : formList[0].id;
        for (var i = 0; i < formList.length; i++) if (formList[i].id === id) return formList[i];
        return formList[0];
      }
      function showShort() {
        if (!shortNote) return;
        var f = pickedForm(), b = buildForm(allItems, cases, f, rngFrom(1));
        var want = 0;
        for (var c in f.counts) if (Object.prototype.hasOwnProperty.call(f.counts, c)) want += f.counts[c];
        want += f.pretest + 6 * f.cases;
        shortNote.textContent = b.items < want ? 'The question bank is still growing: this form will have ' +
          b.items + ' of its ' + want + ' items for now.' : '';
      }
    }

    function btn(text, cls, fn) {
      var b = el('button', {type: 'button', className: cls}, text);
      b.addEventListener('click', fn);
      return b;
    }

    /* ----- topic quiz setup ----- */
    function quizBox() {
      var box = el('section', {className: 'ngn-quiz-start', 'aria-labelledby': 'ngn-quiz-h'});
      add(box, el('h2', {id: 'ngn-quiz-h', tabindex: '-1'}, 'Topic quiz'),
          el('p', null, 'Practice 10 to 25 standalone items on one area, with the rationales after each answer.'));
      var stand = filterPool(allItems, {});
      var grid = el('div', {className: 'ngn-filters'});
      function select(id, label, opts2) {
        var s = el('select', {id: id});
        opts2.forEach(function (o) { add(s, option(o[0], o[1])); });
        add(grid, add(el('div', {className: 'ngn-filter'}), el('label', {'for': id}, label), s));
        return s;
      }
      var present = function (key) { var o = {}; stand.forEach(function (it) { if (it[key]) o[it[key]] = 1; }); return o; };
      var needSel = select('ngn-q-need', 'Client need', [['', 'All categories']].concat(ORDER[exam].map(function (c) { return [c, needName(c)]; })));
      var stepHave = present('ncjmm_function');
      var stepSel = select('ngn-q-step', 'Clinical judgment step', [['', 'Any step']].concat(STEPS.filter(function (s) { return stepHave[s]; }).map(function (s) { return [s, STEP_NAMES[s]]; })));
      var typeHave = present('item_type');
      var typeSel = select('ngn-q-type', 'Item type', [['', 'Any type']].concat(Object.keys(TYPE_NAMES).filter(function (t) { return typeHave[t]; }).map(function (t) { return [t, TYPE_NAMES[t]]; })));
      var sysHave = present('body_system'), sysSel = null;
      if (Object.keys(sysHave).length) {
        sysSel = select('ngn-q-system', 'Body system', [['', 'Any system']].concat(Object.keys(BODY_SYSTEMS).filter(function (s) { return sysHave[s]; }).map(function (s) { return [s, BODY_SYSTEMS[s]]; })));
      }
      var lenSel = select('ngn-q-len', 'Length', QUIZ_SIZES.map(function (n) { return [String(n), n + ' items']; }));
      var ngnBox = el('input', {type: 'checkbox', id: 'ngn-q-ngn'});
      add(grid, add(el('div', {className: 'ngn-filter ngn-check-row'}), ngnBox, el('label', {'for': 'ngn-q-ngn'}, 'Next Generation (NGN) item types only')));
      var count = el('p', {className: 'ngn-count-note', 'aria-live': 'polite'});
      var go = btn('Start topic quiz', 'btn go ngn-quiz-go', function () {
        if (go.getAttribute('aria-disabled') === 'true') return;
        var pool = filterPool(allItems, current());
        runQuiz(shuffle(pool, Math.random).slice(0, parseInt(lenSel.value, 10)));
      });
      function current() {
        return {need: needSel.value, step: stepSel.value, type: typeSel.value, system: sysSel ? sysSel.value : '', ngn: ngnBox.checked};
      }
      function update() {
        var n = filterPool(allItems, current()).length, want = parseInt(lenSel.value, 10);
        count.textContent = n ? plural(n, 'item matches', 'items match') + (n < want ? '; the quiz will use all ' + n + '.' : '.') : 'No items match these choices yet.';
        go.setAttribute('aria-disabled', n ? 'false' : 'true');
      }
      grid.addEventListener('change', update);
      add(box, grid, count, go);
      if (topicParam && ORDER[exam].indexOf(topicParam) >= 0) needSel.value = topicParam;  // a weak-spot link (progress.js)
      update();
      var full = cases.filter(function (c) { return (c.item_ids || []).every(function (id) { return byId[id]; }); });
      if (full.length && C) {
        var cbox = el('div', {className: 'ngn-case-pick'});
        var max = Math.min(3, full.length), choices = [];
        for (var n = 1; n <= max; n++) choices.push([String(n), plural(n, 'case study', 'case studies')]);
        var cs = el('select', {id: 'ngn-q-cases'});
        choices.forEach(function (o) { add(cs, option(o[0], o[1])); });
        add(cbox, el('h3', null, 'Case study practice'),
            el('p', null, 'Six items per case, one for each clinical judgment step, with the client record beside them.'),
            add(el('div', {className: 'ngn-filter'}), el('label', {'for': 'ngn-q-cases'}, 'How many'), cs),
            btn('Start case studies', 'btn go ngn-cases-go', function () {
              runCases(shuffle(full, Math.random).slice(0, parseInt(cs.value, 10)));
            }));
        add(box, cbox);
      }
      return box;
    }

    /* ----- simulation ----- */
    function loadRun() {
      var r = load(SKEY, null);
      if (!r || r.v !== 1 || r.exam !== exam || !Array.isArray(r.units) || !r.units.length || typeof r.res !== 'object' ||
          !isFinite(r.elapsed) || !isFinite(r.limit) || !isFinite(r.pos)) return null;
      for (var i = 0; i < r.units.length; i++) {  // the bank changed since: start over rather than show a broken form
        var u = r.units[i];
        if (u.t === 'c' ? !caseById[u.id] || !caseById[u.id].item_ids.every(function (id) { return byId[id]; }) : !byId[u.id]) return null;
      }
      return r;
    }
    function saveRun(r) { r.at = now(); save(SKEY, r); }
    function countDone(r) { var n = 0; for (var k in r.res) if (Object.prototype.hasOwnProperty.call(r.res, k)) n++; return n; }

    function runSim(run) {
      stop();
      wrap.textContent = '';
      var box = el('section', {className: 'ngn-run', 'aria-label': 'Practice exam'});
      var bar = el('div', {className: 'ngn-bar'});
      var counter = el('p', {className: 'ngn-counter', tabindex: '-1'});
      var clk = el('p', {className: 'ngn-clock'});
      var clkLabel = el('span', {className: 'ngn-clock-label'}, 'Time remaining ');
      var clkVal = el('span', {className: 'ngn-clock-val', role: 'timer', 'aria-label': 'Time remaining'});
      add(clk, clkLabel, clkVal);
      var calcBtn = el('button', {type: 'button', className: 'btn ngn-calc-btn', 'aria-expanded': 'false', 'aria-controls': 'ngn-calc'}, 'Calculator');
      var endBtn = el('button', {type: 'button', className: 'linkbtn ngn-end'}, 'End exam');
      add(bar, counter, clk, calcBtn, endBtn);
      var calc = calcPanel(calcBtn);
      var confirmBox = el('div', {className: 'ngn-confirm', hidden: true});
      add(confirmBox, el('p', null, 'End the exam now? Items you have not answered score 0.'),
          btn('Yes, end the exam', 'btn ngn-end-yes', function () { finish(false); }),
          btn('Keep going', 'linkbtn ngn-end-no', function () { confirmBox.hidden = true; endBtn.focus(); }));
      endBtn.addEventListener('click', function () { confirmBox.hidden = false; confirmBox.querySelector('button').focus(); });
      var live = el('p', {className: 'sr-only', 'aria-live': 'polite'});
      var stage = el('div', {className: 'ngn-stage'});
      add(box, bar, calc.panel, confirmBox, stage, live);
      wrap.appendChild(box);

      var started = now(), base = run.elapsed, warned = {};
      function left() { return run.limit - (base + now() - started); }
      function tick() {
        var ms = left();
        clkVal.textContent = clock(ms);
        var mins = Math.ceil(ms / 60000);
        [60, 30, 10, 5, 1].forEach(function (w) {
          if (mins <= w && !warned[w] && ms > 0 && run.limit > w * 60000) {
            warned[w] = 1;
            live.textContent = plural(w, 'minute', 'minutes') + ' left.';
          }
        });
        if (ms <= 0) finish(true);
      }
      function persist() { run.elapsed = base + now() - started; saveRun(run); }
      timer = setInterval(tick, 1000);
      var onHide = function () { if (document.visibilityState === 'hidden') persist(); };
      document.addEventListener('visibilitychange', onHide);
      tick();
      if (!timer) return;  // already out of time

      function itemNumber() {
        var n = 0;
        for (var i = 0; i < run.pos; i++) n += run.units[i].t === 'c' ? 6 : 1;
        return n + run.step + 1;
      }
      function showCounter(focus) {
        counter.textContent = 'Item ' + itemNumber() + ' of ' + run.items;
        if (focus) toTop(bar, counter);
      }
      function next() {
        run.pos++;
        run.step = 0;
        persist();
        if (run.pos >= run.units.length) { finish(false); return; }
        draw(true);
      }
      function draw(focus) {
        stage.textContent = '';
        var u = run.units[run.pos];
        if (u.t === 'c') {
          var cz = caseById[u.id], prior = [];
          for (var j = 0; j < run.step; j++) {
            var rid = cz.item_ids[j], rr = run.res[rid] || {points: 0, max: maxOf(byId[rid])};
            prior.push({item_id: rid, step: j + 1, points: rr.points, max: rr.max});
          }
          showCounter(false);
          C.mount(stage, cz, cz.item_ids.map(function (id) { return byId[id]; }), {
            sim: true, startStep: run.step, priorResults: prior, focus: focus,
            onStep: function (r) { run.res[r.item_id] = {points: r.points, max: r.max}; run.step = r.step; persist(); showCounter(false); },
            onDone: function () { next(); }
          });
          return;
        }
        var it = byId[u.id];
        showCounter(focus);
        var host2 = el('div', {className: 'ngn-sim-item'});
        var actions = el('div', {className: 'ngn-actions'});
        var nextBtn = el('button', {type: 'button', className: 'btn go ngn-sim-next', 'aria-disabled': 'true'},
                         run.pos + 1 < run.units.length ? 'Next' : 'Finish exam');
        var need = el('p', {className: 'ngn-need'});
        add(actions, nextBtn, need);
        add(stage, host2, actions);
        var view = R.mount(host2, it, {onChange: gate});
        function gate() {
          var r = view.ready();
          nextBtn.setAttribute('aria-disabled', r.ok ? 'false' : 'true');
          need.textContent = r.ok ? '' : r.message;
        }
        nextBtn.addEventListener('click', function () {
          if (nextBtn.getAttribute('aria-disabled') === 'true') { need.textContent = view.ready().message; return; }
          var res = S.score(it, view.response());
          run.res[it.item_id] = {points: res.points, max: res.max};
          next();
        });
        gate();
      }
      function finish(timedOut) {
        stop();
        document.removeEventListener('visibilitychange', onHide);
        run.elapsed = Math.min(run.limit, base + now() - started);
        save(SKEY, null);
        var rep = report(run.units, run.res, byId, caseById, exam, maxOf);
        run.units.forEach(function (u) {  // weak spots: scored items only, answered or not
          var ids = u.t === 'c' ? caseById[u.id].item_ids : (u.pre ? [] : [u.id]);
          ids.forEach(function (id) { var r = run.res[id]; tally(slug, byId[id].client_need, !!r && r.points === r.max); });
        });
        addHistory(slug, rep.total.pct, rep.total.n, 'sim-' + run.form);
        if (run.form === '85' || run.form === '150') sendResearch('sim' + run.form, run.res);
        showSimResults(rep, run, timedOut);
      }
      draw(false);
      toTop(bar, counter);
    }

    function shareRow(text) {  // #1747: share buttons from share.js; nothing when it is not loaded
      var S = root.PTL_SHARE;
      if (!S) return null;
      var row = el('div', {className: 'results-links share-row ngn-share'});
      S.render(row, {text: text, url: S.pageUrl(document, location), exam: slug});
      return row;
    }

    function showSimResults(rep, run, timedOut) {
      wrap.textContent = '';
      var box = el('section', {className: 'ngn-report', 'aria-labelledby': 'ngn-report-h'});
      var h = el('h2', {id: 'ngn-report-h', tabindex: '-1'}, 'Practice exam results');
      add(box, h);
      if (timedOut) add(box, el('p', {className: 'ngn-timeout'}, 'Time ran out. Items you had not reached score 0.'));
      add(box, el('p', {className: 'ngn-total'}, 'You earned ' + rep.total.points + ' of ' + rep.total.max + ' points (' +
                  rep.total.pct + ' percent) on the ' + rep.total.n + ' scored items.'),
          el('p', null, 'You answered ' + rep.answered + ' of ' + rep.items + ' items in ' + clock(run.elapsed) + '.'));
      add(box, resultTable('Performance by client need category', ['Category', 'Items', 'Points', 'Percent'],
        rep.byNeed.map(function (o) { return [needName(o.code), String(o.n), o.points + ' of ' + o.max, o.pct + '%']; })));
      if (rep.byStep.length) {
        add(box, resultTable('Performance by clinical judgment step', ['Step', 'Items', 'Points', 'Percent'],
          rep.byStep.map(function (o) { return [STEP_NAMES[o.step], String(o.n), o.points + ' of ' + o.max, o.pct + '%']; })));
      }
      if (rep.pretest.n) {
        add(box, el('p', {className: 'ngn-pretest'}, 'Pretest-style items (not in your score): ' + rep.pretest.points + ' of ' +
                    rep.pretest.max + ' points across ' + plural(rep.pretest.n, 'item', 'items') + '.'));
      }
      add(box, el('p', {className: 'muted ngn-disclaimer'}, 'This is a practice readout of this form, not a prediction. The ' +
                  'real NCLEX is computer adaptive and decides pass or fail differently, so we do not estimate your chance of passing.'),
          shareRow(shareText(exam, rep.total.pct, /^[0-9]+$/.test(String(run.form)) ? run.form : rep.items, 'exam')),
          btn('Back to practice options', 'btn ngn-home', function () { home('#ngn-sim-h'); }));
      wrap.appendChild(box);
      h.focus();
    }

    /* ----- calculator ----- */
    function calcPanel(toggle) {
      var st = calcPress(null, 'C');
      var panel = el('div', {className: 'ngn-pad', id: 'ngn-calc', role: 'group', 'aria-label': 'Calculator', hidden: true});
      var disp = el('output', {className: 'ngn-pad-disp', 'aria-live': 'polite', 'aria-label': 'Calculator display'}, '0');
      var keys = el('div', {className: 'ngn-pad-keys'});
      var layout = [['C', 'C', 'Clear'], ['back', '\u232b', 'Backspace'], ['neg', '+/-', 'Change sign'], ['/', '\u00f7', 'Divide'],
                    ['7', '7'], ['8', '8'], ['9', '9'], ['*', '\u00d7', 'Multiply'],
                    ['4', '4'], ['5', '5'], ['6', '6'], ['-', '\u2212', 'Subtract'],
                    ['1', '1'], ['2', '2'], ['3', '3'], ['+', '+', 'Add'],
                    ['0', '0'], ['.', '.', 'Decimal point'], ['=', '=', 'Equals']];
      layout.forEach(function (k) {
        var b = el('button', {type: 'button', className: 'ngn-key' + (k[0] === '=' ? ' ngn-key-eq' : ''), 'data-key': k[0], 'aria-label': k[2] || null}, k[1]);
        b.addEventListener('click', function () { press(k[0]); });
        add(keys, b);
      });
      add(panel, disp, keys);
      function press(k) { st = calcPress(st, k); disp.textContent = st.disp; }
      panel.addEventListener('keydown', function (ev) {
        var map = {Enter: '=', '=': '=', Backspace: 'back', Escape: 'esc', Delete: 'C', c: 'C', C: 'C', x: '*'};
        var k = map[ev.key] || (/^[0-9.+\-*/]$/.test(ev.key) ? ev.key : null);
        if (!k) return;
        if (k === '=' && ev.target && ev.target.getAttribute && ev.target.getAttribute('data-key') && ev.key === 'Enter') return;  // Enter on a key presses that key
        ev.preventDefault();
        if (k === 'esc') { show(false); toggle.focus(); return; }
        press(k);
      });
      function show(on) {
        panel.hidden = !on;
        toggle.setAttribute('aria-expanded', on ? 'true' : 'false');
        if (on) panel.querySelector('.ngn-key').focus();
      }
      toggle.addEventListener('click', function () { show(panel.hidden); });
      return {panel: panel};
    }

    /* ----- topic quiz and case practice (practice mode: rationales after each item) ----- */
    function runQuiz(list) {
      stop();
      track('practice_test_start', {exam_id: slug, test_mode: 'practice', test_kind: 'quiz', question_count: list.length});
      wrap.textContent = '';
      var box = el('section', {className: 'ngn-run ngn-quiz', 'aria-label': 'Topic quiz'});
      var counter = el('p', {className: 'ngn-counter', tabindex: '-1'});
      var stage = el('div', {className: 'ngn-stage'});
      var actions = el('div', {className: 'ngn-actions'});
      var checkBtn = el('button', {type: 'button', className: 'btn ngn-check', 'aria-disabled': 'true'}, 'Check answer');
      var nextBtn = el('button', {type: 'button', className: 'btn go ngn-next', hidden: true}, 'Next item');
      var need = el('p', {className: 'ngn-need'});
      add(actions, checkBtn, nextBtn, need);
      add(box, counter, stage, actions, btn('Stop and see results', 'linkbtn ngn-quit', function () { done(); }));
      wrap.appendChild(box);
      var i = 0, view = null, res = {};
      function draw(focus) {
        counter.textContent = 'Item ' + (i + 1) + ' of ' + list.length;
        stage.textContent = '';
        view = R.mount(stage, list[i], {onChange: gate});
        checkBtn.hidden = false;
        nextBtn.hidden = true;
        gate();
        if (focus) toTop(counter, counter);
      }
      function gate() {
        var r = view.ready();
        checkBtn.setAttribute('aria-disabled', r.ok && !view.checked() ? 'false' : 'true');
        need.textContent = view.checked() ? '' : r.message;
      }
      checkBtn.addEventListener('click', function () {
        if (checkBtn.getAttribute('aria-disabled') === 'true') { need.textContent = view.ready().message; return; }
        var r = view.check(), it = list[i];
        res[it.item_id] = {points: r.points, max: r.max};
        tally(slug, it.client_need, r.points === r.max);
        checkBtn.hidden = true;
        nextBtn.hidden = false;
        nextBtn.textContent = i + 1 < list.length ? 'Next item' : 'See results';
        need.textContent = '';
        var fb = stage.querySelector('.ngn-feedback');
        if (fb) fb.focus();
      });
      nextBtn.addEventListener('click', function () {
        if (i + 1 < list.length) { i++; draw(true); } else done();
      });
      function done() {
        var answered = list.filter(function (it) { return res[it.item_id]; });
        if (!answered.length) { home('#ngn-quiz-h'); return; }
        var units = answered.map(function (it) { return {t: 'i', id: it.item_id}; });
        var rep = report(units, res, byId, caseById, exam, maxOf);
        addHistory(slug, rep.total.pct, rep.total.n, 'quiz');
        sendResearch('quiz', res);
        quizResults(rep, 'Topic quiz results', 'items');
      }
      draw(true);
    }

    function runCases(list) {
      stop();
      track('practice_test_start', {exam_id: slug, test_mode: 'practice', test_kind: 'cases', question_count: list.length});
      wrap.textContent = '';
      var box = el('section', {className: 'ngn-run ngn-cases', 'aria-label': 'Case study practice'});
      var counter = el('p', {className: 'ngn-counter', tabindex: '-1'});
      var stage = el('div', {className: 'ngn-stage'});
      add(box, counter, stage);
      wrap.appendChild(box);
      var i = 0, res = {};
      function draw(focus) {
        counter.textContent = 'Case study ' + (i + 1) + ' of ' + list.length;
        stage.textContent = '';
        var cz = list[i];
        C.mount(stage, cz, cz.item_ids.map(function (id) { return byId[id]; }), {
          onStep: function (r) { res[r.item_id] = {points: r.points, max: r.max}; tally(slug, byId[r.item_id].client_need, r.points === r.max); },
          onDone: function () {
            var last = i + 1 >= list.length;
            add(stage, btn(last ? 'See results' : 'Next case study', 'btn go ngn-next-case', function () {
              if (last) {
                var rep = report(list.map(function (c) { return {t: 'c', id: c.case_id}; }), res, byId, caseById, exam, maxOf);
                addHistory(slug, rep.total.pct, rep.total.n, 'cases');
                sendResearch('cases', res);
                quizResults(rep, 'Case study results', 'items');
              } else { i++; draw(true); }
            }));
          }
        });
        if (focus) toTop(counter, counter);
      }
      draw(true);
    }

    function quizResults(rep, title) {
      wrap.textContent = '';
      var box = el('section', {className: 'ngn-report', 'aria-labelledby': 'ngn-report-h'});
      var h = el('h2', {id: 'ngn-report-h', tabindex: '-1'}, title);
      add(box, h, el('p', {className: 'ngn-total'}, 'You earned ' + rep.total.points + ' of ' + rep.total.max + ' points (' +
                     rep.total.pct + ' percent) on ' + plural(rep.total.n, 'item', 'items') + '.'));
      add(box, resultTable('By client need category', ['Category', 'Items', 'Points', 'Percent'],
        rep.byNeed.map(function (o) { return [needName(o.code), String(o.n), o.points + ' of ' + o.max, o.pct + '%']; })));
      if (rep.byStep.length) {
        add(box, resultTable('By clinical judgment step', ['Step', 'Items', 'Points', 'Percent'],
          rep.byStep.map(function (o) { return [STEP_NAMES[o.step], String(o.n), o.points + ' of ' + o.max, o.pct + '%']; })));
      }
      add(box, shareRow(shareText(exam, rep.total.pct, rep.total.n, 'quiz')),
          btn('Back to practice options', 'btn ngn-home', function () { home('#ngn-quiz-h'); }));
      wrap.appendChild(box);
      h.focus();
    }

    home(null);
    if (topicParam && ORDER[exam].indexOf(topicParam) >= 0) {  // after the page layout script has placed everything
      var toQuiz = function () { var h = wrap.querySelector('#ngn-quiz-h'); if (h) { h.focus(); h.scrollIntoView(); } };
      if (document.readyState === 'complete') toQuiz(); else root.addEventListener('load', toQuiz);
    }
    return {element: wrap};
  }

  var api = {mount: mount, forms: forms, shareText: shareText, buildForm: buildForm, report: report, filterPool: filterPool,
             calcPress: calcPress, clock: clock, rngFrom: rngFrom, isNgn: isNgn, ORDER: ORDER, BLUEPRINT: BLUEPRINT,
             BODY_SYSTEMS: BODY_SYSTEMS, researchPayload: researchPayload, researchAllowed: researchAllowed,
             attemptId: attemptId};
  if (typeof module === 'object' && module && module.exports) { module.exports = api; return; }
  root.PTL_NGN_SIM = api;

  /* <div data-ngn-sim="json-script-id"> mounts the practice modes with that JSON ({exam, slug, needs, items, cases, forms?});
     data-ngn-sim="@slug" takes the exam's bank from window.PTL_NGN_DATA[slug] (assets/ngn-<slug>.js, exam pages #1604). */
  function boot() {
    var hosts = document.querySelectorAll('[data-ngn-sim]');
    for (var h = 0; h < hosts.length; h++) {
      var ref = hosts[h].getAttribute('data-ngn-sim') || '', data = null;
      if (ref.charAt(0) === '@') data = (root.PTL_NGN_DATA || {})[ref.slice(1)] || null;
      else { var src = document.getElementById(ref); if (src) data = JSON.parse(src.textContent); }
      if (!data) continue;
      hosts[h].textContent = '';
      mount(hosts[h], data, {collect: hosts[h].getAttribute('data-ngn-collect') === '1'});
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
}(typeof window !== 'undefined' ? window : this));
