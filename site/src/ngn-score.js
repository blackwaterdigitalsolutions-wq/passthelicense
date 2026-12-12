/* Pass the License NGN scoring library (NCLEX engine 1, issue #1564; master plan #1560). Plain ES5, no DOM.
   Scores any NCLEX item from its JSON (schema: site/ngn_items.py; authoring rules: docs/workflow/nclex.md
   sections 7 and 8) and a candidate response. scripts/test_ngn_score.cjs runs NCSBN's published worked
   examples against it, so a scoring change that breaks one fails CI.

   Scoring models (NCSBN NGN News Summer 2021 and the NCSBN scoring FAQ; docs/nclex-research.md section 4):
     zero_one     +1 per correct response, nothing taken off
     plus_minus   +1 per key picked, -1 per distractor picked, floored at 0 per scoring unit
                  (the whole item for SATA and highlight, each column for matrix MR, each group for MR grouping)
     rationale    +1 per cause/effect pair only when both parts are right (dyad 1 point; a triad, if an item
                  ever uses one, scores each of its two pairs)
     dichotomous  1 or 0 for the whole item (ordered response, calculation, hot spot)
   Highlight items read their model from the item (plus_minus by default, zero_one allowed): NCSBN has not
   published a highlight rule (master plan decision 4).

   Response shapes (what a renderer passes in):
     mc, hotspot_image                    "id"
     sata, select_n, highlight_*          ["id", ...]
     ordered_response                     ["id", ...] in the candidate's order
     mr_grouping                          {group: ["id", ...]}
     matrix_mc                            {row: column}
     matrix_mr                            {column: ["row", ...]}   (same shape as the key)
     dropdown_*, dnd_*                    {slot: "option or token id"}
     bowtie                               {condition: "id", actions: ["id", "id"], parameters: ["id", "id"]}
     calc_fib                             the typed text, e.g. "12.5"
   Missing parts score 0. Repeated ids count once. An id that is not on the item is ignored for keys but
   counts as a wrong pick under plus_minus, so a response cannot gain by sending extra ids.

   API:
     score(item, response)  -> {points, max, model, units: [{id, points, max}], note}
     maxPoints(item)        -> the item's maximum, from its layout and key (must equal item.max_points)
     ready(item, response)  -> {ok, message}: the UI constraint that enables Next (select N blocks pick N+1,
                               one per row, at least one per column or group, all slots filled, ...)
   Wording rule: results are raw points and percent of maximum, never a pass prediction. */
