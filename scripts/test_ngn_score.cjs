// Run with: node scripts/test_ngn_score.cjs (Node's built-in modules only).
// NGN scoring library regressions (NCLEX engine 1, #1564). The first block is NCSBN's published worked
// examples (NGN News Summer 2021 and the NCSBN scoring FAQ, as verified in docs/nclex-research.md section 4):
// a scoring change that breaks one of them fails CI.
const assert = require('node:assert/strict');
const S = require('../site/src/ngn-score.js');

const opts = (p, n) => Array.from({length: n}, (_, i) => ({id: p + (i + 1), text: 'Option ' + p + (i + 1)}));
const pts = (item, r) => S.score(item, r).points;
let n = 0;
const eq = (a, b, m) => { assert.deepEqual(a, b, m); n++; };

// ---------------------------------------------------------------- items (shapes as in site/ngn_items.py)
const sata = {item_type: 'sata', scoring_model: 'plus_minus', layout: {options: opts('o', 7)},
  key: {correct: ['o1', 'o2', 'o3', 'o4']}};
const selectN = {item_type: 'select_n', scoring_model: 'zero_one', layout: {options: opts('o', 8), select: 4},
  key: {correct: ['o1', 'o2', 'o3', 'o4']}};
const matrixMC = {item_type: 'matrix_mc', scoring_model: 'zero_one',
  layout: {rows: opts('r', 5), columns: opts('c', 3)},
  key: {correct: {r1: 'c1', r2: 'c2', r3: 'c3', r4: 'c1', r5: 'c2'}}};
const matrixMR = {item_type: 'matrix_mr', scoring_model: 'plus_minus',
  layout: {rows: opts('r', 5), columns: opts('c', 3)},
  key: {correct: {c1: ['r1'], c2: ['r2'], c3: ['r3', 'r4']}}};
const grouping = {item_type: 'mr_grouping', scoring_model: 'plus_minus', layout: {groups: [
  {id: 'g1', label: 'A', options: opts('a', 4)}, {id: 'g2', label: 'B', options: opts('b', 4)},
  {id: 'g3', label: 'C', options: opts('c', 4)}]},
  key: {correct: {g1: ['a1', 'a2'], g2: ['b1'], g3: ['c1', 'c2']}}};
const slots3 = {s1: opts('a', 3), s2: opts('b', 3), s3: opts('c', 3)};
const cloze = {item_type: 'dropdown_cloze', scoring_model: 'zero_one',
  layout: {text: 'Give {s1} because of {s2}, then watch {s3}.', slots: slots3},
  key: {correct: {s1: 'a1', s2: 'b2', s3: 'c3'}}};
const table = {item_type: 'dropdown_table', scoring_model: 'zero_one',
  layout: {table: {columns: ['Finding', 'Meaning'], rows: [['A', '{s1}'], ['B', '{s2}'], ['C', '{s3}']]}, slots: slots3},
  key: {correct: {s1: 'a2', s2: 'b2', s3: 'c2'}}};
const bowtie = {item_type: 'bowtie', scoring_model: 'zero_one',
  layout: {condition: opts('k', 4), actions: opts('a', 5), parameters: opts('m', 5)},
  key: {condition: 'k2', actions: ['a1', 'a4'], parameters: ['m2', 'm3']}};

// ---------------------------------------------------------------- NCSBN worked examples
eq(pts(sata, ['o1', 'o2', 'o3', 'o6']), 2, 'SATA: 3 keys + 1 distractor = 2');
eq(pts(matrixMR, {c1: ['r2'], c2: ['r1', 'r3'], c3: ['r3']}), 1, 'matrix MR: columns 0, -2 -> 0, 1 = 1');
eq(S.score(matrixMR, {c1: ['r2'], c2: ['r1', 'r3'], c3: ['r3']}).units.map(u => u.points), [0, 0, 1]);
eq(pts(matrixMC, {r1: 'c1', r2: 'c2', r3: 'c3', r4: 'c1', r5: 'c3'}), 4, 'matrix MC: 4 of 5 rows');
eq(pts(selectN, ['o1', 'o2', 'o3', 'o8']), 3, 'select 4: 3 keys + 1 distractor = 3');
eq(pts(cloze, {s1: 'a1', s2: 'b2', s3: 'c1'}), 2, 'drop-down cloze: 2 of 3');
eq(S.score(bowtie, {condition: 'k2', actions: ['a1', 'a4'], parameters: ['m2', 'm5']}), {
  points: 4, max: 5, model: 'zero_one', note: '',
  units: [{id: 'condition', points: 1, max: 1}, {id: 'actions', points: 2, max: 2}, {id: 'parameters', points: 1, max: 2}]},
  'bow-tie: condition, both actions, 1 of 2 parameters = 4 of 5');
