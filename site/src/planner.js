/* Pass the License study plan (issue #848). Plain ES5, no network calls.
   The visitor picks an exam and an exam date; this builds a day-by-day schedule from the topics in
   assets/plan-data.js. Nothing leaves the device: the plan settings live in this browser (localStorage).
   The scheduling code at the top is pure (no document access) so scripts/test_planner.cjs can run it in Node.
   Wording rule: a plan is a schedule, never a promise or a readiness verdict. */
(function (root) {
  'use strict';

  var KEY = 'ptl-plan';
  var MISSED_KEY = 'ptl-missed';
  var MAX_DAYS = 365;
  var DAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  /* ---------------------------------------------------------------- dates (local time, DST safe) */
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function ymd(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function parseYmd(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(typeof s === 'string' ? s : '');
    if (!m) return null;
    var d = new Date(+m[1], +m[2] - 1, +m[3]);
    return d.getFullYear() === +m[1] && d.getMonth() === +m[2] - 1 && d.getDate() === +m[3] ? d : null;
  }
  function addDays(d, n) { return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n); }
  function daysBetween(a, b) {
    return Math.round((Date.UTC(b.getFullYear(), b.getMonth(), b.getDate()) - Date.UTC(a.getFullYear(), a.getMonth(), a.getDate())) / 864e5);
  }
  function dayLabel(d) { return DAY_NAMES[d.getDay()] + ', ' + MONTH_NAMES[d.getMonth()] + ' ' + d.getDate(); }
  function plural(n, w) { return (+n).toLocaleString('en-US') + ' ' + w + (n === 1 ? '' : 's'); }

  /* ---------------------------------------------------------------- weakness and sizing */
  // Share of a topic's questions that are in the saved missed list (0 to 1).
  function weakFraction(t) { return t.n > 0 ? Math.min(1, (t.missed || 0) / t.n) : 0; }
  // Study "size" of a topic: its weight, up to 3x when every question in it is currently missed.
  function units(t) { return t.w * (1 + 2 * weakFraction(t)); }

  // Counts missed question IDs per topic for one exam. Missed IDs that belong to other exams are ignored.
  function countMissed(exam, missedIds) {
    var lookup = {}, counts = {}, total = 0, i, j;
    for (i = 0; i < exam.topics.length; i++) {
      counts[exam.topics[i].id] = 0;
      for (j = 0; j < exam.topics[i].ids.length; j++) lookup[exam.topics[i].ids[j]] = exam.topics[i].id;
    }
    for (i = 0; i < missedIds.length; i++) {
      var tid = typeof missedIds[i] === 'string' && Object.prototype.hasOwnProperty.call(lookup, missedIds[i]) ? lookup[missedIds[i]] : null;
      if (tid !== null) { counts[tid]++; total++; }
    }
    return {byTopic: counts, total: total};
  }

  // Splits total days across topics, at least one each, the rest by size (largest remainder, stable on ties).
  function allocate(total, sizes) {
    var n = sizes.length, out = [], sum = 0, i;
    for (i = 0; i < n; i++) { out.push(1); sum += sizes[i]; }
    var extra = total - n;
    if (extra <= 0 || sum <= 0) return out;
    var rem = [], given = 0;
    for (i = 0; i < n; i++) {
      var q = extra * sizes[i] / sum, f = Math.floor(q);
      out[i] += f; given += f; rem.push({i: i, r: q - f});
    }
    rem.sort(function (a, b) { return b.r - a.r || a.i - b.i; });
    for (i = 0; i < extra - given; i++) out[rem[i].i]++;
    return out;
  }

  // Fewer days than topics: keep the order and give each day roughly equal study size, at least one topic a day.
  function chunk(order, days) {
    var out = [], i = 0, left = 0, d;
    order.forEach(function (t) { left += units(t); });
    for (d = 0; d < days; d++) {
      var cur = [], acc = 0, daysLeft = days - d, target = left / daysLeft;
      while (i < order.length) {
        if (cur.length && order.length - i <= daysLeft - 1) break;
        if (cur.length && d < days - 1 && acc + units(order[i]) / 2 > target) break;
        cur.push(order[i]); acc += units(order[i]); i++;
      }
      left -= acc;
      out.push(cur);
    }
    return out;
  }

  /* ---------------------------------------------------------------- the plan */
  // o: {topics:[{id,name,w,n,url,missed}], start:Date, exam:Date, perWeek:5|6|7, examName, examUrl, fcUrl}
  // Returns {error} or {days:[{date,kind,title,items:[{pre,label,url,post}]}], notes:[], counts:{study,rest}}.
  function buildPlan(o) {
    var total = daysBetween(o.start, o.exam);
    if (!(total >= 1)) return {error: 'past'};
    if (total > MAX_DAYS) return {error: 'far'};
    var topics = o.topics.slice(), T = topics.length, i, k;
    if (!T) return {error: 'empty'};
    var perWeek = o.perWeek === 5 || o.perWeek === 6 ? o.perWeek : 7;
    var notes = [];

    // Rest days: none, one, or two a week. The day before the exam is always a study day.
    var kinds = [], study = [];
    for (i = 0; i < total; i++) {
      var off = perWeek === 6 ? i % 7 === 6 : perWeek === 5 ? i % 7 >= 5 : false;
      if (i === total - 1) off = false;
      kinds.push(off ? 'rest' : '');
      if (!off) study.push(i);
    }
    var N = study.length;

    var order = topics.map(function (t, idx) { return {t: t, idx: idx}; });
    order.sort(function (a, b) { return weakFraction(b.t) - weakFraction(a.t) || a.idx - b.idx; });
    var sorted = order.map(function (x) { return x.t; });

    var slots = []; // one entry per study day, filled below
    for (i = 0; i < N; i++) slots.push(null);

    function topicItem(t, first) {
      var miss = t.missed || 0;
      if (first) {
        return {pre: 'Study', label: t.name, url: t.url,
          post: ' (' + plural(t.n, 'practice question') + '). Read each answer and explanation, then take that topic\'s quiz.' +
            (miss ? ' You have ' + plural(miss, 'missed question') + ' here so far.' : '')};
      }
      return {pre: 'Take the', label: t.name, url: t.url, post: ' quiz again and go over what you miss.'};
    }
    function retryItem() {
      return {pre: 'Retry the questions you missed, using the saved missed questions option on the', label: o.examName + ' practice test', url: o.examUrl, post: ' page.'};
    }
    function fcItem(pre) { return o.fcUrl ? {pre: pre || 'Optional: a few', label: 'flashcards', url: o.fcUrl, post: '.'} : null; }

    if (N === 1) {
      var few = sorted.slice(0, 3), its = [];
      few.forEach(function (t) { its.push({pre: 'Skim', label: t.name, url: t.url, post: ' and take its quiz.'}); });
      its.push(retryItem());
      its.push({pre: 'Check your exam appointment time, location and what ID to bring, then stop early and rest.'});
      slots[0] = {kind: 'final', title: 'Final review', items: its};
      notes.push('Your exam is very soon, so this is a single review day. Pick the topics you feel least sure about.');
    } else {
      // Final study day, the day before the exam: light review only.
      var finalItems = [retryItem()];
      var fc = fcItem('Skim the');
      if (fc) finalItems.push(fc);
      finalItems.push({pre: 'Check your exam appointment time, location and what ID to bring. Keep it light, then stop early and rest.'});
      slots[N - 1] = {kind: 'final', title: 'Final review', items: finalItems};

      // Full practice tests: every 7 days counting back from the day before the final review, in the later part of the plan.
      var M = N - 1;
      if (M >= 4) {
        for (k = N - 2; k >= Math.ceil(M * 0.4); k -= 7) {
          slots[k] = {kind: 'practice', title: 'Practice test', items: [
            {pre: 'Take a full-length', label: o.examName + ' practice test', url: o.examUrl, post: ' in Exam mode with the timer on, in one sitting.'},
            {pre: 'Afterwards, go through every question you missed and read its explanation.'}
          ]};
        }
      }
      var free = [];
      for (i = 0; i < N - 1; i++) if (!slots[i]) free.push(i);
      var R = free.length;

      var learnDays, reviewDays;
      if (R >= T) {
        learnDays = Math.min(R, Math.max(T, Math.round(R * 0.7)));
        reviewDays = R - learnDays;
        var counts = allocate(learnDays, sorted.map(units)), pos = 0;
        sorted.forEach(function (t, ti) {
          for (var c = 0; c < counts[ti]; c++) {
            var its2 = [topicItem(t, c === 0)];
            var f2 = fcItem();
            if (f2) its2.push(f2);
            slots[free[pos++]] = {kind: 'learn', title: 'Learn', items: its2};
          }
        });
      } else {
        learnDays = R; reviewDays = 0;
        var groups = chunk(sorted, R);
        groups.forEach(function (g, gi) {
          var its3 = g.map(function (t) { return topicItem(t, true); });
          var f3 = fcItem();
          if (f3) its3.push(f3);
          slots[free[gi]] = {kind: 'learn', title: 'Learn', items: its3};
        });
        notes.push('You have fewer study days than topics, so most days cover more than one topic. Start with the first days\' topics: they are the ones you have missed the most, or the biggest ones.');
      }
      if (reviewDays) {
        var rv = sorted.slice().sort(function (a, b) { return units(b) - units(a); });
        var per = Math.min(3, Math.ceil(T / reviewDays)), rp = 0;
        for (i = 0; i < reviewDays; i++) {
          var its4 = [];
          for (k = 0; k < per; k++) {
            var rt = rv[rp++ % rv.length];
            its4.push({pre: 'Drill', label: rt.name, url: rt.url, post: ': take its quiz and read the explanation for every miss.'});
          }
          its4.push(retryItem());
          slots[free[learnDays + i]] = {kind: 'review', title: 'Review', items: its4};
        }
      }
    }

    // Lay the study days onto the calendar between the rest days.
    var days = [], si = 0, restCount = 0;
    for (i = 0; i < total; i++) {
      var date = ymd(addDays(o.start, i));
      if (kinds[i] === 'rest') {
        restCount++;
        days.push({date: date, kind: 'rest', title: 'Rest day', items: [{pre: 'No studying today. Rest days help what you studied stick.'}]});
      } else {
        var s = slots[si++];
        days.push({date: date, kind: s.kind, title: s.title, items: s.items});
      }
    }
    return {days: days, notes: notes, counts: {study: N, rest: restCount}};
  }

  var api = {buildPlan: buildPlan, countMissed: countMissed, allocate: allocate, chunk: chunk, weakFraction: weakFraction,
             parseYmd: parseYmd, ymd: ymd, addDays: addDays, daysBetween: daysBetween, dayLabel: dayLabel, MAX_DAYS: MAX_DAYS};
  if (typeof module === 'object' && module && module.exports) { module.exports = api; return; }
  root.PTL_PLANNER = api;

  /* ---------------------------------------------------------------- page (browser only) */
  var doc = root.document;
  if (!doc) return;
  var box = doc.querySelector('[data-planner]');
  var DATA = root.PTL_PLAN;
  if (!box || !DATA || !DATA.exams || !DATA.exams.length) return;

  function $(sel) { return box.querySelector(sel); }
  var form = $('[data-plan-form]'), selExam = $('[data-plan-exam]'), inDate = $('[data-plan-date]'), selDays = $('[data-plan-days]');
  var titleEl = null;
  var msg = $('[data-plan-msg]'), out = $('[data-plan-out]'), weakNote = $('[data-plan-weak]');

  function store(fn) { try { return fn(); } catch (e) { return null; } }
  function loadMissed() {
    var a = store(function () { return JSON.parse(localStorage.getItem(MISSED_KEY) || '[]'); });
    return Array.isArray(a) ? a : [];
  }
  function examBySlug(slug) {
    for (var i = 0; i < DATA.exams.length; i++) if (DATA.exams[i].slug === slug) return DATA.exams[i];
    return null;
  }
  // A saved plan is only settings plus a snapshot of missed counts and the days ticked off. Everything shown is
  // rebuilt from the site's own data, so nothing read back from storage is ever used as a link or as text.
  function loadSaved() {
    var d = store(function () { return JSON.parse(localStorage.getItem(KEY) || 'null'); });
    if (!d || d.v !== 1 || !examBySlug(d.exam) || !parseYmd(d.date) || !parseYmd(d.start)) return null;
    if (d.days !== 5 && d.days !== 6 && d.days !== 7) return null;
    var miss = {}, done = {}, k;
    if (d.miss && typeof d.miss === 'object') for (k in d.miss) if (Object.prototype.hasOwnProperty.call(d.miss, k) && typeof d.miss[k] === 'number' && isFinite(d.miss[k]) && d.miss[k] >= 0 && d.miss[k] <= 100000) miss[k] = d.miss[k];
    if (d.done && typeof d.done === 'object') for (k in d.done) if (Object.prototype.hasOwnProperty.call(d.done, k) && parseYmd(k) && d.done[k] === 1) done[k] = 1;
    return {v: 1, exam: d.exam, date: d.date, start: d.start, days: d.days, miss: miss, done: done};
  }
  function save(p) { store(function () { localStorage.setItem(KEY, JSON.stringify(p)); }); }
  function clearSaved() { store(function () { localStorage.removeItem(KEY); }); }

  function topicsFor(exam, missByTopic) {
    return exam.topics.map(function (t) {
      return {id: t.id, name: t.name, w: t.w, n: t.n, url: t.url, ids: t.ids, missed: missByTopic[t.id] || 0};
    });
  }
  function el(tag, cls, text) {
    var n = doc.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }
  function safePath(u) { return typeof u === 'string' && u.charAt(0) === '/' && u.charAt(1) !== '/' ? u : '#'; }
  function say(text, bad) { msg.textContent = text || ''; msg.className = 'plan-msg' + (bad ? ' bad' : ''); }

  function renderWeak(exam) {
    var c = countMissed(exam, loadMissed());
    weakNote.textContent = c.total
      ? plural(c.total, 'missed question') + ' for this exam ' + (c.total === 1 ? 'is' : 'are') + ' saved on this device. Topics where you have missed the most get more days, earlier.'
      : 'No missed questions are saved on this device for this exam yet, so topics are sized by their weight. Take a few practice sets, then rebuild to give your weak topics more time.';
    return c;
  }

  function render(saved) {
    var exam = examBySlug(saved.exam), start = parseYmd(saved.start), examDate = parseYmd(saved.date);
    var plan = buildPlan({topics: topicsFor(exam, saved.miss), start: start, exam: examDate, perWeek: saved.days,
      examName: exam.name, examUrl: exam.url, fcUrl: exam.fc || ''});
    out.textContent = '';
    if (plan.error) { say('That exam date is too soon or too far away. Pick a date from tomorrow to one year out.', true); return; }
    var today = ymd(new Date()), left = daysBetween(new Date(), examDate);

    var head = el('div', 'plan-head');
    // Print-only brand band (hidden on screen): logo, exam name and title.
    var ph = el('div', 'plan-print-head');
    var logo = doc.createElement('img'); logo.className = 'plan-logo'; logo.src = '/assets/logo-dark.svg'; logo.alt = 'Pass the License';
    var phr = el('div', 'plan-print-r');
    phr.appendChild(el('p', 'plan-kicker', exam.name)); phr.appendChild(el('p', 'plan-ptitle', 'Study plan'));
    ph.appendChild(logo); ph.appendChild(phr); head.appendChild(ph);
    var h = el('h2', '', exam.name + ' plan');
    h.id = 'plan-title'; h.tabIndex = -1;
    head.appendChild(h);
    head.appendChild(el('p', 'plan-sum', 'Exam date: ' + dayLabel(examDate) + ', ' + examDate.getFullYear() + '. ' + plural(plan.counts.study, 'study day') +
      (plan.counts.rest ? ' and ' + plural(plan.counts.rest, 'rest day') : '') + ' before it. Tick a day off when you finish it.'));
    plan.notes.forEach(function (n) { head.appendChild(el('p', 'plan-note', n)); });
    var acts = el('div', 'plan-acts');
    var bRebuild = el('button', 'btn ghost', 'Rebuild from today'); bRebuild.type = 'button';
    var bPrint = el('button', 'btn ghost', 'Print plan'); bPrint.type = 'button';
    var bDel = el('button', 'linkbtn', 'Delete my plan'); bDel.type = 'button';
    acts.appendChild(bRebuild); acts.appendChild(bPrint); acts.appendChild(bDel);
    head.appendChild(acts);
    out.appendChild(head);

    var weeks = [], wk;
    plan.days.forEach(function (d, i) {
      if (i % 7 === 0) { wk = el('section', 'plan-week'); weeks.push(wk); wk.appendChild(el('h3', '', 'Week ' + (weeks.length))); wk.list = el('ol', 'plan-days'); wk.appendChild(wk.list); }
      var dt = parseYmd(d.date);
      var li = el('li', 'plan-day plan-' + d.kind + (d.date === today ? ' today' : '') + (d.date < today ? ' past' : ''));
      var top = el('div', 'plan-day-top');
      var lab = el('label', 'plan-check');
      var cb = doc.createElement('input'); cb.type = 'checkbox'; cb.checked = !!saved.done[d.date];
      cb.setAttribute('aria-label', 'Done: ' + dayLabel(dt) + ', ' + d.title);
      cb.addEventListener('change', function () {
        if (cb.checked) saved.done[d.date] = 1; else delete saved.done[d.date];
        save(saved);
      });
      lab.appendChild(cb);
      lab.appendChild(el('span', 'plan-date', dayLabel(dt) + (d.date === today ? ' (today)' : '')));
      top.appendChild(lab);
      top.appendChild(el('span', 'plan-tag', d.title));
      li.appendChild(top);
      var ul = el('ul', 'plan-items');
      d.items.forEach(function (it) {
        var row = el('li');
        if (it.pre) row.appendChild(doc.createTextNode(it.pre + (it.label ? ' ' : '')));
        if (it.label) { var a = el('a', '', it.label); a.href = safePath(it.url); row.appendChild(a); }
        if (it.post) row.appendChild(doc.createTextNode(it.post));
        ul.appendChild(row);
      });
      li.appendChild(ul);
      wk.list.appendChild(li);
    });
    weeks.forEach(function (w) { out.appendChild(w); });
    var last = el('p', 'plan-exam', 'Exam day: ' + dayLabel(examDate) + '. The plan ends the day before.');
    out.appendChild(last);
    out.appendChild(el('p', 'plan-print-foot', 'Built free at passthelicense.com/study-plan. A plan is a schedule, not a guarantee. Practice tests, flashcards and cheat sheets are on the site.'));
    out.hidden = false;

    bRebuild.addEventListener('click', function () { buildFromForm(exam.slug, saved.date, saved.days, saved.done); });
    bPrint.addEventListener('click', function () { root.print(); });
    bDel.addEventListener('click', function () {
      clearSaved(); out.textContent = ''; out.hidden = true; say('Your plan was deleted from this device.'); selExam.focus();
    });
    titleEl = h;
  }

  function buildFromForm(slug, dateStr, perWeek, keepDone) {
    var exam = examBySlug(slug), examDate = parseYmd(dateStr);
    if (!exam) { say('Choose an exam.', true); return; }
    if (!examDate) { say('Enter your exam date.', true); return; }
    var now = new Date(), start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var n = daysBetween(start, examDate);
    if (n < 1) { say('Pick an exam date from tomorrow on.', true); return; }
    if (n > MAX_DAYS) { say('Pick a date within the next year.', true); return; }
    var c = countMissed(exam, loadMissed());
    var done = {};
    if (keepDone) for (var k in keepDone) if (Object.prototype.hasOwnProperty.call(keepDone, k) && k >= ymd(start)) done[k] = 1;
    var saved = {v: 1, exam: slug, date: dateStr, start: ymd(start), days: perWeek, miss: c.byTopic, done: done};
    save(saved);
    say('');
    render(saved);
    if (titleEl) titleEl.focus();
  }

  function setMin() {
    var now = new Date();
    inDate.min = ymd(addDays(now, 1));
    inDate.max = ymd(addDays(now, MAX_DAYS));
  }

  DATA.exams.forEach(function (x) {
    var o = doc.createElement('option'); o.value = x.slug; o.textContent = x.name; selExam.appendChild(o);
  });
  setMin();
  var saved = loadSaved();
  var wanted = '';
  try { var m = /[?&]exam=([a-z0-9-]+)/.exec(root.location.search); if (m) wanted = m[1]; } catch (e) { wanted = ''; }
  if (wanted && examBySlug(wanted)) selExam.value = wanted;
  else if (saved) selExam.value = saved.exam;
  if (saved) { inDate.value = saved.date; selDays.value = String(saved.days); }
  selExam.addEventListener('change', function () { renderWeak(examBySlug(selExam.value)); });
  renderWeak(examBySlug(selExam.value));
  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    buildFromForm(selExam.value, inDate.value, +selDays.value, saved && saved.exam === selExam.value ? saved.done : null);
    saved = loadSaved();
  });
  if (saved && daysBetween(new Date(), parseYmd(saved.date)) >= 1) {
    render(saved);
  } else if (saved) {
    clearSaved(); saved = null;
    say('Your last plan\'s exam date has passed, so it was cleared. Build a new one whenever you are ready.');
  }
  box.querySelector('[data-plan-js]').hidden = false;
  var ns = box.querySelector('[data-plan-nojs]');
  if (ns) ns.hidden = true;
})(typeof window !== 'undefined' ? window : this);
