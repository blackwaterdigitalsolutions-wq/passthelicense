#!/usr/bin/env python3
"""Field and exam registry checks (issue #1131): site/fields.py loads content/fields.json, the real
registry builds the same field order as before, and a new exam needs only a config entry plus banks."""
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'site'))
import fields  # noqa: E402

CRED = {'insurance', 'securities', 'both'}
HEAD = 'ID,Section,Question,Choice A,Choice B,Choice C,Choice D,Answer,Explanation,Source,Source URL,Source Type\n'
SHEAD = 'ID,State,Topic,Question,Choice A,Choice B,Choice C,Choice D,Answer,Explanation,Source,Source URL,Source Type\n'
ROW = ',Q?,a,b,c,d,B,Because.,Rule 1,https://example.gov/rule,Regulation\n'
failures = []


def check(name, ok):
    print(('ok   ' if ok else 'FAIL ') + name)
    if not ok:
        failures.append(name)


def registry(tmp, exams, field_extra=None):
    f = {'slug': 'aviation', 'name': 'Aviation', 'icon': 'plane', 'credential': None, 'note': 'National exams'}
    f.update(field_extra or {})
    reg = {'fields': [{'slug': 'insurance', 'name': 'Insurance', 'icon': 'shield', 'credential': 'insurance',
                       'note': 'x', 'legacy': 'insurance'}, f], 'exams': exams}
    os.makedirs(os.path.join(tmp, 'content'), exist_ok=True)
    os.makedirs(os.path.join(tmp, 'data'), exist_ok=True)
    json.dump(reg, open(os.path.join(tmp, 'content', 'fields.json'), 'w'))


def load(tmp):
    return fields.load(os.path.join(tmp, 'content'), os.path.join(tmp, 'data'), CRED)


def fails(tmp, needle):
    try:
        load(tmp)
    except SystemExit as err:
        return needle in str(err)
    return False


NAT = {'slug': 'part-107', 'field': 'aviation', 'name': 'FAA Part 107', 'desc': 'Remote pilot.', 'kind': 'national',
       'prefix': 'P107', 'bank': 'P107_Bank.csv', 'sections': {'F1': {'name': 'Regulations', 'count': 60}},
       'facts': {'questions': 60, 'minutes': 120, 'passing_score': 70, 'vendor': 'PSI'},
       'source_url': 'https://www.faa.gov/uas'}
RUN = {'slug': 'cdl-general', 'field': 'aviation', 'name': 'CDL General Knowledge', 'desc': 'x', 'kind': 'state-run',
       'prefix': 'CDL', 'bank': 'CDL_Bank.csv', 'state_bank': 'CDL_State.csv',
       'facts': {'questions': 50, 'state_questions': 10, 'minutes': 60, 'passing_score': 80, 'vendor': 'State DMV'},
       'source_url': 'https://www.fmcsa.dot.gov/'}