const g = S.score(grouping, {g1: ['a1', 'a2'], g2: ['b1', 'b3'], g3: ['c1', 'c2', 'c4']});
eq([g.points, g.max, g.units.map(u => u.points)], [3, 5, [2, 0, 1]], 'MR grouping: groups 2, 0, 1 = 3 of 5');
eq(pts(table, {s1: 'a2', s2: 'b1', s3: 'c2'}), 2, 'drop-down table: 2 of 3');

// ---------------------------------------------------------------- floor rule
eq(pts(sata, ['o5', 'o6', 'o7']), 0, 'SATA never goes below 0');
eq(pts(sata, ['o1', 'o5', 'o6', 'o7']), 0, 'SATA 1 key + 3 distractors = 0, not -2');
eq(pts(grouping, {g1: ['a3', 'a4'], g2: ['b1'], g3: ['c1', 'c2']}), 3, 'a group below 0 does not reduce the others');
eq(pts(matrixMR, {c1: ['r1', 'r2', 'r3', 'r4', 'r5'], c2: ['r2'], c3: ['r3', 'r4']}), 3, 'a column below 0 does not reduce the others');

// ---------------------------------------------------------------- full marks and maxima
eq(S.maxPoints(sata), 4);
eq(S.maxPoints(selectN), 4);
eq(S.maxPoints(matrixMC), 5);
eq(S.maxPoints(matrixMR), 4);
eq(S.maxPoints(grouping), 5);
eq(S.maxPoints(cloze), 3);
eq(S.maxPoints(table), 3);
eq(S.maxPoints(bowtie), 5);
eq(pts(sata, ['o1', 'o2', 'o3', 'o4']), 4);
eq(pts(bowtie, {condition: 'k2', actions: ['a4', 'a1'], parameters: ['m3', 'm2']}), 5, 'bow-tie tokens score in either slot on their side');
eq(pts(sata, null), 0, 'no response scores 0');
eq(pts(sata, ['o1', 'o1', 'o1']), 1, 'a repeated id counts once');
eq(pts(sata, ['o1', 'o2', 'o3', 'o4', 'zz']), 3, 'an id not on the item counts as a wrong pick');
eq(pts(selectN, ['o1', 'o2', 'o3', 'o4', 'o5']), 0, 'select N: more than N picks scores 0 (the UI blocks it)');
eq(pts(bowtie, {condition: 'k2', actions: ['a1', 'a4', 'a2'], parameters: ['m2', 'm3']}), 3, 'bow-tie: three actions score 0 on that side');

// ---------------------------------------------------------------- single-answer and dichotomous types
const mc = {item_type: 'mc', scoring_model: 'zero_one', layout: {options: opts('o', 4)}, key: {correct: 'o3'}};
eq([pts(mc, 'o3'), pts(mc, 'o1'), pts(mc, null), S.maxPoints(mc)], [1, 0, 0, 1]);
const hot = {item_type: 'hotspot_image', scoring_model: 'dichotomous', layout: {regions: [{id: 'p1'}, {id: 'p2'}]}, key: {correct: 'p2'}};
eq([pts(hot, 'p2'), pts(hot, 'p1')], [1, 0]);
const ord = {item_type: 'ordered_response', scoring_model: 'dichotomous', layout: {options: opts('o', 4)},
  key: {sequence: ['o3', 'o1', 'o4', 'o2']}};
eq([pts(ord, ['o3', 'o1', 'o4', 'o2']), pts(ord, ['o3', 'o1', 'o2', 'o4']), pts(ord, ['o3', 'o1', 'o4'])], [1, 0, 0],
   'ordered response is all-or-nothing');

// ---------------------------------------------------------------- rationale (dyad; triad scores per pair)
const dyad = {item_type: 'dropdown_rationale', scoring_model: 'rationale',
  layout: {text: 'At risk for {s1} as evidenced by {s2}.', slots: {s1: opts('a', 3), s2: opts('b', 4)}},
  key: {correct: {s1: 'a2', s2: 'b3'}, pairs: [['s1', 's2']]}};
eq([pts(dyad, {s1: 'a2', s2: 'b3'}), pts(dyad, {s1: 'a2', s2: 'b1'}), pts(dyad, {s1: 'a1', s2: 'b3'}), S.maxPoints(dyad)],
   [1, 0, 0, 1], 'dyad: 1 point only when both parts are right');
const triad = {item_type: 'dnd_rationale', scoring_model: 'rationale',
  layout: {text: '{s1} as shown by {s2} and {s3}.', tokens: opts('t', 6)},
  key: {correct: {s1: 't1', s2: 't2', s3: 't3'}, pairs: [['s1', 's2'], ['s1', 's3']]}};
eq([pts(triad, {s1: 't1', s2: 't2', s3: 't3'}), pts(triad, {s1: 't1', s2: 't2', s3: 't4'}), pts(triad, {s1: 't5', s2: 't2', s3: 't3'})],
   [2, 1, 0], 'triad (if ever used): each pair scores on its own; a wrong cause loses both');
