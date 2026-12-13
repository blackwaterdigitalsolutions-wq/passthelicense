/* NCLEX case study player (issue #1568, master plan #1560).
 *
 * Plays one case study: the client record on the left (named tabs, each a list of time-stamped text blocks or
 * tables) and the current item on the right, scrolling separately on wide screens and stacked on phones.
 * Six items in order, one per clinical judgment (NCJMM) step. Each item's exhibit_refs decides which tabs show
 * and at which version; a tab that is new, or has a later version than at the step before, carries a visible
 * "New" marker and is announced. Practice mode: Check answer, then Next item; after step 6 a results table
 * gives the points for each step.
 *
 * Usage:  PTL_NGN_CASE.mount(el, caseStudy, items, {onDone: function (results) {...}})
 * Simulation mode (#1569): opts.sim = true scores each item silently on Next (no feedback, no results table),
 * opts.onStep(result) hears each scored step, and opts.startStep with opts.priorResults resumes a saved case.
 * Needs ngn-score.js and ngn-render.js first. Text is set with textContent only. ES5.
 *
 * The client record tab bar follows the ARIA tabs pattern: one Tab stop, arrow keys / Home / End move between
 * tabs and show them (automatic activation), and the panel is focusable so a keyboard user can scroll it.
 */
(function (root) {
  'use strict';

  var STEP_NAMES = {
    recognize_cues: 'Recognize cues', analyze_cues: 'Analyze cues', prioritize_hypotheses: 'Prioritize hypotheses',
    generate_solutions: 'Generate solutions', take_action: 'Take action', evaluate_outcomes: 'Evaluate outcomes'
  };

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
  function safeId(s) { return String(s).replace(/[^A-Za-z0-9_-]/g, '_'); }

  /* Which tab versions one step shows, in the case's tab order: [{tab, version, isNew}]. */
  function tabsForStep(caseStudy, items, step) {
    var order = [], seen = {}, i;
    for (i = 0; i < (caseStudy.tabs || []).length; i++) {
      var name = caseStudy.tabs[i].tab;
      if (!seen[name]) { seen[name] = 1; order.push(name); }
    }
    function refs(s) {
      var out = {}, r = (items[s] && items[s].exhibit_refs) || [];
      for (var j = 0; j < r.length; j++) out[r[j].tab] = r[j].version;
      return out;
    }
    var now = refs(step), before = step > 0 ? refs(step - 1) : null, list = [];
    for (i = 0; i < order.length; i++) {
      var t = order[i];
      if (now[t] == null) continue;
      list.push({tab: t, version: now[t], isNew: !!before && (before[t] == null || now[t] > before[t])});
    }
    return list;
  }

  function tabData(caseStudy, name, version) {
    for (var i = 0; i < (caseStudy.tabs || []).length; i++) {
      var t = caseStudy.tabs[i];
      if (t.tab === name && t.version === version) return t;
    }
    return null;
  }

  function entryNode(entry) { return root.PTL_NGN_RENDER.entryNode(entry); }  // shared with item exhibits (#1567)

  function mount(host, caseStudy, itemList, opts) {
    opts = opts || {};
    var R = root.PTL_NGN_RENDER;
    var byId = {}, i;
    for (i = 0; i < itemList.length; i++) byId[itemList[i].item_id] = itemList[i];
    var items = [];
    for (i = 0; i < (caseStudy.item_ids || []).length; i++) if (byId[caseStudy.item_ids[i]]) items.push(byId[caseStudy.item_ids[i]]);
    var base = 'ngn-case-' + safeId(caseStudy.case_id);
    var sim = !!opts.sim, S = root.PTL_NGN_SCORE;
    var step = Math.max(0, Math.min((opts.startStep | 0), items.length - 1)), view = null, selected = null;
    var results = (opts.priorResults || []).slice(0, step);

    var wrap = el('section', {className: 'ngn-case', 'aria-labelledby': base + '-title', 'data-case': caseStudy.case_id});
    var head = el('div', {className: 'ngn-case-head'});
    add(head, el('h2', {id: base + '-title', className: 'ngn-case-title'}, caseStudy.title),
        el('p', {className: 'ngn-case-meta'}, caseStudy.setting + '. ' + caseStudy.client_summary));
    var steps = el('ol', {className: 'ngn-steps', 'aria-label': 'Case progress'});
    var stepNodes = [];
    for (i = 0; i < items.length; i++) {
      var li = el('li', null, STEP_NAMES[items[i].ncjmm_function] || ('Step ' + (i + 1)));
      stepNodes.push(li);
      add(steps, li);
    }
    add(head, steps);

    var record = el('div', {className: 'ngn-record', role: 'region', 'aria-label': 'Client record'});
    var tablist = el('div', {className: 'ngn-tabs', role: 'tablist', 'aria-label': 'Client record tabs'});
    var panel = el('div', {className: 'ngn-panel', role: 'tabpanel', id: base + '-panel', tabindex: '0'});
    add(record, el('h3', {className: 'ngn-record-h'}, 'Client record'), tablist, panel);

    var pane = el('div', {className: 'ngn-pane'});
    var stepHead = el('h3', {className: 'ngn-stephead', tabindex: '-1'});
    var itemHost = el('div', {className: 'ngn-case-item'});
    var live = el('p', {className: 'sr-only', 'aria-live': 'polite'});
    var actions = el('div', {className: 'ngn-actions'});
    var checkBtn = el('button', {type: 'button', className: 'btn ngn-check', 'aria-disabled': 'true'}, sim ? 'Next' : 'Check answer');
    var nextBtn = el('button', {type: 'button', className: 'btn go ngn-next', hidden: true}, 'Next item');
    var need = el('p', {className: 'ngn-need'});
    add(actions, checkBtn, nextBtn, need);
    add(pane, stepHead, itemHost, actions, live);

    var split = add(el('div', {className: 'ngn-split'}), record, pane);
    var resultsBox = el('div', {className: 'ngn-results', hidden: true, tabindex: '-1'});
    add(wrap, head, split, resultsBox);
    host.appendChild(wrap);

    var tabButtons = [];
    function showTab(name, focus) {
      selected = name;
      for (var j = 0; j < tabButtons.length; j++) {
        var b = tabButtons[j], on = b.getAttribute('data-tab') === name;
        b.setAttribute('aria-selected', on ? 'true' : 'false');
        b.tabIndex = on ? 0 : -1;
        if (on) {
          panel.setAttribute('aria-labelledby', b.id);
          if (focus) b.focus();
        }
      }
      var shown = tabsForStep(caseStudy, items, step), version = null;
      for (j = 0; j < shown.length; j++) if (shown[j].tab === name) version = shown[j].version;
      var data = tabData(caseStudy, name, version);
      panel.textContent = '';
      var entries = (data && data.entries) || [];
      for (j = 0; j < entries.length; j++) add(panel, entryNode(entries[j]));
      panel.scrollTop = 0;
    }
    function drawTabs() {
      var shown = tabsForStep(caseStudy, items, step), fresh = [], keep = false, first = null;
      tablist.textContent = '';
      tabButtons = [];
      for (var j = 0; j < shown.length; j++) {
        var s = shown[j];
        var b = el('button', {type: 'button', role: 'tab', id: base + '-tab-' + safeId(s.tab), 'aria-controls': panel.id,
                              'data-tab': s.tab, className: 'ngn-tab' + (s.isNew ? ' is-new' : '')});
        add(b, el('span', null, s.tab));
        if (s.isNew) { add(b, el('span', {className: 'ngn-new'}, 'New')); fresh.push(s.tab); }
        b.addEventListener('click', function () { showTab(this.getAttribute('data-tab'), false); });
        b.addEventListener('keydown', onTabKey);
        tabButtons.push(b);
        add(tablist, b);
        if (s.tab === selected) keep = true;
        if (first === null) first = s.tab;
      }
      showTab(fresh.length ? fresh[0] : (keep ? selected : first), false);
      return fresh;
    }
    function onTabKey(ev) {
      var idx = tabButtons.indexOf(ev.currentTarget), to = null;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') to = (idx + 1) % tabButtons.length;
      else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') to = (idx - 1 + tabButtons.length) % tabButtons.length;
      else if (ev.key === 'Home') to = 0;
      else if (ev.key === 'End') to = tabButtons.length - 1;
      if (to === null) return;
      ev.preventDefault();
      showTab(tabButtons[to].getAttribute('data-tab'), true);
    }

    function gate() {
      var r = view.ready();
      checkBtn.setAttribute('aria-disabled', r.ok && !view.checked() ? 'false' : 'true');
      need.textContent = view.checked() ? '' : r.message;
    }
    function drawStep(focus) {
      var it = items[step];
      for (var j = 0; j < stepNodes.length; j++) {
        stepNodes[j].className = j < step ? 'done' : (j === step ? 'current' : '');
        if (j === step) stepNodes[j].setAttribute('aria-current', 'step'); else stepNodes[j].removeAttribute('aria-current');
      }
      stepHead.textContent = 'Item ' + (step + 1) + ' of ' + items.length + ': ' + (STEP_NAMES[it.ncjmm_function] || '');
      var fresh = drawTabs();
      itemHost.textContent = '';
      view = R.mount(itemHost, it, {onChange: gate});
      checkBtn.hidden = false;
      if (sim) checkBtn.textContent = step + 1 < items.length ? 'Next' : 'Finish case';
      nextBtn.hidden = true;
      gate();
      live.textContent = fresh.length ? 'New information in the client record: ' + fresh.join(', ') + '.' : '';
      if (focus) stepHead.focus();
    }

    checkBtn.addEventListener('click', function () {
      if (checkBtn.getAttribute('aria-disabled') === 'true') { need.textContent = view.ready().message; return; }
      var res = sim ? S.score(items[step], view.response()) : view.check();
      results[step] = {item_id: items[step].item_id, step: step + 1, ncjmm_function: items[step].ncjmm_function,
                       item_type: items[step].item_type, points: res.points, max: res.max};
      if (opts.onStep) opts.onStep(results[step]);
      if (sim) {
        if (step + 1 < items.length) { step++; drawStep(true); return; }
        checkBtn.setAttribute('aria-disabled', 'true');
        if (opts.onDone) opts.onDone(summary());
        return;
      }
      checkBtn.hidden = true;
      nextBtn.hidden = false;
      nextBtn.textContent = step + 1 < items.length ? 'Next item' : 'See results';
      need.textContent = '';
      var fb = itemHost.querySelector('.ngn-feedback');
      if (fb) fb.focus();
    });
    nextBtn.addEventListener('click', function () {
      if (step + 1 < items.length) { step++; drawStep(true); return; }
      showResults();
    });

    function showResults() {
      nextBtn.hidden = true;
      resultsBox.textContent = '';
      var total = 0, max = 0;
      var tbl = el('table', {className: 'ngn-rtable'}), headRow = el('tr');
      var cols = ['Item', 'Clinical judgment step', 'Points'];
      for (var j = 0; j < cols.length; j++) add(headRow, el('th', {scope: 'col'}, cols[j]));
      add(tbl, add(el('thead'), headRow));
      var tb = el('tbody');
      for (j = 0; j < results.length; j++) {
        var r = results[j];
        total += r.points; max += r.max;
        add(tb, add(el('tr'), el('th', {scope: 'row'}, String(r.step)), el('td', null, STEP_NAMES[r.ncjmm_function] || ''),
                    el('td', null, r.points + ' of ' + r.max)));
      }
      add(tbl, tb);
      add(resultsBox, el('h3', null, 'Case results'),
          el('p', {className: 'ngn-total'}, 'You earned ' + total + ' of ' + max + ' points across the ' + results.length + ' items.'),
          add(el('div', {className: 'ngn-scroll', role: 'region', tabindex: '0', 'aria-label': 'Case results'}), tbl));
      resultsBox.hidden = false;
      resultsBox.focus();
      if (opts.onDone) opts.onDone(summary());
    }
    function summary() {
      var t = 0, m = 0;
      for (var j = 0; j < results.length; j++) { t += results[j].points; m += results[j].max; }
      return {points: t, max: m, steps: results.slice()};
    }

    drawStep(!!opts.focus);
    return {
      step: function () { return step; },
      results: function () { return results.slice(); },
      element: wrap
    };
  }

  var api = {mount: mount, tabsForStep: tabsForStep, STEP_NAMES: STEP_NAMES};
  if (typeof module === 'object' && module && module.exports) { module.exports = api; return; }
  root.PTL_NGN_CASE = api;

  /* Preview page: <div data-ngn-case="json-script-id"> plays the case in that JSON ({case, case_items}). */
  function boot() {
    var hosts = document.querySelectorAll('[data-ngn-case]');
    for (var h = 0; h < hosts.length; h++) {
      var src = document.getElementById(hosts[h].getAttribute('data-ngn-case'));
      if (!src) continue;
      var d = JSON.parse(src.textContent);
      if (d.case) mount(hosts[h], d.case, d.case_items || []);
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
}(typeof window !== 'undefined' ? window : this));
