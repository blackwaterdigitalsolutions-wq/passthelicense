// Issue #233: checks for quiz results wording. Runs the results-copy block of site/src/quiz.js as written.
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const src = fs.readFileSync(__dirname + '/../site/src/quiz.js', 'utf8');
const a = src.indexOf('/* results-copy:start'), b = src.indexOf('/* results-copy:end */');
assert(a > 0 && b > a, 'results-copy markers missing');
const ctx = {}; vm.createContext(ctx);
vm.runInContext(src.slice(a, b) + ';this.api={describeResult,scopeText,resultTone,isBroadSet,WEAK_TOPIC,STUDY_TARGET};', ctx);
const { describeResult: d, scopeText, resultTone, WEAK_TOPIC } = ctx.api;
const items = (g, s, st) => [].concat(Array(g).fill({ line: 'Life' }), Array(s).fill({ line: 'Life', st: st || 'CA' }));
const base = { pct: 100, correct: 5, n: 5, unanswered: 0, kind: 'built', fixedSec: 'x', items: items(5, 0), states: { CA: 'California' }, official: null, scopeOk: false };
const bad = /exam[- ]ready|ready for the (real )?exam|you (will|should) pass|not passing|you passed|you failed|guarantee/i;
let n = 0; const ok = (c, m) => { assert(c, m); n++; };
const claims = t => t.replace(/not whether you are ready for the exam/g, '');
const all = r => [r.headline, r.sub, r.scope, r.target, r.official].join(' ');

// short topic quiz, perfect score
let r = d(base);
ok(r.tone === 'strong' && !r.broad && /topic quiz/.test(r.headline), 'short topic quiz is a topic quiz, not broad');
ok(!bad.test(claims(r.headline + r.sub + r.target)), 'perfect topic quiz must not claim readiness: ' + all(r));
ok(/not whether you are ready/.test(r.target), 'short set says it does not show readiness');
// short practice set (built, 10 q)
r = d(Object.assign({}, base, { fixedSec: '', n: 10, correct: 10, items: items(10, 0) }));
ok(!r.broad && /practice set/.test(r.headline) && /not whether you are ready/.test(r.target), 'short practice set not broad');
// retry and drill and saved
for (const [k, w] of [['retry', 'retry set'], ['drill', 'topic drill'], ['saved', 'review set']]) {
  r = d(Object.assign({}, base, { kind: k, fixedSec: '', n: 40, correct: 40, pct: 100, items: items(40, 0) }));
  ok(!r.broad && r.headline.endsWith(w) && !bad.test(claims(all(r))), k + ' set is never broad');
}
// unknown kind (older saved run) stays neutral
r = d(Object.assign({}, base, { kind: '', fixedSec: '', n: 100, correct: 100, items: items(100, 0) }));
ok(!r.broad, 'run without kind is not broad');
// broad set, no official score: neutral fallback
const broad = Object.assign({}, base, { fixedSec: '', n: 100, correct: 85, pct: 85, items: items(70, 30), scopeOk: true });
r = d(broad);
ok(r.broad && !r.comparable && /Passing scores differ by state and license/.test(r.official), 'unknown threshold falls back');
ok(!/70%/.test(all(r)), 'no hard-coded 70 rule');
// broad set with CA 60%: comparable, shows 60 not 70
r = d(Object.assign({}, broad, { pct: 65, correct: 65, official: { pct: 60, name: 'California life and health' } }));
ok(r.comparable && /60%/.test(r.official) && /at or above/.test(r.official) && !/70%/.test(all(r)), 'CA 60 compared');
ok(/study target is 80%/.test(r.target) && /not an official passing score/.test(r.target), 'study target distinct from official');
ok(/does not predict a real exam result/.test(r.official), 'no guarantee implied');
r = d(Object.assign({}, broad, { pct: 55, correct: 55, official: { pct: 60, name: 'California life and health' } }));
ok(/below that mark/.test(r.official), 'below official');
// official exists but scope not full mix (general-only / state-only / single line): not compared
r = d(Object.assign({}, broad, { scopeOk: false, official: { pct: 60, name: 'California life and health' } }));
ok(!r.comparable && /not comparable/.test(r.official) && !/at or above|below that/.test(r.official), 'narrow scope not compared');
// official exists but short set: not compared
r = d(Object.assign({}, base, { official: { pct: 60, name: 'California life and health' }, scopeOk: true }));
ok(!r.comparable, 'short set never compared to official');
// tone, colour, seal agree
ok(resultTone(80) === 'strong' && resultTone(79) === 'building' && resultTone(60) === 'building' && resultTone(59) === 'review', 'tone edges');
for (const p of [100, 85, 80, 70, 60, 40, 0]) {
  r = d(Object.assign({}, base, { pct: p }));
  const t = r.tone;
  ok(r.seal === (t === 'strong') && r.color === { strong: 'var(--ok)', building: 'var(--link)', review: 'var(--muted)' }[t], 'headline/color/seal agree at ' + p);
  ok(!/Weak|Fail|Not passing|Exam ready/i.test(r.headline), 'neutral headline at ' + p);
}
// unanswered wording
r = d(Object.assign({}, base, { n: 10, correct: 6, pct: 60, unanswered: 3 }));
ok(/3 unanswered questions count as wrong/.test(r.sub), 'unanswered plural');
r = d(Object.assign({}, base, { n: 10, correct: 6, pct: 60, unanswered: 1 }));
ok(/1 unanswered question counts as wrong/.test(r.sub), 'unanswered singular');
// scope text
ok(scopeText(items(5, 0), {}) === 'Measured: 5 general Life questions. No state law questions were included.', 'general-only');
ok(scopeText(items(0, 3), { CA: 'California' }) === 'Measured: 3 California law questions. No general questions were included.', 'state-only');
ok(scopeText(items(1, 1), { CA: 'California' }) === 'Measured: 1 general Life question, 1 California law question.', 'mixed + singular');
ok(scopeText([{ line: 'Life', st: 'ZZ' }], {}) === 'Measured: 1 ZZ law question. No general questions were included.', 'unknown state code');
ok(WEAK_TOPIC === 70, 'weak-topic cue kept as study cue');
console.log('results copy: ' + n + ' checks passed');