const dnd = {item_type: 'dnd_cloze', scoring_model: 'zero_one', layout: {text: 'First {s1}, then {s2}.', tokens: opts('t', 5)},
  key: {correct: {s1: 't1', s2: 't4'}}};
eq([pts(dnd, {s1: 't1', s2: 't4'}), pts(dnd, {s1: 't4', s2: 't1'}), pts(dnd, {s1: 't1'})], [2, 0, 1]);

// ---------------------------------------------------------------- highlight reads its model from the item
const hl = {item_type: 'highlight_text', scoring_model: 'plus_minus',
  layout: {segments: [{text: 'Client'}].concat(opts('h', 8))}, key: {correct: ['h2', 'h5', 'h7']}};
eq(pts(hl, ['h2', 'h5', 'h1']), 1, 'highlight +/-: 2 keys - 1 distractor');
eq(pts(Object.assign({}, hl, {scoring_model: 'zero_one'}), ['h2', 'h5', 'h1']), 2, 'highlight set to 0/1: no penalty');
eq(S.score(hl, ['h2']).model, 'plus_minus');
eq(S.score(Object.assign({}, hl, {item_type: 'highlight_table', scoring_model: undefined}), ['h2']).model, 'plus_minus',
   'highlight defaults to +/- when the item does not say');

// ---------------------------------------------------------------- calculation
const calc = (rounding, answer, tolerance) => ({item_type: 'calc_fib', scoring_model: 'dichotomous',
  layout: {units: 'mL/hr', rounding: rounding}, key: {answer: answer, tolerance: tolerance || 0}});
const tenth = calc('tenth', 12.5);
eq([pts(tenth, '12.5'), pts(tenth, ' 12.5 '), pts(tenth, '12.50'), pts(tenth, '12.6')], [1, 1, 1, 0]);
eq([pts(tenth, '12.48'), pts(tenth, '12.5 mL'), pts(tenth, '1,2.5'), pts(tenth, '')], [0, 0, 0, 0]);
eq(S.score(tenth, '12.48').note, 'Not rounded as the question asks.');
const half = calc('tenth', 0.5);
eq([pts(half, '0.5'), pts(half, '.5')], [1, 0], 'a leading zero is required (Joint Commission Do Not Use list)');
eq(S.score(half, '.5').note.indexOf('leading zero') > 0, true);
const whole = calc('whole', 125);
eq([pts(whole, '125'), pts(whole, '125.0'), pts(whole, '124'), pts(calc('whole', 125, 1), '124')], [1, 1, 0, 1],
   'trailing zeros are read as the same number; tolerance widens the match');

// ---------------------------------------------------------------- ready(): the UI constraint behind Next
const ok = (item, r) => S.ready(item, r).ok;
eq([ok(mc, null), ok(mc, 'o1')], [false, true]);
eq([ok(sata, []), ok(sata, ['o2'])], [false, true]);
eq([ok(selectN, ['o1', 'o2', 'o3']), ok(selectN, ['o1', 'o2', 'o3', 'o4']), ok(selectN, ['o1', 'o2', 'o3', 'o4', 'o5'])],
   [false, true, false], 'select N needs exactly N');
eq([ok(matrixMC, {r1: 'c1'}), ok(matrixMC, {r1: 'c1', r2: 'c1', r3: 'c1', r4: 'c1', r5: 'c1'})], [false, true]);
eq([ok(matrixMR, {c1: ['r1'], c2: ['r1']}), ok(matrixMR, {c1: ['r1'], c2: ['r1'], c3: ['r1']})], [false, true]);
eq([ok(grouping, {g1: ['a1'], g2: ['b1']}), ok(grouping, {g1: ['a1'], g2: ['b1'], g3: ['c3']})], [false, true]);
eq([ok(cloze, {s1: 'a1', s2: 'b1'}), ok(cloze, {s1: 'a1', s2: 'b1', s3: 'c1'})], [false, true]);
eq([ok(dnd, {s1: 't1', s2: 't1'}), ok(dnd, {s1: 't1', s2: 't2'})], [false, true], 'a token fills one target');
eq([ok(bowtie, {condition: 'k1', actions: ['a1'], parameters: ['m1', 'm2']}),
    ok(bowtie, {condition: 'k1', actions: ['a1', 'a2'], parameters: ['m1', 'm2']})], [false, true]);
eq([ok(ord, ['o1', 'o2']), ok(ord, ['o4', 'o3', 'o2', 'o1'])], [false, true]);
eq([ok(tenth, ' '), ok(tenth, '3')], [false, true]);
assert.throws(() => S.score({item_type: 'essay'}, 'x'), /unknown item_type/);

console.log(`ngn-score: ${n} checks passed`);
