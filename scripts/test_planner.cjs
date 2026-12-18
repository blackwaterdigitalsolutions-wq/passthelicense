// Run with: node scripts/test_planner.cjs (Node's built-in modules only).
// Checks the study plan scheduler in site/src/planner.js (issue #848).
const assert = require('node:assert/strict');
const P = require('../site/src/planner.js');

const d = s => P.parseYmd(s);
const mkTopics = (n, over = {}) => Array.from({length: n}, (_, i) => Object.assign(
  {id: 't' + i, name: 'Topic ' + i, w: 10, n: 40, url: '/topics/t' + i, ids: [], missed: 0}, over[i] || {}));
const base = (extra = {}) => Object.assign({topics: mkTopics(6), start: d('2026-12-01'), exam: d('2026-12-31'), perWeek: 7,
  examName: 'Test Exam', examUrl: '/test-exam-practice-test', fcUrl: '/flashcards/test-exam'}, extra);
const labels = day => day.items.filter(i => i.label && i.url.startsWith('/topics/')).map(i => i.label);

// dates
assert.equal(P.parseYmd('2026-02-30'), null);
assert.equal(P.parseYmd('nope'), null);
assert.equal(P.parseYmd('2026-12-01').getDate(), 1);
assert.equal(P.daysBetween(d('2026-11-01'), d('2026-11-02')), 1); // DST ends Nov 1, 2026 in the US
assert.equal(P.daysBetween(d('2026-03-07'), d('2026-03-09')), 2);

// errors
assert.equal(P.buildPlan(base({exam: d('2026-12-01')})).error, 'past');
assert.equal(P.buildPlan(base({exam: d('2026-11-30')})).error, 'past');
assert.equal(P.buildPlan(base({exam: d('2028-01-01')})).error, 'far');
assert.equal(P.buildPlan(base({topics: []})).error, 'empty');

// every day from start to the day before the exam, once, in order, across a DST change
{
  const plan = P.buildPlan(base({start: d('2026-10-20'), exam: d('2026-11-20')}));
  assert.equal(plan.days.length, 31);
  assert.equal(plan.days[0].date, '2026-10-20');
  assert.equal(plan.days[30].date, '2026-11-19');
  assert.equal(new Set(plan.days.map(x => x.date)).size, 31);
  assert.equal(plan.days[30].kind, 'final');
  assert.ok(plan.days.slice(0, 30).every(x => x.kind !== 'final'));
  assert.ok(plan.days.every(x => x.items.length > 0 && x.items.every(i => !i.label || (typeof i.url === 'string' && i.url[0] === '/'))));
}

// plenty of days: every topic gets at least one learn day, and practice tests land in the later part, never on the final day
{
  const plan = P.buildPlan(base({topics: mkTopics(8), exam: d('2027-01-15')})); // 45 days
  const learned = new Set();
  plan.days.filter(x => x.kind === 'learn').forEach(x => labels(x).forEach(l => learned.add(l)));
  for (let i = 0; i < 8; i++) assert.ok(learned.has('Topic ' + i), 'topic ' + i + ' has a learn day');
  const practice = plan.days.map((x, i) => x.kind === 'practice' ? i : -1).filter(i => i >= 0);
  assert.ok(practice.length >= 3);
  assert.ok(practice.every(i => i >= Math.ceil(44 * 0.4) && i < 44));
  assert.ok(practice.every((i, k) => k === 0 || practice[k] - practice[k - 1] === 7));
  assert.ok(plan.days.some(x => x.kind === 'review'));
}

// weak topics come first and get more days than an equal topic with no misses
{
  const topics = mkTopics(5, {3: {missed: 30, n: 40}});
  const plan = P.buildPlan(base({topics, exam: d('2026-12-21')}));
  const learn = plan.days.filter(x => x.kind === 'learn');
  assert.deepEqual(labels(learn[0]).slice(0, 1), ['Topic 3']);
  const daysFor = name => learn.filter(x => labels(x).includes(name)).length;
  assert.ok(daysFor('Topic 3') > daysFor('Topic 0'), 'weak topic has more days');
  assert.match(learn[0].items[0].post, /missed question/);
}

// no misses: topics stay in outline order
{
  const plan = P.buildPlan(base({exam: d('2026-12-21')}));
  const first = plan.days.filter(x => x.kind === 'learn').map(x => labels(x)[0]);
  assert.equal(first[0], 'Topic 0');
  const firstSeen = []; first.forEach(l => { if (!firstSeen.includes(l)) firstSeen.push(l); });
  assert.deepEqual(firstSeen, ['Topic 0', 'Topic 1', 'Topic 2', 'Topic 3', 'Topic 4', 'Topic 5']);
}

// fewer study days than topics: each day has a topic, every topic appears once, a note explains it
{
  const plan = P.buildPlan(base({topics: mkTopics(12), exam: d('2026-12-05')})); // 4 days
  assert.equal(plan.days.length, 4);
  const seen = [];
  plan.days.slice(0, 3).forEach(x => { assert.ok(labels(x).length >= 1); labels(x).forEach(l => seen.push(l)); });
  assert.equal(new Set(seen).size, 12);
  assert.ok(plan.notes.length >= 1);
}

// exam tomorrow: one final review day
{
  const plan = P.buildPlan(base({exam: d('2026-12-02')}));
  assert.equal(plan.days.length, 1);
  assert.equal(plan.days[0].kind, 'final');
  assert.ok(plan.days[0].items.length >= 3);
}

