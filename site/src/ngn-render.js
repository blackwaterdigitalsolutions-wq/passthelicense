/* NCLEX item screens: set 1 (issue #1565) and set 2 (issue #1566), master plan #1560.
 *
 * Draws one item from the NCLEX JSON format (site/ngn_items.py, docs/workflow/nclex.md) and collects the
 * answer in the response shape the scoring library takes (site/src/ngn-score.js):
 *   mc                       "id"
 *   sata, select_n           ["id", ...]
 *   highlight_text/_table    ["id", ...]
 *   matrix_mc                {row: col}
 *   matrix_mr                {col: [row, ...]}
 *   dropdown_cloze/_table/_rationale   {slot: "choice id"}
 *   mr_grouping              {group: [id, ...]}
 *   dnd_cloze, dnd_rationale {slot: "token id"}
 *   bowtie                   {condition: id, actions: [id, id], parameters: [id, id]}
 *   ordered_response         [id, ...] in the chosen order
 *   calc_fib                 the typed text
 *   hotspot_image            "region id"
 *
 * Drag-and-drop and the bow-tie never need dragging: press (tap, click, Enter or Space) a word and then a target,
 * or a target and then a word. Pressing a filled target with nothing held sends its word back; Escape lets go.
 * A mouse can also drag a word onto a target. Each move is announced in the live region.
 *
 * Every control is a native form control (radio, checkbox, select) or a button with aria-pressed, inside a
 * fieldset with a legend or a table with header cells, so the keyboard and screen reader behaviour is the
 * browser's own: Tab between groups, arrow keys inside a radio group, Space to tick, and each control's
 * accessible name says which row and column it belongs to. The answer rule (ui_constraints) comes from
 * PTL_NGN_SCORE.ready(); select N refuses the pick past N and says why in the live region.
 *
 * Usage:
 *   var view = PTL_NGN_RENDER.mount(el, item, {onChange: function (state) {...}});
 *   view.response();  view.ready();  view.check();   // check() locks the item and shows the practice feedback
 *
 * Text from the item is always set with textContent, never parsed as HTML. ES5, no dependencies besides
 * ngn-score.js; loads in Node for tests (module.exports) and in the browser as window.PTL_NGN_RENDER.
 */
