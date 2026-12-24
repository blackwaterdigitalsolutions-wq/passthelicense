/* Pass the License: license cost calculator (issue #1754). Plain ES5; nothing is sent or stored.
   assets/license-cost-data.js holds window.PTL_COST, built by site/license_cost.py from the sourced state facts.
   All sums are done there. This file only shows them, and writes every value as text, never as HTML. */
(function (root) {
  'use strict';
  function money(c) {
    var d = Math.floor(c / 100), r = c % 100;
    return '$' + String(d).replace(/\B(?=(\d{3})+$)/g, ',') + (r ? '.' + (r < 10 ? '0' : '') + r : '');
  }
  function span(lo, hi) { return lo === hi ? money(lo) : money(lo) + ' to ' + money(hi); }
  function amount(l) { return l.status === 'ok' ? span(l.lo, l.hi) : l.status === 'none' ? 'Not required' : l.status === 'open' ? 'See details' : 'Not on file'; }
  // "Total" only when every line counts; otherwise it is a floor, and says what is left out.
  function total(s) {
    var left = s.lines.filter(function (l) { return l.status !== 'ok' && l.status !== 'none'; }).map(function (l) { return l.name.toLowerCase(); });
    if (left.length === s.lines.length) return {label: 'Total', value: 'Not on file', left: left};
    return {label: left.length ? 'Total so far' : 'Total', value: left.length ? 'At least ' + money(s.lo) : span(s.lo, s.hi), left: left};
  }
  var api = {money: money, span: span, amount: amount, total: total};
  if (typeof module === 'object' && module && module.exports) { module.exports = api; return; }

  var doc = root.document, box = doc && doc.querySelector('[data-license-cost]'), DATA = root.PTL_COST;
  if (!box || !DATA || !DATA.exams || !DATA.exams.length) return;
  function $(s) { return box.querySelector(s); }
  function el(tag, cls, text) { var n = doc.createElement(tag); if (cls) n.className = cls; if (text) n.appendChild(doc.createTextNode(text)); return n; }
  function link(href, text) { var a = el('a', '', text); a.href = href; if (/^https:/.test(href)) { a.target = '_blank'; a.rel = 'nofollow noopener'; } return a; }
  var selExam = $('[data-cost-exam]'), selState = $('[data-cost-state]'), out = $('[data-cost-out]'), live = $('[data-cost-live]');
  function exam() { return DATA.exams[selExam.selectedIndex] || DATA.exams[0]; }

  function factBlock(f, td) {
    td.appendChild(el('p', 'cost-fact', f.value));
    var p = el('p', 'cost-src', 'Source: '); p.appendChild(link(f.url, f.source)); td.appendChild(p);
  }
  function row(name, value, facts, note, missing, s) {
    var tr = el('tr', missing ? 'cost-missing' : ''), th = el('th', '', name), td = el('td');
    th.scope = 'row'; tr.appendChild(th);
    tr.appendChild(el('td', 'cost-amt', value));
    facts.forEach(function (f) { factBlock(f, td); });
    if (note) td.appendChild(el('p', 'cost-note', note));
    if (missing) {
      var p = el('p', 'cost-fact', facts.length ? 'This page gives no single amount we can add up. Check with ' : 'We have not found an official amount. Check with ');
      p.appendChild(link(s.dept.url, s.dept.name)); p.appendChild(doc.createTextNode('.')); td.appendChild(p);
    }
    tr.appendChild(td); return tr;
  }
  function show(focusless) {
    var x = exam(), s = null, i;
    for (i = 0; i < x.states.length; i++) if (x.states[i].code === selState.value) s = x.states[i];
    while (out.firstChild) out.removeChild(out.firstChild);
    out.hidden = !s; live.textContent = '';
    if (!s) return;
    var t = total(s), head = s.name + ' ' + x.name.toLowerCase() + ' license';
    out.appendChild(el('h2', '', head));
    var sum = el('p', 'cost-total'); sum.appendChild(el('span', '', t.label)); sum.appendChild(el('strong', '', t.value)); out.appendChild(sum);
    if (t.left.length) out.appendChild(el('p', 'plan-note', 'Not in this total: ' + t.left.join(', ') + '.'));
    var tb = el('table', 'cost-table'), cap = el('caption', 'sr-only', 'Costs for a ' + head), hr = el('tr'), body = el('tbody'), thd = el('thead');
    ['Cost', 'Amount', 'Details and source'].forEach(function (h) { var c = el('th', '', h); c.scope = 'col'; hr.appendChild(c); });
    thd.appendChild(hr); tb.appendChild(cap); tb.appendChild(thd);
    s.lines.forEach(function (l) { body.appendChild(row(l.name, amount(l), l.facts, l.note, l.status === 'open' || l.status === 'missing', s)); });
    var e = s.education, no = e.length && /^(not|no longer) required/i.test(e[0].value);
    body.appendChild(row('Pre-licensing course', e.length ? (no ? 'Not required' : 'Price varies') : 'Not on file', e, e.length && !no ? 'Not in the total: each school sets its own price.' : '', !e.length, s));
    if (!e.length) body.lastChild.querySelector('.cost-fact').firstChild.nodeValue = 'We have not found an official answer on whether a course is required. Check with ';
    tb.appendChild(body); out.appendChild(tb);
    var p = el('p', 'muted', 'State facts last checked ' + s.verified + '. ');
    if (s.page) p.appendChild(link(s.page, 'See all ' + s.name + ' exam facts and practice questions'));
    out.appendChild(p);
    if (!focusless) live.textContent = head + '. ' + t.label + ': ' + t.value + '.';
  }
  function fill() {
    var keep = selState.value;
    while (selState.firstChild) selState.removeChild(selState.firstChild);
    var first = el('option', '', 'Choose a state'); first.value = ''; selState.appendChild(first);
    exam().states.forEach(function (s) { var o = el('option', '', s.name); o.value = s.code; selState.appendChild(o); });
    selState.value = keep; if (selState.selectedIndex < 0) selState.value = '';
  }
  DATA.exams.forEach(function (x) { var o = el('option', '', x.name); o.value = x.slug; selExam.appendChild(o); });
  // #exam=life-health&state=TX (or ?exam=...) opens on that answer, so a result can be linked. Only listed values are used.
  var q = {}; (root.location.search.slice(1) + '&' + root.location.hash.slice(1)).split('&').forEach(function (kv) { var i = kv.indexOf('='); if (i > 0) q[kv.slice(0, i)] = kv.slice(i + 1); });
  selExam.value = q.exam || DATA.exams[0].slug; if (selExam.selectedIndex < 0) selExam.selectedIndex = 0;
  fill(); selState.value = (q.state || '').toUpperCase(); if (selState.selectedIndex < 0) selState.value = '';
  selExam.addEventListener('change', function () { fill(); show(); });
  selState.addEventListener('change', function () { show(); });
  $('[data-cost-form]').addEventListener('submit', function (ev) { ev.preventDefault(); show(); });
  $('[data-cost-nojs]').hidden = true; $('[data-cost-js]').hidden = false;
  show(true);
})(typeof window !== 'undefined' ? window : this);