// rest days: five days a week gives two a week, the day before the exam is never a rest day
{
  const plan = P.buildPlan(base({perWeek: 5, exam: d('2026-12-29')})); // 28 days
  assert.equal(plan.counts.rest, 7); // the 28th day would be a rest day by pattern, but the day before the exam is always a study day
  assert.equal(plan.counts.study + plan.counts.rest, 28);
  assert.equal(plan.days[27].kind, 'final');
  const plan6 = P.buildPlan(base({perWeek: 6, exam: d('2026-12-29')}));
  assert.equal(plan6.counts.rest, 3);
  const edge = P.buildPlan(base({perWeek: 5, exam: d('2026-12-07')})); // day 6 is a rest day by pattern; last day stays a study day
  assert.equal(edge.days[edge.days.length - 1].kind, 'final');
}

// wording: a schedule, never a promise
{
  const plan = P.buildPlan(base({exam: d('2027-01-15')}));
  const text = JSON.stringify(plan);
  assert.doesNotMatch(text, /guarantee|you will pass|ready to pass|pass the exam|likely to pass/i);
}

// allocate and chunk
assert.deepEqual(P.allocate(10, [1, 1]), [5, 5]);
assert.deepEqual(P.allocate(3, [5, 1, 1]), [1, 1, 1]);
{
  const a = P.allocate(17, [3, 9, 1, 4]);
  assert.equal(a.reduce((x, y) => x + y, 0), 17);
  assert.ok(a.every(x => x >= 1));
  assert.ok(a[1] > a[2]);
}

// missed list: ids from other exams, non-strings and prototype keys are ignored
{
  const exam = {topics: [{id: 'a', ids: ['L-001', 'L-002']}, {id: 'b', ids: ['L-003']}]};
  const c = P.countMissed(exam, ['L-001', 'L-001', 'L-003', 'X-999', 5, null, '__proto__', 'constructor', 'hasOwnProperty']);
  assert.deepEqual(c.byTopic, {a: 2, b: 1});
  assert.equal(c.total, 3);
}
// hours and the time summary (#1752)
{
  const plan = P.buildPlan(base({topics: mkTopics(4, {0: {w: 30}, 1: {w: 10}, 2: {w: 10}, 3: {w: 50}}), exam: d('2027-01-15'), perWeek: 6, hours: 3}));
  assert.equal(plan.hours, 3);
  assert.equal(plan.counts.hours, plan.counts.study * 3);
  const sum = P.timeSummary(plan, mkTopics(4, {0: {w: 30}, 1: {w: 10}, 2: {w: 10}, 3: {w: 50}}));
  assert.equal(sum.total, plan.counts.study * 3);
  // every study hour lands on a topic or on tests, and the weeks add up to the same total
  const topicHours = sum.topics.reduce((a, t) => a + t.hours, 0);
  assert.ok(Math.abs(topicHours + sum.tests.hours - sum.total) < 1e-9);
  assert.ok(Math.abs(sum.weeks.reduce((a, w) => a + w.hours, 0) - sum.total) < 1e-9);
  assert.equal(sum.weeks.reduce((a, w) => a + w.study, 0), plan.counts.study);
  assert.equal(sum.weeks.reduce((a, w) => a + w.rest, 0), plan.counts.rest);
  assert.equal(sum.weeks.length, Math.ceil(plan.days.length / 7));
  assert.ok(sum.weeks.every(w => w.study + w.rest <= 7));
  // outline shares come from the weights and sum to 1; the biggest topic gets the most time
  assert.deepEqual(sum.topics.map(t => t.share), [0.3, 0.1, 0.1, 0.5]);
  assert.ok(sum.topics[3].hours > sum.topics[0].hours && sum.topics[0].hours > sum.topics[1].hours);
  assert.ok(sum.topics.every(t => t.days >= 1));
  assert.ok(sum.tests.days >= 2); // at least one practice test plus the final review
  assert.equal(sum.weeks[sum.weeks.length - 1].final, true);
  assert.ok(sum.weeks.some(w => w.practice > 0));
  // learn and review days name the topics they cover; rest, practice and final days name none
  assert.ok(plan.days.every(x => (x.kind === 'learn' || x.kind === 'review') ? x.topics.length > 0 : x.topics.length === 0));
}
{
  // unknown or missing hours fall back to the default
  assert.equal(P.buildPlan(base()).hours, P.DEFAULT_HOURS);
  assert.equal(P.buildPlan(base({hours: 99})).hours, P.DEFAULT_HOURS);
  assert.equal(P.buildPlan(base({hours: '3'})).hours, P.DEFAULT_HOURS);
  assert.ok(P.HOURS.indexOf(P.DEFAULT_HOURS) >= 0 && P.DEFAULT_HOURS >= 2 && P.DEFAULT_HOURS <= 3);
  assert.equal(P.hrs(2.5), '2.5');
  assert.equal(P.hrs(12), '12');
  assert.equal(P.hrs(1.25 * 7), '8.8');
  assert.equal(P.hrs(1500), '1,500');
}
{
  // fewer days than topics: a day shares its hours between its topics
  const tops = mkTopics(10);
  const plan = P.buildPlan(base({topics: tops, exam: d('2026-12-05'), hours: 2}));
  const sum = P.timeSummary(plan, tops);
  assert.ok(plan.days.some(x => x.topics.length > 1));
  assert.ok(Math.abs(sum.topics.reduce((a, t) => a + t.hours, 0) + sum.tests.hours - sum.total) < 1e-9);
  assert.ok(sum.topics.some(t => t.hours > 0 && t.hours < 2));
}
{
  // a one-day plan is all review: no topic hours
  const plan = P.buildPlan(base({exam: d('2026-12-02'), hours: 4}));
  const sum = P.timeSummary(plan, mkTopics(6));
  assert.equal(sum.total, 4);
  assert.equal(sum.tests.hours, 4);
  assert.ok(sum.topics.every(t => t.hours === 0));
}
console.log('planner tests OK');