(function (root) {
  'use strict';

  var TYPES = ['mc', 'sata', 'select_n', 'matrix_mc', 'matrix_mr', 'dropdown_cloze', 'dropdown_table',
               'dropdown_rationale', 'highlight_text', 'highlight_table', 'mr_grouping', 'dnd_cloze', 'dnd_rationale',
               'bowtie', 'ordered_response', 'calc_fib', 'hotspot_image'];
  var RULES = {whole: 'Round to the nearest whole number.', tenth: 'Round to the nearest tenth.',
               hundredth: 'Round to the nearest hundredth.'};
  var SVGNS = 'http://www.w3.org/2000/svg';
  var BOWTIE = [['actions', 'Actions to take', 'Action to take'], ['condition', 'Potential condition', 'Potential condition'],
                ['parameters', 'Parameters to monitor', 'Parameter to monitor']];
  var SLOT = /\{([a-z][a-z0-9_]*)\}/g;

  function scorer() {
    var s = root.PTL_NGN_SCORE;
    if (!s && typeof require === 'function') s = require('./ngn-score.js');
    return s;
  }
  function isArr(v) { return Object.prototype.toString.call(v) === '[object Array]'; }
  function obj(v) { return v && typeof v === 'object' && !isArr(v) ? v : {}; }
  function has(list, v) { for (var i = 0; i < (list || []).length; i++) if (String(list[i]) === String(v)) return true; return false; }
  function safeId(s) { return String(s).replace(/[^A-Za-z0-9_-]/g, '_'); }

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

  /* Split text with {slot} markers into strings and slot names. */
  function pieces(text) {
    var out = [], last = 0, m;
    SLOT.lastIndex = 0;
    while ((m = SLOT.exec(text)) !== null) {
      if (m.index > last) out.push({text: text.slice(last, m.index)});
      out.push({slot: m[1]});
      last = m.index + m[0].length;
    }
    if (last < text.length) out.push({text: text.slice(last)});
    return out;
  }

  /* One client record entry: a time-stamped text block or table (case tabs and item exhibits). */
  function entryNode(entry) {
    var box = el('div', {className: 'ngn-entry'});
    if (entry.time) add(box, el('p', {className: 'ngn-time'}, entry.time));
    if (entry.text != null) add(box, el('p', {className: 'ngn-etext'}, entry.text));
    if (entry.table) {
      var tbl = el('table', {className: 'ngn-rtable'}), head = el('tr'), cols = entry.table.columns || [], rows = entry.table.rows || [];
      for (var c = 0; c < cols.length; c++) add(head, el('th', {scope: 'col'}, cols[c]));
      add(tbl, add(el('thead'), head));
      var tb = el('tbody');
      for (var r = 0; r < rows.length; r++) {
        var tr = el('tr');
        for (c = 0; c < rows[r].length; c++) add(tr, el(c === 0 ? 'th' : 'td', c === 0 ? {scope: 'row'} : null, rows[r][c]));
        add(tb, tr);
      }
      add(box, add(el('div', {className: 'ngn-scroll', role: 'region', tabindex: '0', 'aria-label': 'Table'}), add(tbl, tb)));
    }
    return box;
  }

  function optText(list, id) {
    for (var i = 0; i < (list || []).length; i++) if (String(list[i].id) === String(id)) return list[i].text;
    return String(id);
  }

  function modelNote(item) {
    switch (item.scoring_model) {
      case 'plus_minus':
        var per = {column: ' in each column', group: ' in each group'}[item.scoring_unit] || '';
        return 'Scoring: +1 for each correct choice and -1 for each wrong one' + per + ', never below 0' + (per ? ' for that part' : '') + '.';
      case 'rationale': return 'Scoring: 1 point for each pair, only when both parts are correct.';
      case 'dichotomous': return 'Scoring: 1 point only when the whole answer is correct.';
      default:
        if (item.item_type === 'mc') return 'Scoring: 1 point for the correct answer.';
        if (item.item_type === 'bowtie') return 'Scoring: 1 point for each correct placement (5 in all); an action or parameter may sit in either box on its side.';
        return 'Scoring: 1 point for each correct ' + ({row: 'row', slot: item.item_type.indexOf('dnd') === 0 ? 'blank' : 'drop-down',
          option: 'choice'}[item.scoring_unit] || 'answer') + '.';
    }
  }

  function mount(host, item, opts) {
    opts = opts || {};
    var S = scorer();
    var t = item.item_type, lay = obj(item.layout), key = obj(item.key);
    if (!has(TYPES, t)) throw new Error('ngn-render: no screen for ' + t + ' yet');
    var base = 'ngn-' + safeId(item.item_id || 'item');
    var state = {checked: false};
    var controls = [];      // every input / select / button, for locking after Check
    var marks = [];         // [node, kind, id(s)] to colour after Check
    var resp;

    var wrap = el('div', {className: 'ngn-item ngn-' + t.replace(/_/g, '-'), 'data-item': item.item_id, 'data-type': t});
    var stemId = base + '-stem', instrId = base + '-instr';
    add(wrap, el('p', {className: 'ngn-stem', id: stemId}, item.stem));
    if (item.instructions) add(wrap, el('p', {className: 'ngn-instr', id: instrId}, item.instructions));
    var describedBy = stemId + (item.instructions ? ' ' + instrId : '');
    var live = el('p', {className: 'ngn-live', id: base + '-live', 'aria-live': 'polite'});
    var body = el('div', {className: 'ngn-body'});
    // A standalone item's own exhibit (trend items: data over time): the latest version of each tab.
    var ex = obj(item.exhibit);
    if (ex.tabs && ex.tabs.length) {
      var latest = {}, names = [], xi;
      for (xi = 0; xi < ex.tabs.length; xi++) {
        var tb0 = ex.tabs[xi];
        if (!latest[tb0.tab]) names.push(tb0.tab);
        if (!latest[tb0.tab] || tb0.version > latest[tb0.tab].version) latest[tb0.tab] = tb0;
      }
      var exBox = el('div', {className: 'ngn-exhibit', role: 'region', 'aria-label': 'Exhibit'});
      for (xi = 0; xi < names.length; xi++) {
        add(exBox, el('h4', {className: 'ngn-exhibit-h'}, names[xi]));
        for (var xe = 0; xe < (latest[names[xi]].entries || []).length; xe++) add(exBox, entryNode(latest[names[xi]].entries[xe]));
      }
      add(wrap, exBox);
    }
    add(wrap, body, live);

    function changed() {
      if (opts.onChange) opts.onChange({response: api.response(), ready: api.ready()});
    }
    function say(msg) { live.textContent = msg || ''; }

    /* ---- choice lists: mc, sata, select_n ---- */
    function choiceList(multi) {
      var fs = el('fieldset', {className: 'ngn-choices', 'aria-describedby': describedBy});
      add(fs, el('legend', {className: 'sr-only'}, multi ? (t === 'select_n' ? 'Select ' + lay.select : 'Select all that apply') : 'Select one'));
      var options = lay.options || [];
      for (var i = 0; i < options.length; i++) {
        (function (o, i) {
          var id = base + '-o-' + safeId(o.id);
          var lab = el('label', {className: 'ngn-choice', 'for': id, 'data-id': o.id});
          var inp = el('input', {type: multi ? 'checkbox' : 'radio', id: id, name: base, value: o.id});
          inp.addEventListener('change', function () {
            if (t === 'select_n' && inp.checked && picked().length > lay.select) {
              inp.checked = false;
              say('You can select only ' + lay.select + '. Clear one first.');
              return;
            }
            say('');
            sync();
            changed();
          });
          controls.push(inp);
          marks.push([lab, 'opt', o.id]);
          add(fs, add(lab, inp, el('span', {className: 'ngn-t'}, o.text)));
        }(options[i], i));
      }
      add(body, fs);
      function picked() {
        var out = [];
        for (var j = 0; j < controls.length; j++) if (controls[j].checked) out.push(controls[j].value);
        return out;
      }
      function sync() {
        for (var j = 0; j < controls.length; j++) controls[j].parentNode.className = 'ngn-choice' + (controls[j].checked ? ' picked' : '');
      }
      resp = function () {
        var p = picked();
        return multi ? p : (p.length ? p[0] : null);
      };
    }

    /* ---- matrices ---- */
    function matrix(multi) {
      var rows = lay.rows || [], cols = lay.columns || [];
      var tbl = el('table', {className: 'ngn-matrix', 'aria-describedby': describedBy});
      var head = el('tr');
      add(head, el('th', {scope: 'col'}, multi ? 'Finding' : 'Item'));
      for (var c = 0; c < cols.length; c++) add(head, el('th', {scope: 'col'}, cols[c].text));
      add(tbl, add(el('thead'), head));
      var tb = el('tbody'), grid = {};
      for (var r = 0; r < rows.length; r++) {
        var tr = el('tr', {'data-id': rows[r].id});
        var rh = el('th', {scope: 'row', id: base + '-r-' + safeId(rows[r].id)}, rows[r].text);
        add(tr, rh);
        marks.push([tr, multi ? 'mrow' : 'row', rows[r].id]);
        grid[rows[r].id] = {};
        for (c = 0; c < cols.length; c++) {
          var td = el('td');
          var inp = el('input', {type: multi ? 'checkbox' : 'radio', name: base + '-' + safeId(rows[r].id) + (multi ? '-' + safeId(cols[c].id) : ''),
                                 value: cols[c].id, 'aria-label': rows[r].text + ': ' + cols[c].text, 'data-row': rows[r].id});
          inp.addEventListener('change', function () { say(''); changed(); });
          controls.push(inp);
          grid[rows[r].id][cols[c].id] = inp;
          marks.push([td, 'cell', [rows[r].id, cols[c].id]]);
          add(tr, add(td, inp));
        }
        add(tb, tr);
      }
      add(body, add(el('div', {className: 'ngn-scroll', role: 'region', tabindex: '0', 'aria-label': 'Answer grid'}), add(tbl, tb)));
      resp = function () {
        var out = {}, rr, cc;
        if (!multi) {
          for (rr = 0; rr < rows.length; rr++) for (cc = 0; cc < cols.length; cc++)
            if (grid[rows[rr].id][cols[cc].id].checked) out[rows[rr].id] = cols[cc].id;
          return out;
        }
        for (cc = 0; cc < cols.length; cc++) {
          var list = [];
          for (rr = 0; rr < rows.length; rr++) if (grid[rows[rr].id][cols[cc].id].checked) list.push(rows[rr].id);
          if (list.length) out[cols[cc].id] = list;
        }
        return out;
      };
    }

    /* ---- drop-downs ---- */
    var selects = {};
    var slotCount = 0, slotTotal = 0;
    function dropdown(slot) {
      slotCount++;
      var choices = obj(lay.slots)[slot] || [];
      var s = el('select', {className: 'ngn-select', id: base + '-s-' + safeId(slot), 'data-slot': slot,
                            'aria-label': 'Drop-down ' + slotCount + ' of ' + slotTotal, 'aria-describedby': describedBy});
      add(s, el('option', {value: ''}, 'Select...'));
      for (var i = 0; i < choices.length; i++) add(s, el('option', {value: choices[i].id}, choices[i].text));
      s.addEventListener('change', function () { say(''); changed(); });
      selects[slot] = s;
      controls.push(s);
      marks.push([s, 'slot', slot]);
      return s;
    }
    function countSlots(text) { var p = pieces(text || ''), n = 0; for (var i = 0; i < p.length; i++) if (p[i].slot) n++; return n; }
    function fillText(node, text) {
      var p = pieces(text || '');
      for (var i = 0; i < p.length; i++) add(node, p[i].slot ? dropdown(p[i].slot) : document.createTextNode(p[i].text));
      return node;
    }
    function dropdowns() {
      if (t === 'dropdown_table') {
        var tab = obj(lay.table), cols = tab.columns || [], rows = tab.rows || [], r, c;
        for (r = 0; r < rows.length; r++) for (c = 0; c < rows[r].length; c++) slotTotal += countSlots(String(rows[r][c]));
        var tbl = el('table', {className: 'ngn-dtable', 'aria-describedby': describedBy});
        var head = el('tr');
        for (c = 0; c < cols.length; c++) add(head, el('th', {scope: 'col'}, cols[c]));
        add(tbl, add(el('thead'), head));
        var tb = el('tbody');
        for (r = 0; r < rows.length; r++) {
          var tr = el('tr');
          for (c = 0; c < rows[r].length; c++) add(tr, fillText(el(c === 0 ? 'th' : 'td', c === 0 ? {scope: 'row'} : {}), String(rows[r][c])));
          add(tb, tr);
        }
        add(body, add(el('div', {className: 'ngn-scroll', role: 'region', tabindex: '0', 'aria-label': 'Answer table'}), add(tbl, tb)));
      } else {
        slotTotal = countSlots(lay.text);
        add(body, fillText(el('p', {className: 'ngn-cloze'}), lay.text));
      }
      resp = function () {
        var out = {};
        for (var k in selects) if (selects[k].value) out[k] = selects[k].value;
        return out;
      };
    }

    /* ---- highlight ---- */
    var toggles = [];
    function toggle(id, label, children) {
      var b = el('button', {type: 'button', className: 'ngn-hl', 'aria-pressed': 'false', 'data-id': id});
      if (label) b.setAttribute('aria-label', label);
      if (typeof children === 'string') b.textContent = children; else for (var i = 0; i < children.length; i++) add(b, children[i]);
      b.addEventListener('click', function () {
        if (state.checked) return;
        b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
        say('');
        changed();
      });
      toggles.push(b);
      controls.push(b);
      marks.push([b, 'opt', id]);
      return b;
    }
    function highlight() {
      var group = el('div', {className: 'ngn-hlwrap', role: 'group', 'aria-describedby': describedBy,
                             'aria-label': 'Selectable text. Press a highlighted part to select it.'});
      if (t === 'highlight_text') {
        var p = el('p', {className: 'ngn-hltext'}), segs = lay.segments || [];
        for (var i = 0; i < segs.length; i++) {
          if (i && !/^[.,;:)]/.test(segs[i].text)) add(p, document.createTextNode(' '));
          add(p, segs[i].id != null ? toggle(segs[i].id, null, segs[i].text) : document.createTextNode(segs[i].text));
        }
        add(group, p);
      } else {
        var cols = lay.columns || [], rows = lay.rows || [];
        var tbl = el('table', {className: 'ngn-hltable'});
        var head = el('tr');
        for (var c = 0; c < cols.length; c++) add(head, el('th', {scope: 'col'}, cols[c]));
        add(tbl, add(el('thead'), head));
        var tb = el('tbody');
        for (var r = 0; r < rows.length; r++) {
          var tr = el('tr', {'data-id': rows[r].id}), cells = rows[r].cells || [];
          for (c = 0; c < cells.length - 1; c++) add(tr, el(c === 0 ? 'th' : 'td', c === 0 ? {scope: 'row'} : {}, cells[c]));
          var last = el('td');
          add(last, toggle(rows[r].id, cells.join(', '), String(cells[cells.length - 1])));
          add(tb, add(tr, last));
        }
        add(group, add(el('div', {className: 'ngn-scroll', role: 'region', tabindex: '0', 'aria-label': 'Selectable table'}), add(tbl, tb)));
      }
      add(body, group);
      resp = function () {
        var out = [];
        for (var j = 0; j < toggles.length; j++) if (toggles[j].getAttribute('aria-pressed') === 'true') out.push(toggles[j].getAttribute('data-id'));
        return out;
      };
    }

    /* ---- MR grouping: a fieldset of checkboxes per group (#1566) ---- */
    var groupInputs = {};
    function grouping() {
      var groups = lay.groups || [];
      for (var g = 0; g < groups.length; g++) {
        var grp = groups[g], fs = el('fieldset', {className: 'ngn-choices ngn-group', 'aria-describedby': describedBy});
        add(fs, el('legend', {className: 'ngn-legend'}, grp.label));
        groupInputs[grp.id] = [];
        for (var i = 0; i < (grp.options || []).length; i++) {
          var o = grp.options[i], id = base + '-o-' + safeId(o.id);
          var lab = el('label', {className: 'ngn-choice', 'for': id, 'data-id': o.id});
          var inp = el('input', {type: 'checkbox', id: id, value: o.id});
          inp.addEventListener('change', function () {
            this.parentNode.className = 'ngn-choice' + (this.checked ? ' picked' : '');
            say('');
            changed();
          });
          controls.push(inp);
          groupInputs[grp.id].push(inp);
          marks.push([lab, 'opt', o.id]);
          add(fs, add(lab, inp, el('span', {className: 'ngn-t'}, o.text)));
        }
        add(body, fs);
      }
      resp = function () {
        var out = {};
        for (var k in groupInputs) {
          var list = [];
          for (var j = 0; j < groupInputs[k].length; j++) if (groupInputs[k][j].checked) list.push(groupInputs[k][j].value);
          if (list.length) out[k] = list;
        }
        return out;
      };
    }

    /* ---- placement: drag-and-drop cloze / rationale and bow-tie (#1566) ----
       Tap or press a word, then a target (or a target, then a word); dragging with a mouse does the same.
       Pressing a filled target with nothing held sends its word back. Escape lets go. Never drag-only. */
    var targets = [], tokens = {}, placed = {}, held = null;
    function tokenKind(id) { return tokens[id] ? tokens[id].kind : null; }
    function targetName(tg) { return tg.label + ': ' + (placed[tg.id] ? tokens[placed[tg.id]].text : 'empty'); }
    function drawTarget(tg) {
      var tok = placed[tg.id];
      tg.node.textContent = tok ? tokens[tok].text : tg.empty;
      tg.node.className = 'ngn-target' + (tok ? ' filled' : '') + (held && held.target === tg ? ' held' : '');
      tg.node.setAttribute('aria-label', targetName(tg));
      tg.node.setAttribute('aria-pressed', held && held.target === tg ? 'true' : 'false');
    }
    function drawTokens() {
      for (var id in tokens) {
        var tk = tokens[id], used = false;
        for (var k in placed) if (placed[k] === id) used = true;
        tk.node.hidden = used;
        tk.node.setAttribute('aria-pressed', held && held.token === id ? 'true' : 'false');
      }
    }
    function redraw() { for (var i = 0; i < targets.length; i++) drawTarget(targets[i]); drawTokens(); }
    function place(tg, id) {
      if (tokenKind(id) !== tg.kind) { say('"' + tokens[id].text + '" does not go in ' + tg.label.toLowerCase() + '.'); return false; }
      var old = placed[tg.id];
      for (var k in placed) if (placed[k] === id) delete placed[k];
      placed[tg.id] = id;
      held = null;
      redraw();
      say('Placed "' + tokens[id].text + '" in ' + tg.label + '.' + (old && old !== id ? ' "' + tokens[old].text + '" went back to the list.' : ''));
      changed();
      return true;
    }
    function pressToken(id) {
      if (state.checked) return;
      if (held && held.target) { var tg = held.target; if (place(tg, id)) tg.node.focus(); return; }
      held = held && held.token === id ? null : {token: id};
      redraw();
      say(held ? 'Picked "' + tokens[id].text + '". Now choose where it goes.' : 'Let go of "' + tokens[id].text + '".');
    }
    function pressTarget(tg) {
      if (state.checked) return;
      if (held && held.token) { place(tg, held.token); return; }
      if (placed[tg.id]) {
        var back = placed[tg.id];
        delete placed[tg.id];
        held = null;
        redraw();
        say('"' + tokens[back].text + '" went back to the list.');
        changed();
        return;
      }
      held = held && held.target === tg ? null : {target: tg};
      redraw();
      say(held ? tg.label + ' chosen. Now choose a word for it.' : '');
    }
    function makeTarget(id, kind, label, empty) {
      var tg = {id: id, kind: kind, label: label, empty: empty || 'Empty'};
      tg.node = el('button', {type: 'button', className: 'ngn-target', 'data-target': id, 'aria-describedby': describedBy});
      tg.node.addEventListener('click', function () { pressTarget(tg); });
      tg.node.addEventListener('dragover', function (ev) { if (!state.checked) ev.preventDefault(); });
      tg.node.addEventListener('drop', function (ev) {
        ev.preventDefault();
        var id2 = ev.dataTransfer && ev.dataTransfer.getData('text/plain');
        if (!state.checked && tokens[id2]) place(tg, id2);
      });
      targets.push(tg);
      controls.push(tg.node);
      marks.push([tg.node, 'target', tg]);
      return tg;
    }
    function bank(title, kind, list) {
      var box = el('div', {className: 'ngn-bank', role: 'group', 'aria-label': title});
      add(box, el('p', {className: 'ngn-bank-h', 'aria-hidden': 'true'}, title));
      for (var i = 0; i < (list || []).length; i++) {
        (function (o) {
          var b = el('button', {type: 'button', className: 'ngn-token', draggable: 'true', 'data-id': o.id, 'aria-pressed': 'false'}, o.text);
          tokens[o.id] = {id: o.id, text: o.text, kind: kind, node: b};
          b.addEventListener('click', function () { pressToken(o.id); });
          b.addEventListener('dragstart', function (ev) {
            if (state.checked) { ev.preventDefault(); return; }
            ev.dataTransfer.setData('text/plain', o.id);
            ev.dataTransfer.effectAllowed = 'move';
          });
          controls.push(b);
          marks.push([b, 'token', o.id]);
          add(box, b);
        }(list[i]));
      }
      return box;
    }
    function keyEscape(ev) {
      if (ev.key === 'Escape' && held) { held = null; redraw(); say('Let go.'); }
    }
    wrap.addEventListener('keydown', keyEscape);
    function dnd() {
      var p = pieces(lay.text || ''), n = 0, total = 0, i;
      for (i = 0; i < p.length; i++) if (p[i].slot) total++;
      var para = el('p', {className: 'ngn-cloze'});
      for (i = 0; i < p.length; i++) {
        if (p[i].slot) { n++; add(para, makeTarget(p[i].slot, 'word', 'Blank ' + n + ' of ' + total, 'Blank ' + n).node); }
        else add(para, document.createTextNode(p[i].text));
      }
      add(body, para, bank('Word choices', 'word', lay.tokens));
      redraw();
      resp = function () { var out = {}; for (var k in placed) out[k] = placed[k]; return out; };
    }
    function bowtie() {
      var tie = el('div', {className: 'ngn-tie', role: 'group', 'aria-label': 'Bow-tie'});
      for (var c = 0; c < BOWTIE.length; c++) {
        var side = BOWTIE[c][0], col = el('div', {className: 'ngn-bt-col ngn-bt-' + side});
        add(col, el('p', {className: 'ngn-bank-h', 'aria-hidden': 'true'}, BOWTIE[c][1]));
        var nslots = side === 'condition' ? 1 : 2;
        for (var k = 1; k <= nslots; k++) {
          var lbl = BOWTIE[c][2] + (nslots > 1 ? ' ' + k + ' of 2' : '');
          add(col, makeTarget(side === 'condition' ? 'condition' : side + k, side, lbl, BOWTIE[c][2]).node);
        }
        add(tie, col);
      }
      var banks = el('div', {className: 'ngn-banks'});
      add(banks, bank('Actions to take', 'actions', lay.actions), bank('Potential conditions', 'condition', lay.condition),
          bank('Parameters to monitor', 'parameters', lay.parameters));
      add(body, tie, banks);
      redraw();
      resp = function () {
        var out = {actions: [], parameters: []};
        if (placed.condition) out.condition = placed.condition;
        for (var k2 = 1; k2 <= 2; k2++) {
          if (placed['actions' + k2]) out.actions.push(placed['actions' + k2]);
          if (placed['parameters' + k2]) out.parameters.push(placed['parameters' + k2]);
        }
        return out;
      };
    }

    /* ---- calculation (#1567): a text box, so "0.5" stays exactly as typed; units and rounding rule shown ---- */
    var calcInput = null;
    function calc() {
      var id = base + '-calc', ruleId = base + '-rule', errId = base + '-cerr';
      var row = el('div', {className: 'ngn-calc'});
      calcInput = el('input', {type: 'text', id: id, inputmode: 'decimal', autocomplete: 'off', spellcheck: 'false',
                               className: 'ngn-calc-input', 'aria-describedby': describedBy + ' ' + ruleId + ' ' + errId});
      add(row, el('label', {'for': id, className: 'ngn-calc-label'}, 'Answer (' + lay.units + ')'),
          add(el('span', {className: 'ngn-calc-box'}), calcInput, el('span', {className: 'ngn-units', 'aria-hidden': 'true'}, lay.units)));
      var err = el('p', {className: 'ngn-calc-err', id: errId});
      add(body, row, el('p', {className: 'ngn-rule', id: ruleId}, RULES[lay.rounding] || ''), err);
      calcInput.addEventListener('input', function () {
        var v = calcInput.value.replace(/^\s+|\s+$/g, '');
        var bad = v !== '' && !/^\d+(\.\d+)?$/.test(v);
        err.textContent = bad ? 'Use a plain number with a leading zero, like 0.5. No units, commas or spaces.' : '';
        if (bad) calcInput.setAttribute('aria-invalid', 'true'); else calcInput.removeAttribute('aria-invalid');
        changed();
      });
      controls.push(calcInput);
      marks.push([calcInput, 'calc', null]);
      resp = function () { return calcInput.value; };
    }

    /* ---- ordered response (#1567): add each option to the order, then move it up or down; no dragging ---- */
    var order = [], orderList = null, orderBank = null, optButtons = {};
    function drawOrder(focusId, focusWhat) {
      orderList.textContent = '';
      for (var i = 0; i < order.length; i++) {
        (function (id, i) {
          var li = el('li', {className: 'ngn-ord', 'data-id': id});
          add(li, el('span', {className: 'ngn-ord-n', 'aria-hidden': 'true'}, String(i + 1)), el('span', {className: 'ngn-t'}, optText(lay.options, id)));
          if (!state.checked) {
            var txt = optText(lay.options, id);
            var tools = el('span', {className: 'ngn-ord-tools'});
            var up = el('button', {type: 'button', className: 'btn sm ghost', 'aria-label': 'Move ' + txt + ' up', 'data-act': 'up', disabled: i === 0}, 'Up');
            var down = el('button', {type: 'button', className: 'btn sm ghost', 'aria-label': 'Move ' + txt + ' down', 'data-act': 'down', disabled: i === order.length - 1}, 'Down');
            var rm = el('button', {type: 'button', className: 'btn sm ghost', 'aria-label': 'Take ' + txt + ' out of the order', 'data-act': 'remove'}, 'Remove');
            up.addEventListener('click', function () { move(i, -1, 'up'); });
            down.addEventListener('click', function () { move(i, 1, 'down'); });
            rm.addEventListener('click', function () { removeAt(i); });
            add(li, add(tools, up, down, rm));
            if (focusId === id) setTimeout(function () {
              // the same button, or at the top or bottom the other move button, so focus stays with the option
              var other = focusWhat === 'up' ? 'down' : 'up', b = li.querySelector('[data-act="' + focusWhat + '"]');
              if (!b || b.disabled) b = li.querySelector('[data-act="' + other + '"]');
              (b && !b.disabled ? b : li.querySelector('[data-act="remove"]')).focus();
            }, 0);
          } else {
            var right = String(order[i]) === String((key.sequence || [])[i]);
            li.className += right ? ' right' : ' wrong';
            add(li, el('span', {className: 'ngn-tag'}, right ? 'Correct position' : 'Belongs in position ' + (has(key.sequence, id) ? key.sequence.indexOf(id) + 1 : '-')));
          }
          add(orderList, li);
        }(order[i], i));
      }
      if (!order.length) add(orderList, el('li', {className: 'ngn-ord-empty'}, 'Nothing in the order yet.'));
      for (var oid in optButtons) optButtons[oid].hidden = has(order, oid);
    }
    function move(i, d, what) {
      if (state.checked) return;
      var j = i + d, tmp = order[i];
      order[i] = order[j]; order[j] = tmp;
      drawOrder(tmp, what);
      say(optText(lay.options, tmp) + ' moved to position ' + (j + 1) + ' of ' + order.length + '.');
      changed();
    }
    function removeAt(i) {
      if (state.checked) return;
      var id = order.splice(i, 1)[0];
      drawOrder();
      optButtons[id].focus();
      say(optText(lay.options, id) + ' taken out of the order.');
      changed();
    }
    function ordered() {
      orderBank = el('div', {className: 'ngn-bank', role: 'group', 'aria-label': 'Options to place'});
      add(orderBank, el('p', {className: 'ngn-bank-h', 'aria-hidden': 'true'}, 'Options'));
      for (var i = 0; i < (lay.options || []).length; i++) {
        (function (o) {
          var b = el('button', {type: 'button', className: 'ngn-token', 'aria-label': 'Add ' + o.text + ' to the order', 'data-id': o.id}, o.text);
          b.addEventListener('click', function () {
            if (state.checked) return;
            order.push(o.id);
            drawOrder();
            say(o.text + ' added as number ' + order.length + ' of ' + (lay.options || []).length + '.');
            var next = null;
            for (var k in optButtons) if (!optButtons[k].hidden && !next) next = optButtons[k];
            (next || orderList.querySelector('li:last-child [data-act="up"]') || orderList).focus();
            changed();
          });
          optButtons[o.id] = b;
          controls.push(b);
          add(orderBank, b);
        }(lay.options[i]));
      }
      orderList = el('ol', {className: 'ngn-order', 'aria-label': 'Your order, first to last', tabindex: '-1'});
      add(body, orderBank, add(el('div', {className: 'ngn-order-wrap'}), el('p', {className: 'ngn-bank-h', 'aria-hidden': 'true'}, 'Your order (first to last)'), orderList));
      drawOrder();
      resp = function () { return order.slice(); };
    }

    /* ---- hot spot (#1567): click or tap the image; the same areas are a radio group (visually hidden,
       outlined on the image when focused) named by each region's label, for keyboard and screen readers ---- */
    var hotRadios = {}, hotShapes = {};
    function hotspot() {
      var regions = lay.regions || [], fig = el('div', {className: 'ngn-hot'});
      var img = el('img', {className: 'ngn-hot-img', src: (opts.imgBase || '/assets/q-img/') + lay.image, alt: lay.alt});
      var svg = document.createElementNS(SVGNS, 'svg');
      svg.setAttribute('class', 'ngn-hot-svg');
      svg.setAttribute('aria-hidden', 'true');
      svg.setAttribute('preserveAspectRatio', 'none');
      function size() { if (img.naturalWidth) svg.setAttribute('viewBox', '0 0 ' + img.naturalWidth + ' ' + img.naturalHeight); }
      img.addEventListener('load', size);
      // A div, not a fieldset: a fieldset will not shrink below its content, so sr-only would overflow phones.
      var fs = el('div', {className: 'ngn-hot-areas sr-only', role: 'radiogroup', 'aria-label': 'Areas on the image'});
      for (var i = 0; i < regions.length; i++) {
        (function (r) {
          var c = r.coords, sh;
          if (r.shape === 'circle') {
            sh = document.createElementNS(SVGNS, 'circle');
            sh.setAttribute('cx', c[0]); sh.setAttribute('cy', c[1]); sh.setAttribute('r', c[2]);
          } else if (r.shape === 'rect') {
            sh = document.createElementNS(SVGNS, 'rect');
            sh.setAttribute('x', Math.min(c[0], c[2])); sh.setAttribute('y', Math.min(c[1], c[3]));
            sh.setAttribute('width', Math.abs(c[2] - c[0])); sh.setAttribute('height', Math.abs(c[3] - c[1]));
          } else {
            sh = document.createElementNS(SVGNS, 'polygon');
            var pts = [];
            for (var k = 0; k + 1 < c.length; k += 2) pts.push(c[k] + ',' + c[k + 1]);
            sh.setAttribute('points', pts.join(' '));
          }
          sh.setAttribute('class', 'ngn-region');
          sh.setAttribute('data-id', r.id);
          var id = base + '-h-' + safeId(r.id);
          var inp = el('input', {type: 'radio', id: id, name: base + '-hot', value: r.id});
          sh.addEventListener('click', function () {
            if (state.checked) return;
            inp.checked = true;
            sync();
            say('Selected: ' + (r.label || r.id) + '.');
            changed();
          });
          inp.addEventListener('change', function () { sync(); changed(); });
          inp.addEventListener('focus', function () { sh.setAttribute('class', sh.getAttribute('class') + ' focus'); });
          inp.addEventListener('blur', function () { sh.setAttribute('class', sh.getAttribute('class').replace(/ focus/g, '')); });
          hotRadios[r.id] = inp;
          hotShapes[r.id] = sh;
          controls.push(inp);
          svg.appendChild(sh);
          add(fs, add(el('label', {'for': id}), inp, document.createTextNode(' ' + (r.label || r.id))));
        }(regions[i]));
      }
      function sync() {
        for (var k in hotShapes) {
          var cls = 'ngn-region' + (hotRadios[k].checked ? ' picked' : '') + (document.activeElement === hotRadios[k] ? ' focus' : '');
          hotShapes[k].setAttribute('class', cls);
        }
      }
      add(fig, img, svg);
      add(body, fig, fs, el('p', {className: 'ngn-hot-pick', 'aria-hidden': 'true'}));
      if (img.complete) size();
      marks.push([fig, 'hot', null]);
      resp = function () {
        for (var k in hotRadios) if (hotRadios[k].checked) return k;
        return null;
      };
    }

    switch (t) {
      case 'mc': choiceList(false); break;
      case 'sata': case 'select_n': choiceList(true); break;
      case 'matrix_mc': matrix(false); break;
      case 'matrix_mr': matrix(true); break;
      case 'dropdown_cloze': case 'dropdown_table': case 'dropdown_rationale': dropdowns(); break;
      case 'mr_grouping': grouping(); break;
      case 'dnd_cloze': case 'dnd_rationale': dnd(); break;
      case 'bowtie': bowtie(); break;
      case 'calc_fib': calc(); break;
      case 'ordered_response': ordered(); break;
      case 'hotspot_image': hotspot(); break;
      default: highlight();
    }

    /* ---- practice feedback ---- */
    function keyHas(kind, id) {
      switch (t) {
        case 'mc': return String(key.correct) === String(id);
        case 'matrix_mc': return String(obj(key.correct)[id[0]]) === String(id[1]);
        case 'matrix_mr': return has(obj(key.correct)[id[1]], id[0]);
        case 'dropdown_cloze': case 'dropdown_table': case 'dropdown_rationale':
          return String(obj(key.correct)[id]) === String(selects[id].value);
        case 'mr_grouping':
          var kc = obj(key.correct);
          for (var g in kc) if (has(kc[g], id)) return true;
          return false;
        case 'dnd_cloze': case 'dnd_rationale':
          if (kind === 'target') return placed[id.id] != null && String(obj(key.correct)[id.id]) === String(placed[id.id]);
          for (var sl in obj(key.correct)) if (String(key.correct[sl]) === String(id)) return true;
          return false;
        case 'bowtie':
          if (kind === 'target') {
            var got = placed[id.id];
            if (got == null) return false;
            if (id.kind === 'condition') return String(got) === String(key.condition);
            return has(key[id.kind], got);
          }
          return String(key.condition) === String(id) || has(key.actions, id) || has(key.parameters, id);
        case 'hotspot_image': return String(key.correct) === String(id);
        default: return has(key.correct, id);
      }
    }
    function regionLabel(id) {
      for (var i = 0; i < (lay.regions || []).length; i++) if (String(lay.regions[i].id) === String(id)) return lay.regions[i].label || String(id);
      return String(id);
    }
    function paint() {
      for (var i = 0; i < marks.length; i++) {
        var n = marks[i][0], kind = marks[i][1], id = marks[i][2];
        var right = kind === 'row' || kind === 'mrow' ? null : keyHas(kind, id);
        if (kind === 'opt') {
          var picked = n.tagName === 'BUTTON' ? n.getAttribute('aria-pressed') === 'true' : n.querySelector('input').checked;
          n.className += right ? ' right' : (picked ? ' wrong' : '');
          if (right || picked) add(n, el('span', {className: 'ngn-tag'}, right ? (picked ? 'Correct - your pick' : 'Correct answer') : 'Your pick - not correct'));
        } else if (kind === 'cell') {
          var on = n.querySelector('input').checked;
          n.className = right ? 'right' : (on ? 'wrong' : '');
          if (right || on) add(n, el('span', {className: 'ngn-tag'}, right ? (on ? 'Correct' : 'Correct answer') : 'Not correct'));
        } else if (kind === 'target') {
          n.className += right ? ' right' : ' wrong';
          var want = t === 'bowtie' ? '' : obj(key.correct)[id.id];
          n.setAttribute('aria-label', targetName(id) + (right ? ', correct' : ', not correct'));
          add(n, el('span', {className: 'ngn-tag'}, right ? 'Correct' : (want ? 'Correct answer: ' + tokens[want].text : 'Not correct')));
        } else if (kind === 'calc') {
          var ok = state.result.points === state.result.max;
          n.className += ok ? ' right' : ' wrong';
          add(n.parentNode.parentNode, el('span', {className: 'ngn-tag'}, ok ? 'Correct' : 'Correct answer: ' + key.answer + ' ' + lay.units));
        } else if (kind === 'hot') {
          var mine = resp();
          for (var hk in hotShapes) {
            var cls = 'ngn-region' + (String(hk) === String(key.correct) ? ' right' : (String(hk) === String(mine) ? ' wrong' : ''));
            hotShapes[hk].setAttribute('class', cls);
          }
          var note = n.parentNode.querySelector('.ngn-hot-pick');
          note.removeAttribute('aria-hidden');
          note.textContent = 'Correct area: ' + regionLabel(key.correct) + '.' + (mine == null ? '' : ' Your pick: ' + regionLabel(mine) + '.');
        } else if (kind === 'token') {
          if (right && n.hidden === false) {
            n.className += ' right';
            add(n, el('span', {className: 'ngn-tag'}, 'Correct answer, not placed'));
          }
        } else if (kind === 'slot') {
          n.className += right ? ' right' : ' wrong';
          var after = el('span', {className: 'ngn-tag'}, right ? 'Correct' : 'Correct answer: ' + optText(obj(lay.slots)[id], obj(key.correct)[id]));
          n.parentNode.insertBefore(after, n.nextSibling);
        }
      }
    }
    function rationaleList() {
      var rb = obj(item.rationale_by_option), list = el('ul', {className: 'ngn-why'}), i, j;
      function line(label, id, isKey, picked) {
        if (!rb[id]) return;
        var li = el('li', {className: isKey ? 'key' : (picked ? 'miss' : '')});
        add(li, el('b', null, label + (isKey ? ' (correct)' : '') + (picked && !isKey ? ' (your pick)' : '') + ': '), document.createTextNode(rb[id]));
        add(list, li);
      }
      var r = api.response();
      switch (t) {
        case 'mc': case 'sata': case 'select_n':
          for (i = 0; i < (lay.options || []).length; i++) {
            var o = lay.options[i];
            line(o.text, o.id, t === 'mc' ? String(key.correct) === String(o.id) : has(key.correct, o.id), t === 'mc' ? String(r) === String(o.id) : has(r, o.id));
          }
          break;
        case 'matrix_mc': case 'matrix_mr':
          for (i = 0; i < (lay.rows || []).length; i++) {
            var row = lay.rows[i], ans = [];
            for (j = 0; j < (lay.columns || []).length; j++) if (keyHas('cell', [row.id, lay.columns[j].id])) ans.push(lay.columns[j].text);
            line(row.text + ' - ' + ans.join(', '), row.id, false, false);
          }
          break;
        case 'highlight_text': case 'highlight_table':
          var parts = t === 'highlight_text' ? lay.segments || [] : lay.rows || [];
          for (i = 0; i < parts.length; i++) if (parts[i].id != null)
            line(t === 'highlight_text' ? parts[i].text : (parts[i].cells || []).join(', '), parts[i].id, has(key.correct, parts[i].id), has(r, parts[i].id));
          break;
        case 'mr_grouping':
          for (i = 0; i < (lay.groups || []).length; i++) {
            var grp = lay.groups[i];
            for (j = 0; j < (grp.options || []).length; j++)
              line(grp.label + ' - ' + grp.options[j].text, grp.options[j].id, keyHas('opt', grp.options[j].id), has(obj(r)[grp.id], grp.options[j].id));
          }
          break;
        case 'ordered_response':
          var seq = key.sequence || [];
          for (i = 0; i < seq.length; i++) line((i + 1) + '. ' + optText(lay.options, seq[i]), seq[i], true, false);
          break;
        case 'hotspot_image':
          for (i = 0; i < (lay.regions || []).length; i++)
            line(lay.regions[i].label || lay.regions[i].id, lay.regions[i].id, String(key.correct) === String(lay.regions[i].id), String(r) === String(lay.regions[i].id));
          break;
        case 'calc_fib':
          break;
        case 'dnd_cloze': case 'dnd_rationale': case 'bowtie':
          var lists = t === 'bowtie' ? [lay.actions, lay.condition, lay.parameters] : [lay.tokens];
          var usedIds = {};
          for (var pk in placed) usedIds[placed[pk]] = 1;
          for (i = 0; i < lists.length; i++) for (j = 0; j < (lists[i] || []).length; j++)
            line(lists[i][j].text, lists[i][j].id, keyHas('token', lists[i][j].id), !!usedIds[lists[i][j].id]);
          break;
        default:
          var slots = obj(lay.slots);
          for (var s in slots) {
            for (i = 0; i < slots[s].length; i++) line(slots[s][i].text, slots[s][i].id, String(obj(key.correct)[s]) === String(slots[s][i].id), String(r[s]) === String(slots[s][i].id));
          }
      }
      return list;
    }

    var api = {
      item: item,
      element: wrap,
      response: function () { return resp(); },
      ready: function () { return S.ready(item, resp()); },
      checked: function () { return state.checked; },
      check: function () {
        if (state.checked) return state.result;
        var res = S.score(item, resp());
        state.checked = true;
        state.result = res;
        for (var i = 0; i < controls.length; i++) {
          if (controls[i].tagName === 'BUTTON') { controls[i].setAttribute('aria-disabled', 'true'); controls[i].removeAttribute('draggable'); }
          else controls[i].disabled = true;
        }
        wrap.className += ' checked';
        paint();
        if (t === 'ordered_response') { drawOrder(); orderBank.hidden = true; }
        var full = res.points === res.max;
        var fb = el('div', {className: 'ngn-feedback explain ' + (full ? 'ok' : 'no'), role: 'status', tabindex: '-1'});
        add(fb, el('b', {className: 'ngn-points'}, 'You earned ' + res.points + ' of ' + res.max + ' point' + (res.max === 1 ? '' : 's') + '.'));
        add(fb, el('p', {className: 'ngn-model'}, modelNote(item) + (res.note ? ' ' + res.note : '')));
        if (res.units.length > 1) {
          var ul = el('ul', {className: 'ngn-units'});
          for (i = 0; i < res.units.length; i++) {
            var u = res.units[i];
            add(ul, el('li', null, unitLabel(u.id) + ': ' + u.points + ' of ' + u.max));
          }
          add(fb, ul);
        }
        if (item.rationale_overall) add(fb, el('p', {className: 'ngn-overall'}, item.rationale_overall));
        add(fb, rationaleList());
        if (item.teaching_point) add(fb, add(el('p', {className: 'ngn-teach'}, null), el('b', null, 'Teaching point: '), document.createTextNode(item.teaching_point)));
        var refs = item.references || [];
        if (refs.length) {
          var src = el('span', {className: 'source'}, 'Source: ');
          for (i = 0; i < refs.length; i++) {
            if (i) add(src, document.createTextNode('; '));
            var label = refs[i].source + (refs[i].detail ? ', ' + refs[i].detail : '');
            add(src, refs[i].url ? el('a', {href: refs[i].url, rel: 'noopener', target: '_blank'}, label) : document.createTextNode(label));
          }
          add(fb, src);
        }
        if (root.PTL_NGN_LEGAL) add(fb, root.PTL_NGN_LEGAL.footer(item));  // practice-only note and Report an error (#1571)
        add(wrap, fb);
        return res;
      }
    };
    function unitLabel(id) {
      var lists = [lay.rows, lay.columns, lay.options];
      for (var i = 0; i < lists.length; i++) for (var j = 0; j < (lists[i] || []).length; j++) if (String(lists[i][j].id) === String(id)) return lists[i][j].text;
      if (selects[id]) return selects[id].getAttribute('aria-label');
      for (i = 0; i < (lay.groups || []).length; i++) if (String(lay.groups[i].id) === String(id)) return lay.groups[i].label;
      for (i = 0; i < targets.length; i++) if (targets[i].id === id) return targets[i].label;
      if (t === 'bowtie') return {condition: 'Potential condition', actions: 'Actions to take', parameters: 'Parameters to monitor'}[id] || String(id);
      if (String(id).indexOf('+') > 0) return 'Both parts';
      return String(id);
    }

    host.appendChild(wrap);
    return api;
  }

  var api = {mount: mount, TYPES: TYPES, pieces: pieces, entryNode: entryNode};
  if (typeof module === 'object' && module && module.exports) { module.exports = api; return; }
  root.PTL_NGN_RENDER = api;

  /* Practice preview page: <div data-ngn data-src="..."> lists sample items, each with Check answer. */
  function boot() {
    var hosts = document.querySelectorAll('[data-ngn]');
    for (var h = 0; h < hosts.length; h++) {
      var holder = hosts[h], dataEl = document.getElementById(holder.getAttribute('data-ngn'));
      if (!dataEl) continue;
      var items = JSON.parse(dataEl.textContent).items || [];
      for (var i = 0; i < items.length; i++) practice(holder, items[i], i, items.length);
    }
  }
  function practice(holder, item, i, n) {
    var card = el('section', {className: 'ngn-card', 'aria-labelledby': 'ngn-h-' + safeId(item.item_id)});
    add(card, el('h2', {className: 'ngn-h', id: 'ngn-h-' + safeId(item.item_id)}, 'Item ' + (i + 1) + ' of ' + n + ': ' + item.item_type.replace(/_/g, ' ')));
    add(holder, card);
    var btn = el('button', {type: 'button', className: 'btn ngn-check', 'aria-disabled': 'true'}, 'Check answer');
    var hint = el('p', {className: 'ngn-need'});
    var view = mount(card, item, {onChange: function (s) { gate(s.ready); }});
    function gate(r) {
      btn.setAttribute('aria-disabled', r.ok && !view.checked() ? 'false' : 'true');
      hint.textContent = view.checked() ? '' : r.message;
    }
    btn.addEventListener('click', function () {
      if (btn.getAttribute('aria-disabled') === 'true') {
        var r = view.ready();
        hint.textContent = r.message;
        return;
      }
      view.check();
      gate(view.ready());
      var fb = card.querySelector('.ngn-feedback');
      if (fb) fb.focus();
    });
    add(card, add(el('div', {className: 'ngn-actions'}), btn, hint));
    gate(view.ready());
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
}(typeof window !== 'undefined' ? window : this));
