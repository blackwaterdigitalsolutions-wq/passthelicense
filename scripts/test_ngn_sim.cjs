// Unit checks for the NCLEX practice modes (#1569): site/src/ngn-sim.js, the pure parts.
// The fixed forms follow the blueprint in docs/nclex-research.md section 8 (85 = 52 content + 3 case studies +
// 15 pretest-style; 150 = 117 + 18 + 15), pretest items stay out of the score, a bank that cannot fill a form
// gives a shorter form and says why (never padding from another category), and the calculator does plain
// immediate-execution arithmetic without floating point noise.
// Run: node scripts/test_ngn_sim.cjs
const assert = require('assert');
const SIM = require('../site/src/ngn-sim.js');

let checks = 0;
function ok(cond, msg) { assert.ok(cond, msg); checks++; }
function eq(a, b, msg) { assert.deepStrictEqual(a, b, msg); checks++; }

// A synthetic bank: `per` standalone items in every category, every 5th a standalone NGN (bow-tie) item,
// plus `nCases` case studies of six items each.
function bank(exam, per, nCases, onlyNeeds) {
  const items = [], cases = [];
  let n = 1, g = 1;
  for (const code of onlyNeeds || SIM.ORDER[exam]) {
    for (let i = 0; i < per; i++) {
      const ngn = i % 5 === 0;
      const id = ngn ? `${exam}-NGN-${String(g++).padStart(4, '0')}` : `${exam}-${String(n++).padStart(4, '0')}`;
      items.push({item_id: id, exam, case_id: null, client_need: code, item_type: ngn ? 'bowtie' : 'mc',
                  ncjmm_function: ngn ? 'take_action' : null, max_points: ngn ? 5 : 1,
                  body_system: i % 2 ? 'cardiovascular' : undefined});
    }
  }
  const fns = ['recognize_cues', 'analyze_cues', 'prioritize_hypotheses', 'generate_solutions', 'take_action', 'evaluate_outcomes'];
  for (let c = 1; c <= nCases; c++) {
    const cid = `${exam}-CS-${String(c).padStart(3, '0')}`, ids = [];
    for (let s = 1; s <= 6; s++) {
      const id = `${cid}-${s}`;
      ids.push(id);
      items.push({item_id: id, exam, case_id: cid, case_step: s, client_need: SIM.ORDER[exam][s % 8],
                  item_type: 'matrix_mc', ncjmm_function: fns[s - 1], max_points: 3});
    }
    cases.push({case_id: cid, exam, item_ids: ids});
  }
  return {items, cases};
}
const byIdOf = items => Object.fromEntries(items.map(it => [it.item_id, it]));
const maxFn = it => it.max_points;

// 1. The forms add up to 85 and 150 for both exams.
for (const exam of ['RN', 'PN']) {
  const f = SIM.forms(exam);
  eq(f.map(x => x.id), ['85', '150'], `${exam} form ids`);
  for (const form of f) {
    const content = Object.values(form.counts).reduce((a, b) => a + b, 0);
    eq(content + form.pretest + 6 * form.cases, Number(form.id), `${exam} ${form.id} adds up`);
    eq(Object.keys(form.counts), SIM.ORDER[exam], `${exam} ${form.id} categories in test plan order`);
    eq(form.minutes, 300, 'five-hour clock');
  }
  eq(f[0].counts[exam === 'RN' ? 'MOC' : 'CC'], exam === 'RN' ? 9 : 11, `${exam} first category at midpoint`);
}

// 2. A full bank fills each form exactly.
for (const exam of ['RN', 'PN']) {
  const {items, cases} = bank(exam, 60, 6);
  const byId = byIdOf(items);
  for (const form of SIM.forms(exam)) {
    const b = SIM.buildForm(items, cases, form, SIM.rngFrom(7));
    eq(b.short, [], `${exam} ${form.id}: nothing short`);
    eq(b.items, Number(form.id), `${exam} ${form.id}: item count`);
    const singles = b.units.filter(u => u.t === 'i'), caseUnits = b.units.filter(u => u.t === 'c');
    eq(caseUnits.length, 3, 'three case studies');
    eq(singles.filter(u => u.pre).length, 15, '15 pretest-style items');
    const ids = singles.map(u => u.id);
    eq(new Set(ids).size, ids.length, 'no item twice');
    const content = singles.filter(u => !u.pre).map(u => byId[u.id]);
    for (const code of SIM.ORDER[exam]) {
      eq(content.filter(it => it.client_need === code).length, form.counts[code], `${exam} ${form.id} ${code} count`);
    }
    ok(content.filter(it => /-NGN-/.test(it.item_id)).length >= form.minNgn, `${exam} ${form.id}: at least ${form.minNgn} standalone NGN`);
    ok(singles.every(u => !byId[u.id].case_id), 'case items only come inside their case');
    // Case studies are spread through the form, not bunched at either end.
    const pos = b.units.map((u, i) => (u.t === 'c' ? i : -1)).filter(i => i >= 0);
    ok(pos[0] > 0 && pos[2] < b.units.length - 1 && pos[1] - pos[0] > 5 && pos[2] - pos[1] > 5, `${exam} ${form.id}: cases spread ${pos}`);
  }
}

