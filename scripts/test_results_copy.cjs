// Issue #233: checks for quiz results wording. Runs the results-copy block of site/src/quiz.js as written.
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const src = fs.readFileSync(__dirname + '/../site/src/quiz.js', 'utf8');
const a = src.indexOf('/* results-copy:start'), b = src.indexOf('/* results-copy:end */');
assert(a > 0 && b > a, 'results-copy markers missing');
const ctx = {}; vm.createContext(ctx);
vm.runInContext(src.slice(a, b) + ';this.api={describeResult,scopeText,resultTone,isBroadSet,shareLine,WEAK_TOPIC,STUDY_TARGET};', ctx);
const safeUrlFn = (src.match(/function safeUrl\(u\)\{.*?\}/) || [])[0];
const safeHrefFn = (src.match(/function safeHref\(u\)\{.*?\}/) || [])[0];
assert(safeUrlFn && safeHrefFn, 'safeUrl / safeHref functions missing in quiz.js');

const fcSrc = fs.readFileSync(__dirname + '/../site/src/flashcards.js', 'utf8');
const fcSafeHrefFn = (fcSrc.match(/function safeHref\(u\)\{.*?\}/) || [])[0];
assert(fcSafeHrefFn, 'safeHref function missing in flashcards.js');

const termSrc = fs.readFileSync(__dirname + '/../site/src/termlinks.js', 'utf8');
const termSafeHrefFn = (termSrc.match(/function safeHref\(u\)\{.*?\}/) || [])[0];
assert(termSafeHrefFn, 'safeHref function missing in termlinks.js');

const studySrc = fs.readFileSync(__dirname + '/../site/src/study-layout.js', 'utf8');
const studySafeHrefFn = (studySrc.match(/function safeHref\(u\)\{.*?\}/) || [])[0];
assert(studySafeHrefFn, 'safeHref function missing in study-layout.js');

vm.runInContext(safeUrlFn + ';' + safeHrefFn + ';this.safeUrl=safeUrl;this.safeHref=safeHref;this.fcSafeHref=' + fcSafeHrefFn.replace('function safeHref', 'function') + ';this.termSafeHref=' + termSafeHrefFn.replace('function safeHref', 'function') + ';this.studySafeHref=' + studySafeHrefFn.replace('function safeHref', 'function') + ';', ctx);
const { describeResult: d, scopeText, resultTone, shareLine, WEAK_TOPIC } = ctx.api;
const { safeUrl, safeHref, fcSafeHref, termSafeHref, studySafeHref } = ctx;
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
// issue #394: exam mode is a practice exam; practice mode and special sets keep their wording
r = d(Object.assign({}, base, { fixedSec: '', n: 10, correct: 5, pct: 50, items: items(10, 0), mode: 'exam', official: { pct: 70, name: 'X' } }));
ok(/practice exam/.test(r.headline) && /practice exam/.test(r.sub) && !/practice set/.test(r.headline + r.sub), 'exam mode says practice exam');
r = d(Object.assign({}, base, { fixedSec: '', n: 10, correct: 5, pct: 50, items: items(10, 0), mode: 'practice' }));
ok(/practice set/.test(r.headline), 'practice mode keeps practice set');
r = d(Object.assign({}, base, { fixedSec: '', kind: 'retry', n: 10, correct: 5, pct: 50, items: items(10, 0), mode: 'exam' }));
ok(/retry set/.test(r.headline), 'retry keeps its own noun in exam mode');
r = d(Object.assign({}, base, { fixedSec: '', n: 100, correct: 50, pct: 50, items: items(70, 30), scopeOk: true, mode: 'exam', official: { pct: 70, name: 'X' } }));
ok(/A practice exam does not predict a real exam result/.test(r.official) && !bad.test(claims(all(r))), 'exam mode official line uses practice exam');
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
// Issue #292: side-by-side strip, plain numbers only
const keys = x => x.marks.map(m => m.k).join('|');
ok(keys(r) === 'Your score|Official pass mark|Our study target' && r.marks[0].v === '65%' && r.marks[1].v === '60%' && r.marks[2].v === '80%', 'comparable strip: ' + JSON.stringify(r.marks));
ok(!r.marks.some(m => bad.test(m.k + ' ' + m.v + ' ' + m.d) || /below|above|pass(ed)?$|fail/i.test(m.d)), 'strip has no verdict words');
ok(keys(d(broad)) === 'Your score|Our study target', 'no official mark in strip when none is verified');
ok(keys(d(Object.assign({}, broad, { scopeOk: false, official: { pct: 60, name: 'California life and health' } }))) === 'Your score|Our study target', 'narrow scope keeps the official mark out of the strip');
// #706: every set gets the strip; short sets show score and target only, and the target says it is for longer tests
ok(keys(d(base)) === 'Your score|Our study target' && d(base).marks[1].d === 'On longer practice tests', 'short sets get score and target, no official mark: ' + JSON.stringify(d(base).marks));
ok(!d(base).marks.some(m => bad.test(m.k + ' ' + m.v + ' ' + m.d) || /below|above|pass(ed)?$|fail/i.test(m.d)), 'short-set strip has no verdict words');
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
// Issue #297: the shareable line is neutral and says what was measured
let sl = shareLine({ pct: 84, n: 100, noun: 'practice set', items: items(70, 30, 'TX'), states: { TX: 'Texas' }, scope: ['Life', 'Health'] });
ok(sl === 'I scored 84% on a 100-question Texas Life and Health practice set at passthelicense.com', 'share line example: ' + sl);
sl = shareLine({ pct: 100, n: 8, noun: 'topic quiz', items: items(8, 0), states: {}, scope: ['Life'] });
ok(sl === 'I scored 100% on an 8-question Life topic quiz at passthelicense.com', 'article and general-only: ' + sl);
sl = shareLine({ pct: 50, n: 11, noun: 'retry set', items: items(5, 6, 'CA'), states: { CA: 'California' }, scope: [] });
ok(sl === 'I scored 50% on an 11-question California retry set at passthelicense.com', 'no scope, one state: ' + sl);
sl = shareLine({ pct: 70, n: 20, noun: 'practice set', items: [{ line: 'Life', st: 'CA' }, { line: 'Life', st: 'TX' }], states: { CA: 'California', TX: 'Texas' }, scope: ['Property', 'Casualty'] });
ok(sl === 'I scored 70% on a 20-question Property and Casualty practice set at passthelicense.com', 'two states: no single state named: ' + sl);
for (const p of [0, 40, 59, 60, 79, 80, 100]) {
  sl = shareLine({ pct: p, n: 30, noun: 'practice set', items: items(30, 0), states: {}, scope: ['Life'] });
  ok(!bad.test(sl) && !/ready|pass|fail|verdict/i.test(sl.replace('passthelicense.com', '')) && /^[\x20-\x7e]+$/.test(sl), 'neutral, ASCII share line at ' + p + ': ' + sl);
}
ok(WEAK_TOPIC === 70, 'weak-topic cue kept as study cue');

