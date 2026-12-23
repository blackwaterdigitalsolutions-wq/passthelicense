// Issue #1753: the practice check on exam pages (site/src/progress.js) reports what was measured and never a verdict.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {check, MIN, REVISIT} = require('../site/src/progress.js');
const names = {A: 'Alpha', B: 'Beta', C: 'Gamma'}, outline = [{A: 50, B: 30, C: 20}];
const run = (tally, hist, o = outline) => check(o, names, tally, hist || []);

// Nothing answered
let r = run({});
assert.equal(r.answered, 0); assert.equal(r.covered, 0); assert.equal(r.score, null);
assert.equal(r.next.type, 'cover'); assert.equal(r.next.topic.k, 'A', 'the biggest open topic comes first');
// A topic counts at MIN answers, not before
r = run({A: [9, MIN - 1]});
assert.equal(r.covered, 0); assert.equal(r.score, null); assert.equal(r.topics[0].enough, false);
r = run({A: [8, MIN]});
assert.equal(r.covered, 50); assert.equal(r.score, 80, 'shown at exactly half the outline'); assert.equal(r.next.topic.k, 'B');
// Under half the outline: no combined figure
r = run({B: [10, 10]});
assert.equal(r.covered, 30); assert.equal(r.score, null);
// Weighted by the outline, not by how many questions were answered
r = run({A: [10, 10], B: [50, 100]});
assert.equal(r.covered, 80); assert.equal(r.score, Math.round((50 * 1 + 30 * 0.5) / 80 * 100)); assert.equal(r.weighted, true);
// Everything practiced: revisit the lowest topic under the cue, otherwise a full test
r = run({A: [9, 10], B: [6, 10], C: [5, 10]});
assert.equal(r.covered, 100); assert.deepEqual([r.next.type, r.next.topic.k], ['revisit', 'C']);
r = run({A: [9, 10], B: [REVISIT / 10, 10], C: [8, 10]});
assert.equal(r.next.type, 'test');
// 100% coverage only when every topic is practiced
r = check([{A: 999, B: 1}], names, {A: [500, 500]}, []);
assert.equal(r.covered, 99);
// Equal weights
r = run({A: [5, 10]}, [], [{A: 1, B: 1}]);
assert.equal(r.weighted, false); assert.equal(r.covered, 50);
// Several outlines (real estate vendors): the one practiced most; the first on a tie
const two = [{A: 60, B: 20}, {A: 10, C: 70}];
assert.deepEqual(run({}, [], two).topics.map(t => t.k), ['A', 'B']);
assert.deepEqual(run({A: [5, 10], C: [5, 10]}, [], two).topics.map(t => t.k), ['A', 'C']);
// Topics the page does not name, and damaged storage, are ignored
r = run({Z: [5, 10], A: 'x', B: [3], C: [12, 10]});
assert.equal(r.answered, 10); assert.equal(r.topics[2].pct, 100, 'right can never exceed seen');
assert.equal(check([], names, {}, []), null); assert.equal(check(null, names, null, null), null);
// Last three whole-exam scores, oldest first; one-section quizzes stay out
r = run({}, [{pct: 40, n: 10}, {pct: 50, n: 20}, {pct: 90, n: 10, section: 'A'}, {pct: 60, n: 75, mode: 'sim-85'}, {pct: 88, n: 10, mode: 'quiz'}, {pct: 77, n: 6, mode: 'cases'}, {pct: 70}]);
assert.deepEqual(r.recent, [{pct: 50, n: 20}, {pct: 60, n: 75}, {pct: 70, n: 0}]);

// Wording (#233, #297): no readiness, pass or fail claim in anything the card says
const src = fs.readFileSync(__dirname + '/../site/src/progress.js', 'utf8');
const card = src.slice(src.indexOf('// Practice check (#1753)'), src.indexOf('  if(weak.length){'));
const said = (card.match(/'(?:[^'\\]|\\.)*'/g) || []).join(' ');
assert.match(said, /not an official score and does not predict your exam result/);
assert.doesNotMatch(said, /nothing is sent/i, 'NCLEX pages do collect anonymous answers');
assert.doesNotMatch(said, /\bready\b|readiness|\bpass(ed|ing)?\b|\bfail|on track|guarantee|likely/i);
console.log('practice check fixtures passed');