// 3. Same seed, same form; different seed, different order.
{
  const {items, cases} = bank('RN', 40, 4), f = SIM.forms('RN')[0];
  eq(SIM.buildForm(items, cases, f, SIM.rngFrom(3)), SIM.buildForm(items, cases, f, SIM.rngFrom(3)), 'seeded forms repeat');
  ok(JSON.stringify(SIM.buildForm(items, cases, f, SIM.rngFrom(3)).units) !== JSON.stringify(SIM.buildForm(items, cases, f, SIM.rngFrom(4)).units), 'seeds differ');
}

// 4. A small bank: shorter form, each gap listed, no category padded from another.
{
  const {items, cases} = bank('RN', 3, 1, ['MOC', 'PPT']);
  const byId = byIdOf(items), f = SIM.forms('RN')[0];
  const b = SIM.buildForm(items, cases, f, SIM.rngFrom(1));
  const content = b.units.filter(u => u.t === 'i' && !u.pre).map(u => byId[u.id]);
  eq(content.length, 6, 'only what the bank has');
  ok(content.every(it => ['MOC', 'PPT'].includes(it.client_need)), 'no padding from other categories');
  const kinds = b.short.map(s => s.kind + (s.code ? ':' + s.code : ''));
  ok(kinds.includes('need:SIPC') && kinds.includes('need:PA') && kinds.includes('pretest') && kinds.includes('cases') && kinds.includes('ngn'), `gaps listed: ${kinds}`);
  eq(b.short.find(s => s.code === 'MOC'), {kind: 'need', code: 'MOC', wanted: 9, got: 3}, 'MOC gap counts');
  eq(b.items, 6 + 0 + 6, 'six content, no pretest left, one case');
  // A case with a missing item is never used.
  const broken = SIM.buildForm(items.filter(it => it.item_id !== 'RN-CS-001-4'), cases, f, SIM.rngFrom(1));
  ok(!broken.units.some(u => u.t === 'c'), 'incomplete case left out');
}

// 5. The report: pretest apart, unanswered items score 0 of their maximum, categories add up to the total.
{
  const {items, cases} = bank('RN', 30, 3);
  const byId = byIdOf(items), caseById = Object.fromEntries(cases.map(c => [c.case_id, c]));
  const units = [{t: 'i', id: 'RN-NGN-0001'}, {t: 'i', id: 'RN-0001'}, {t: 'i', id: 'RN-0002', pre: true}, {t: 'c', id: 'RN-CS-001'}, {t: 'i', id: 'RN-0030'}];
  const res = {'RN-NGN-0001': {points: 3, max: 5}, 'RN-0001': {points: 1, max: 1}, 'RN-0002': {points: 1, max: 1},
               'RN-CS-001-1': {points: 2, max: 3}, 'RN-CS-001-2': {points: 3, max: 3}};
  const r = SIM.report(units, res, byId, caseById, 'RN', maxFn);
  eq(r.items, 10, 'all items counted');
  eq(r.answered, 5, 'answered count');
  eq(r.pretest, {n: 1, answered: 1, points: 1, max: 1, pct: 100}, 'pretest apart');
  eq(r.total.n, 9, 'scored items exclude pretest');
  eq(r.total.points, 3 + 1 + 2 + 3, 'points');
  eq(r.total.max, 5 + 1 + 6 * 3 + 1, 'unanswered items keep their max');
  eq(r.total.pct, Math.round(100 * 9 / 25), 'percent');
  eq(r.byNeed.reduce((a, o) => a + o.max, 0), r.total.max, 'categories add up (max)');
  eq(r.byNeed.reduce((a, o) => a + o.points, 0), r.total.points, 'categories add up (points)');
  eq(r.byStep.map(o => o.step), ['recognize_cues', 'analyze_cues', 'prioritize_hypotheses', 'generate_solutions', 'take_action', 'evaluate_outcomes'], 'steps in NCJMM order');
  eq(r.byStep.find(o => o.step === 'take_action').n, 2, 'standalone NGN item counts in its step');
  ok(!('pass' in r) && !JSON.stringify(r).includes('probab'), 'no pass prediction');
}