(function (root) {
  'use strict';

  var ROUNDING = {whole: 0, tenth: 1, hundredth: 2};

  function isArr(v) { return Object.prototype.toString.call(v) === '[object Array]'; }
  function obj(v) { return v && typeof v === 'object' && !isArr(v) ? v : {}; }
  function uniq(list) {
    var out = [], seen = {};
    if (!isArr(list)) return out;
    for (var i = 0; i < list.length; i++) {
      var k = String(list[i]);
      if (!seen[k]) { seen[k] = 1; out.push(k); }
    }
    return out;
  }
  function ids(opts) {
    var out = [];
    for (var i = 0; isArr(opts) && i < opts.length; i++) out.push(String(opts[i].id));
    return out;
  }
  function has(list, v) { for (var i = 0; i < list.length; i++) if (list[i] === v) return true; return false; }
  function keys(o) { var out = []; for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) out.push(k); return out; }

  /* plus_minus on one unit: +1 per key picked, -1 per other pick, floor 0. */
  function plusMinus(keyList, picked) {
    var k = uniq(keyList), p = uniq(picked), n = 0;
    for (var i = 0; i < p.length; i++) n += has(k, p[i]) ? 1 : -1;
    return n < 0 ? 0 : n;
  }
  /* zero_one over picks: +1 per key picked, nothing taken off. */
  function hits(keyList, picked) {
    var k = uniq(keyList), p = uniq(picked), n = 0;
    for (var i = 0; i < p.length; i++) if (has(k, p[i])) n++;
    return n;
  }
  function unit(id, points, max) { return {id: id, points: points, max: max}; }
  function slotNames(layout) {
    var re = /\{([a-z0-9_]+)\}/g, out = [], m, text = '';
    if (layout.table) {
      var rows = layout.table.rows || [];
      for (var r = 0; r < rows.length; r++) text += ' ' + rows[r].join(' ');
    } else {
      text = String(layout.text || '');
    }
    while ((m = re.exec(text))) out.push(m[1]);
    return out;
  }

  /* Calculation: the typed answer must be a plain number with a leading digit, rounded as the item says
     (trailing zeros are allowed: "12.50" for a hundredth rule reads as 12.5), within the key's tolerance. */
  function calcPoints(item, response) {
    var lay = obj(item.layout), key = obj(item.key), dec = ROUNDING[lay.rounding];
    var text = String(response == null ? '' : response).replace(/^\s+|\s+$/g, '');
    if (!/^\d+(\.\d+)?$/.test(text)) {
      return {p: 0, note: text === '' ? 'No answer.' : 'Enter a plain number with a leading zero, like 0.5 (no units or commas).'};
    }
    var frac = (text.split('.')[1] || '').replace(/0+$/, '');
    if (dec !== undefined && frac.length > dec) return {p: 0, note: 'Not rounded as the question asks.'};
    var tol = typeof key.tolerance === 'number' ? key.tolerance : 0;
    return {p: Math.abs(parseFloat(text) - key.answer) <= tol + 1e-9 ? 1 : 0, note: ''};
  }

  function score(item, response) {
    var t = item.item_type, lay = obj(item.layout), key = obj(item.key), units = [], note = '';
    var model = item.scoring_model, i, k, g;
    switch (t) {
      case 'mc':
      case 'hotspot_image':
        units.push(unit('item', response != null && String(response) === String(key.correct) ? 1 : 0, 1));
        break;
      case 'sata':
        units.push(unit('item', plusMinus(key.correct, response), uniq(key.correct).length));
        break;
      case 'select_n':
        var picks = uniq(response), n = lay.select;
        if (picks.length > n) { units.push(unit('item', 0, n)); note = 'More than ' + n + ' picked.'; }
        else units.push(unit('item', hits(key.correct, picks), n));
        break;
      case 'highlight_text':
      case 'highlight_table':
        model = model === 'zero_one' ? 'zero_one' : 'plus_minus';
        units.push(unit('item', model === 'zero_one' ? hits(key.correct, response) : plusMinus(key.correct, response),
                        uniq(key.correct).length));
        break;
      case 'mr_grouping':
        var groups = lay.groups || [], resp = obj(response), kc = obj(key.correct);
        for (i = 0; i < groups.length; i++) {
          g = String(groups[i].id);
          units.push(unit(g, plusMinus(kc[g], resp[g]), uniq(kc[g]).length));
        }
        break;
      case 'matrix_mc':
        var rows = ids(lay.rows), rm = obj(response), km = obj(key.correct);
        for (i = 0; i < rows.length; i++) {
          units.push(unit(rows[i], rm[rows[i]] != null && String(rm[rows[i]]) === String(km[rows[i]]) ? 1 : 0, 1));
        }
        break;
      case 'matrix_mr':
        var cols = ids(lay.columns), cm = obj(response), kc2 = obj(key.correct);
        for (i = 0; i < cols.length; i++) units.push(unit(cols[i], plusMinus(kc2[cols[i]], cm[cols[i]]), uniq(kc2[cols[i]]).length));
        break;
      case 'dropdown_cloze':
      case 'dropdown_table':
      case 'dnd_cloze':
        var slots = slotNames(lay), sr = obj(response), sk = obj(key.correct);
        for (i = 0; i < slots.length; i++) {
          k = slots[i];
          units.push(unit(k, sr[k] != null && String(sr[k]) === String(sk[k]) ? 1 : 0, 1));
        }
        break;
      case 'dropdown_rationale':
      case 'dnd_rationale':
        var pairs = key.pairs || [], pr = obj(response), pk = obj(key.correct);
        for (i = 0; i < pairs.length; i++) {
          var a = pairs[i][0], b = pairs[i][1];
          var right = pr[a] != null && pr[b] != null && String(pr[a]) === String(pk[a]) && String(pr[b]) === String(pk[b]);
          units.push(unit(a + '+' + b, right ? 1 : 0, 1));
        }
        break;
      case 'bowtie':
        // NCSBN FAQ: always 5 points, one per correct token; actions (and parameters) may sit in either slot.
        var br = obj(response);
        units.push(unit('condition', br.condition != null && String(br.condition) === String(key.condition) ? 1 : 0, 1));
        var sides = ['actions', 'parameters'];
        for (i = 0; i < 2; i++) {
          var side = sides[i], got = uniq(br[side]);
          units.push(unit(side, got.length > 2 ? 0 : hits(key[side], got), 2));
          if (got.length > 2) note = 'More than two ' + side + ' picked.';
        }
        break;
      case 'ordered_response':
        var seq = uniq(key.sequence), ord = uniq(response), same = ord.length === seq.length;
        for (i = 0; same && i < seq.length; i++) if (ord[i] !== seq[i]) same = false;
        units.push(unit('item', same ? 1 : 0, 1));
        break;
      case 'calc_fib':
        var c = calcPoints(item, response);
        units.push(unit('item', c.p, 1));
        note = c.note;
        break;
      default:
        throw new Error('ngn-score: unknown item_type ' + t);
    }
    var pts = 0, max = 0;
    for (i = 0; i < units.length; i++) { pts += units[i].points; max += units[i].max; }
    return {points: pts, max: max, model: model, units: units, note: note};
  }

  function maxPoints(item) { return score(item, null).max; }

  /* The UI constraint that enables Next (the item's ui_constraints). */
  function ready(item, response) {
    var t = item.item_type, lay = obj(item.layout), i, k;
    var no = function (m) { return {ok: false, message: m}; };
    switch (t) {
      case 'mc':
      case 'hotspot_image':
        return response != null && response !== '' ? {ok: true, message: ''} : no('Select an answer.');
      case 'sata':
      case 'highlight_text':
      case 'highlight_table':
        return uniq(response).length ? {ok: true, message: ''} : no('Select at least one.');
      case 'select_n':
        var n = uniq(response).length;
        return n === lay.select ? {ok: true, message: ''} : no('Select ' + lay.select + '.');
      case 'ordered_response':
        return uniq(response).length === ids(lay.options).length ? {ok: true, message: ''} : no('Place every option in order.');
      case 'calc_fib':
        return String(response == null ? '' : response).replace(/\s/g, '') !== '' ? {ok: true, message: ''} : no('Enter your answer.');
      case 'mr_grouping':
        var gr = obj(response);
        for (i = 0; i < (lay.groups || []).length; i++) {
          if (!uniq(gr[lay.groups[i].id]).length) return no('Select at least one in each group.');
        }
        return {ok: true, message: ''};
      case 'matrix_mc':
        var mm = obj(response), rows = ids(lay.rows);
        for (i = 0; i < rows.length; i++) if (mm[rows[i]] == null) return no('Choose one answer in each row.');
        return {ok: true, message: ''};
      case 'matrix_mr':
        var mr = obj(response), cols = ids(lay.columns);
        for (i = 0; i < cols.length; i++) if (!uniq(mr[cols[i]]).length) return no('Select at least one in each column.');
        return {ok: true, message: ''};
      case 'dropdown_cloze':
      case 'dropdown_table':
      case 'dropdown_rationale':
      case 'dnd_cloze':
      case 'dnd_rationale':
        var sr = obj(response), slots = slotNames(lay), used = {};
        for (i = 0; i < slots.length; i++) {
          k = sr[slots[i]];
          if (k == null || k === '') return no(t.indexOf('dnd') === 0 ? 'Fill every target.' : 'Make a choice in every drop-down.');
          if (t.indexOf('dnd') === 0) {
            if (used[k]) return no('Each word can be placed once.');
            used[k] = 1;
          }
        }
        return {ok: true, message: ''};
      case 'bowtie':
        var br = obj(response);
        return br.condition != null && uniq(br.actions).length === 2 && uniq(br.parameters).length === 2 ?
          {ok: true, message: ''} : no('Fill all five places: one condition, two actions and two parameters.');
      default:
        return no('Unknown item type.');
    }
  }

  var api = {score: score, maxPoints: maxPoints, ready: ready, ROUNDING: ROUNDING};
  if (typeof module === 'object' && module && module.exports) { module.exports = api; return; }
  root.PTL_NGN_SCORE = api;
}(typeof window !== 'undefined' ? window : this));