tmp = tempfile.mkdtemp(prefix='ptl-fields-')
try:
    # 1. The real registry: same order as the site had before, all three fields legacy, credential keys valid.
    real_author = json.load(open(os.path.join(ROOT, 'site', 'content', 'guides', 'author.json')))
    fl, ex = fields.load(os.path.join(ROOT, 'site', 'content'), os.path.join(ROOT, 'site', 'data'),
                         set(real_author['credentials']))
    check('real registry order', [f['slug'] for f in fl] == ['insurance', 'securities', 'real-estate', 'transportation', 'mortgage', 'healthcare'])
    check('real registry legacy fields', all(f['legacy'] for f in fl if f['slug'] not in ('transportation', 'mortgage', 'healthcare')))
    check('transportation is a registry field (driver permit #1163)', next(f for f in fl if f['slug'] == 'transportation')['legacy'] is None)
    check('mortgage shows name only (NMLS #1461)', next(f for f in fl if f['slug'] == 'mortgage')['credential'] is None)
    check('healthcare shows name only (PTCB #1518)', next(f for f in fl if f['slug'] == 'healthcare')['credential'] is None)
    check('real estate shows name only', next(f for f in fl if f['slug'] == 'real-estate')['credential'] is None)

    # 2. A national exam is a config entry plus a bank; Secondary rows stay hidden.
    registry(tmp, [NAT])
    open(os.path.join(tmp, 'data', 'P107_Bank.csv'), 'w').write(
        HEAD + 'P107-001,F1' + ROW + 'P107-002,F1,Q2?,a,b,c,d,A,Why.,Src,https://example.gov/x,Secondary - blog\n')
    fl, ex = load(tmp)
    check('national exam loads', len(ex) == 1 and len(ex[0]['qs']) == 1 and ex[0]['states'] == {})
    check('national exam page name', ex[0]['page'] == 'part-107-practice-test.html')
    check('exam attached to its field', [x['slug'] for x in fl[1]['exams']] == ['part-107'])
    check('hidden by default', ex[0]['live'] is False)

    # 3. A state-run exam reads its state bank by state.
    registry(tmp, [RUN])
    open(os.path.join(tmp, 'data', 'CDL_Bank.csv'), 'w').write(HEAD + 'CDL-001,' + ROW)
    open(os.path.join(tmp, 'data', 'CDL_State.csv'), 'w').write(SHEAD + 'CDL-TX-001,TX,Licensing' + ROW + 'CDL-WV-001,WV,Fees' + ROW)
    fl, ex = load(tmp)
    check('state-run exam loads states', sorted(ex[0]['states']) == ['TX', 'WV'])
    check('no sections means one GEN section of the general portion', ex[0]['functions'] == {'GEN': {'name': 'General', 'count': 40}})

    # 4. Bad entries stop the build with a plain message.
    registry(tmp, [dict(RUN, state_bank='')]);                check('state-run needs state bank', fails(tmp, 'needs a state_bank'))
    registry(tmp, [dict(NAT, kind='regional')]);              check('bad kind', fails(tmp, 'kind must be'))
    registry(tmp, [dict(NAT, field='trucking')]);             check('unknown field', fails(tmp, 'unknown field'))
    registry(tmp, [dict(NAT, field='insurance')]);            check('legacy field refuses registry exams', fails(tmp, 'own code'))
    registry(tmp, [NAT, dict(NAT, slug='other')]);            check('shared prefix', fails(tmp, 'share a prefix'))
    registry(tmp, [dict(NAT, facts={'questions': 1})]);       check('facts required', fails(tmp, 'facts is missing'))
    registry(tmp, [dict(NAT, source_url='http://x.gov')]);    check('https source', fails(tmp, 'https'))
    registry(tmp, [NAT], {'icon': 'rocket'});                 check('bad icon', fails(tmp, 'icon must be'))
    registry(tmp, [NAT], {'credential': 'aviation'});         check('bad credential', fails(tmp, 'credential must be'))
    registry(tmp, [dict(NAT, live=True, bank='Empty.csv')]);  check('live needs questions', fails(tmp, 'no questions'))
    registry(tmp, [NAT])
    open(os.path.join(tmp, 'data', 'P107_Bank.csv'), 'w').write(HEAD + 'X-001,F1' + ROW)
    check('ID must match prefix', fails(tmp, 'must look like P107-001'))
    open(os.path.join(tmp, 'data', 'P107_Bank.csv'), 'w').write(HEAD + 'P107-001,F9' + ROW)
    check('section must be declared', fails(tmp, 'Section'))
    registry(tmp, [dict(NAT, sections={'F1': {'name': 'Regs', 'count': 10}})]); check('counts add up', fails(tmp, 'add up'))
    registry(tmp, [dict(RUN, facts=dict(RUN['facts'], state_questions=None))]); check('state portion required', fails(tmp, 'state_questions'))
    # 5. Top exams (issue #1134): the real list loads in order; bad entries stop the build.
    every = {'life-health', 'property-casualty', 'sie', 'series-6', 'series-7', 'series-63', 'series-65', 'series-66', 'real-estate'}
    top = fields.load_top(os.path.join(ROOT, 'site', 'content'), {'live': {x: {'slug': x} for x in every}, 'all': every})
    check('top exams: six, in ranked order', [x['slug'] for x in top] == ['life-health', 'real-estate', 'property-casualty', 'sie', 'series-7', 'series-6'])
    check('top exams carry their source', all(x['top']['source_url'].startswith('https://') for x in top))
    top = fields.load_top(os.path.join(ROOT, 'site', 'content'), {'live': {x: {'slug': x} for x in every - {'real-estate'}}, 'all': every})
    check('top exams skip an exam that is not live', 'real-estate' not in [x['slug'] for x in top] and len(top) == 6)
    def top_fails(doc, needle):
        json.dump(doc, open(os.path.join(tmp, 'content', 'top_exams.json'), 'w'))
        try:
            fields.load_top(os.path.join(tmp, 'content'), {'live': {}, 'all': {'sie'}})
        except SystemExit as err:
            return needle in str(err)
        return False
    good = {'exam': 'sie', 'figure': 'x', 'basis': 'x', 'source': 'x', 'source_url': 'https://x.gov'}
    check('top exams: unknown exam', top_fails({'refreshed': '2026-12-04', 'show': 6, 'exams': [dict(good, exam='cpa')]}, 'not an exam'))
    check('top exams: listed twice', top_fails({'refreshed': '2026-12-04', 'show': 6, 'exams': [good, good]}, 'twice'))
    check('top exams: https source', top_fails({'refreshed': '2026-12-04', 'show': 6, 'exams': [dict(good, source_url='http://x')]}, 'https'))
    check('top exams: refreshed date', top_fails({'refreshed': 'soon', 'show': 6, 'exams': [good]}, 'refreshed'))
    check('top exams: figure required', top_fails({'refreshed': '2026-12-04', 'show': 6, 'exams': [dict(good, figure='')]}, 'figure'))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f'{len(failures)} failure(s)' if failures else 'all registry checks passed')
sys.exit(1 if failures else 0)