// 6. Topic quiz filters: standalone only.
{
  const {items} = bank('PN', 10, 2);
  eq(SIM.filterPool(items, {}).length, 80, 'all standalone');
  eq(SIM.filterPool(items, {need: 'CC'}).length, 10, 'by need');
  eq(SIM.filterPool(items, {type: 'bowtie'}).length, 16, 'by type');
  eq(SIM.filterPool(items, {step: 'take_action'}).length, 16, 'by step (case items excluded)');
  eq(SIM.filterPool(items, {system: 'cardiovascular'}).length, 40, 'by body system');
  eq(SIM.filterPool(items, {ngn: true}).length, 16, 'NGN only: the mc items drop out');
  eq(SIM.filterPool(items, {need: 'CC', ngn: true}).length, 2, 'filters combine');
  ok(SIM.isNgn({item_id: 'PN-0001', item_type: 'matrix_mc'}) && !SIM.isNgn({item_id: 'PN-0001', item_type: 'sata'}), 'NGN types');
}

// 7. Calculator.
function run(keys) { let s = null; for (const k of keys) s = SIM.calcPress(s, k); return s.disp; }
eq(run(['2', '/', '4', '=']), '0.5', 'dose: 2 / 4');
eq(run(['.', '1', '+', '.', '2', '=']), '0.3', 'no float noise');
eq(run(['2', '+', '3', '*', '4', '=']), '20', 'immediate execution');
eq(run(['1', '/', '0', '=']), 'Error', 'divide by zero');
eq(run(['1', '/', '0', '=', '5']), '5', 'typing clears an error');
eq(run(['1', '2', '3', 'back']), '12', 'backspace');
eq(run(['5', 'neg']), '-5', 'change sign');
eq(run(['5', '.', '.', '2']), '5.2', 'one decimal point');
eq(run(['9', '*', '=']), '81', 'repeat operand on =');
eq(run(['7', 'C']), '0', 'clear');
eq(run(['1', '0', '0', '0', '*', '1', '0', '0', '0', '*', '1', '0', '0', '0', '*', '1', '0', '0', '0', '*', '1', '0', '0', '0', '=']).length <= 14, true, 'long results fit');

// 8. Clock.
eq(SIM.clock(5 * 3600 * 1000), '5:00:00', 'five hours');
eq(SIM.clock(61500), '0:01:02', 'rounds up partial seconds');
eq(SIM.clock(-5), '0:00:00', 'never negative');

// Anonymous answer data (#1607): only answered items of this exam, whole points, capped at 160; nothing else.
{
  const res = {'RN-0002': {points: 1, max: 1}, 'RN-0001': {points: 2, max: 5}, 'PN-0001': {points: 1, max: 1},
               'RN-CS-001-1': {points: 0, max: 2}, 'RN-0003': {points: 3, max: 1}, 'RN-0004': {points: 0, max: 0}};
  const p = SIM.researchPayload('RN', 'quiz', res, 'f'.repeat(32));
  eq(p, {attempt: 'f'.repeat(32), exam: 'RN', mode: 'quiz',
         items: [{id: 'RN-0001', p: 2, m: 5}, {id: 'RN-0002', p: 1, m: 1}, {id: 'RN-CS-001-1', p: 0, m: 2}]}, 'payload');
  eq(SIM.researchPayload('RN', 'quiz', {}, 'x'), null, 'nothing answered, nothing sent');
  const many = {};
  for (let k = 1; k <= 200; k++) many['PN-' + String(k).padStart(4, '0')] = {points: 1, max: 1};
  eq(SIM.researchPayload('PN', 'sim150', many, 'a').items.length, 160, 'capped at 160 items');
  ok(SIM.researchAllowed({navigator: {}}), 'allowed by default outside the consent regions');
  ok(!SIM.researchAllowed({navigator: {globalPrivacyControl: true}}), 'Global Privacy Control stops it');
  ok(!SIM.researchAllowed({navigator: {doNotTrack: '1'}}), 'Do Not Track stops it');
  ok(!SIM.researchAllowed({navigator: {}, ptlConsentRegion: true}), 'consent region waits for consent');
  ok(SIM.researchAllowed({navigator: {}, ptlConsentRegion: true, ptlAnalyticsConsent: true}), 'consent given');
  ok(!SIM.researchAllowed({navigator: {}, ptlConsentRegion: true, ptlAnalyticsConsent: false}), 'consent refused');
  ok(!SIM.researchAllowed(null), 'no window');
  const a = SIM.attemptId({crypto: require('crypto').webcrypto}), b = SIM.attemptId({crypto: require('crypto').webcrypto});
  ok(/^[0-9a-f]{32}$/.test(a) && a !== b, 'fresh 32-hex attempt id each time');
  eq(SIM.attemptId({}), null, 'no crypto, no id (then nothing is sent)');
}
console.log(`ngn sim checks passed (${checks})`);
