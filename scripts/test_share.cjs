// Unit checks for share your score (#1747): site/src/share.js link builders and the NCLEX share line.
// The shared link is the practice page only (no query string, so no score or personal data in the URL);
// the score is only in the share text, which says what was measured and never pass, fail or readiness (#297).
// Run: node scripts/test_share.cjs
const assert = require('assert');
const SH = require('../site/src/share.js');
const SIM = require('../site/src/ngn-sim.js');

let checks = 0;
function eq(a, b, msg) { assert.deepStrictEqual(a, b, msg); checks++; }
function ok(c, msg) { assert.ok(c, msg); checks++; }

const text = 'I scored 82% on a 75-question SIE practice exam at passthelicense.com';
const url = 'https://passthelicense.com/sie-practice-test';
const l = SH.links(text, url);
eq(l.x, 'https://twitter.com/intent/tweet?text=' + encodeURIComponent(text) + '&url=' + encodeURIComponent(url), 'X intent link');
eq(l.facebook, 'https://www.facebook.com/sharer/sharer.php?u=' + encodeURIComponent(url), 'Facebook sharer link');
ok(!/82/.test(l.facebook), 'the Facebook link carries no score');

const doc = c => ({querySelector: () => (c ? {getAttribute: () => c} : null)});
const loc = {origin: 'http://127.0.0.1:8765', pathname: '/sie-practice-test.html'};
eq(SH.pageUrl(doc('https://passthelicense.com/sie-practice-test'), loc), 'https://passthelicense.com/sie-practice-test', 'canonical wins');
eq(SH.pageUrl(doc('https://passthelicense.com/x?a=1#b'), loc), 'https://passthelicense.com/x', 'query and hash dropped');
eq(SH.pageUrl(doc('javascript:alert(1)'), loc), 'http://127.0.0.1:8765/sie-practice-test.html', 'non-https canonical ignored');
eq(SH.pageUrl(doc(null), loc), 'http://127.0.0.1:8765/sie-practice-test.html', 'no canonical: this page, no query');

eq(SIM.shareText('RN', 72, 85, 'exam'), 'I earned 72% of the points on an 85-item NCLEX-RN practice exam at passthelicense.com', 'RN 85');
eq(SIM.shareText('PN', 60, 150, 'exam'), 'I earned 60% of the points on a 150-item NCLEX-PN practice exam at passthelicense.com', 'PN 150');
eq(SIM.shareText('RN', 100, 1, 'quiz'), 'I earned 100% of the points on 1 NCLEX-RN practice item at passthelicense.com', 'one item');
eq(SIM.shareText('PN', 40, 12, 'quiz'), 'I earned 40% of the points on 12 NCLEX-PN practice items at passthelicense.com', 'quiz items');
const bad = /ready|pass(ed|ing)?\b|fail/i;
for (const t of [SIM.shareText('RN', 72, 85, 'exam'), SIM.shareText('PN', 40, 12, 'quiz')]) ok(!bad.test(t.replace('passthelicense', '')), 'neutral wording: ' + t);

console.log('test_share: ' + checks + ' checks passed');