// URL protocol sanitization checks (prevents DOM XSS via javascript: or data: URIs)
ok(safeUrl('https://legislature.state.gov/sec123') === 'https://legislature.state.gov/sec123', 'valid https URL allowed');
ok(safeUrl('http://example.com') === 'http://example.com', 'valid http URL allowed');
ok(safeUrl('javascript:alert(1)') === '', 'javascript: URI blocked');
ok(safeUrl('data:text/html,<script>alert(1)</script>') === '', 'data: URI blocked');
ok(safeUrl('') === '' && safeUrl(null) === '' && safeUrl(undefined) === '', 'empty/invalid input returns empty string');

ok(safeHref('/property-casualty/general-provisions') === '/property-casualty/general-provisions', 'relative pathname allowed');
ok(safeHref('https://passthelicense.com/topic') === 'https://passthelicense.com/topic', 'absolute http/https URL allowed');
ok(safeHref('#top') === '#top', 'hash fragment allowed');
for (const fn of [safeHref, fcSafeHref, termSafeHref]) {
  ok(fn('/property-casualty/general-provisions') === '/property-casualty/general-provisions', 'relative pathname allowed');
  ok(fn('../life-health-practice-test.html') === '../life-health-practice-test.html', 'parent-relative path allowed');
  ok(fn('./test.html') === './test.html', 'current-directory path allowed');
  ok(fn('https://passthelicense.com/topic') === 'https://passthelicense.com/topic', 'absolute http/https URL allowed');
  ok(fn('#top') === '#top', 'hash fragment allowed');
  ok(fn('//evil.com') === '#', 'protocol-relative URL in safeHref blocked');
  ok(fn('/\\evil.com') === '#', 'backslash protocol-relative URL in safeHref blocked');
  ok(fn('/\\\\evil.com') === '#', 'double backslash protocol-relative URL in safeHref blocked');
  ok(fn('javascript:alert(1)') === '#', 'javascript: URI in safeHref blocked and falls back to #');
  ok(fn('data:text/html,test') === '#', 'data: URI in safeHref blocked and falls back to #');
  ok(fn('vbscript:msgbox(1)') === '#', 'vbscript: URI in safeHref blocked and falls back to #');
}

ok(studySafeHref('/states/california-life-and-health-practice-exam.html') === '/states/california-life-and-health-practice-exam.html', 'valid state page path allowed');
ok(studySafeHref('../states/texas-life-and-health-practice-exam.html') === '../states/texas-life-and-health-practice-exam.html', 'relative state path allowed');
ok(studySafeHref('javascript:alert(1)') === '', 'javascript URI blocked in study-layout safeHref');
ok(studySafeHref('data:text/html,test') === '', 'data URI blocked in study-layout safeHref');
ok(studySafeHref('vbscript:msgbox(1)') === '', 'vbscript URI blocked in study-layout safeHref');
ok(studySafeHref('//evil.com') === '', 'protocol-relative URL blocked in study-layout safeHref');
ok(studySafeHref('/\\evil.com') === '', 'backslash protocol-relative URL blocked in study-layout safeHref');
ok(studySafeHref('/\\\\evil.com') === '', 'double backslash protocol-relative URL blocked in study-layout safeHref');
ok(studySafeHref('') === '', 'empty string returns empty in study-layout safeHref');

// Ensure guide link in quiz.js sets href through safeHref
ok(src.indexOf('ga.href=safeHref(gu);') !== -1, 'failed exam guide link in quiz.js sanitized with safeHref');
ok(safeHref('/guides/what-your-score-report-is-telling-you') === '/guides/what-your-score-report-is-telling-you', 'valid guide path allowed by safeHref');
// Ensure official passing score source in quiz.js sets href through safeUrl
ok(src.indexOf('a.href=safeUrl(official.url);') !== -1, 'official score source link in quiz.js sanitized with safeUrl');

console.log('results copy: ' + n + ' checks passed');
