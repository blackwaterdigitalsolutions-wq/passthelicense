#!/usr/bin/env python3
"""Writes the how-to-get-licensed state guides (issue #844) into site/content/guides/.

Every sentence comes from a sourced fact: site/data/state_facts.json (Life and Health) plus the
extra facts in site/data/state_license_guides.json, and site/data/state_facts_property-casualty.json
for the Property and Casualty section (issue #1065). The securities section is the same national text
for every state, with FINRA and NASAA sources. Nothing is written from memory. A step with no sourced
fact says so and links the state insurance department instead of guessing.

Usage: python3 scripts/gen_state_guides.py CA TX FL     (states to write; no args = every state
listed in state_license_guides.json)
"""
import json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'site', 'data')
OUT = os.path.join(ROOT, 'site', 'content', 'guides')
NAMES = json.load(open(os.path.join(ROOT, 'site', 'content', 'state_names.json')))
FACTS = json.load(open(os.path.join(DATA, 'state_facts.json')))['states']
PC_FACTS = json.load(open(os.path.join(DATA, 'state_facts_property-casualty.json')))['states']
EXTRA = json.load(open(os.path.join(DATA, 'state_license_guides.json')))['states']
UPDATED = os.environ.get('GUIDE_DATE') or datetime.date.today().isoformat()

EXAM = ['Exam provider', 'Exam fee', 'PSI convenience fee', 'Passing score', 'Exam length', 'Questions', 'Time limit',
        'Exam format', 'Exam scheduling', 'Where you test', 'Test day', 'Missed appointments', 'Retakes']
FINGER = ['Fingerprints', 'Background check']
APPLY = ['License fee', 'License filing fee', 'Application fee', 'Application processing fee', 'Applying after the exam',
         'After you pass', 'Deadline', 'Score valid for', 'Result valid for', 'Exam valid for', 'Exam timing']
RENEW = ['Continuing education', 'License term', 'License renewal', 'License expiration']
PRE = ['Pre-licensing education']


def slugify(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower().replace('&', 'and')).strip('-')


def line(f):
    v = f['value'].rstrip()
    if not v.endswith(('.', '!', '?')):
        v += '.'
    return f"- **{f['label']}:** {v} ([source]({f['url']}))"


def block(facts, labels):
    out = []
    for lb in labels:
        out += [line(f) for f in facts if f['label'] == lb]
    return out


def month_day(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def steps(facts, extra, dept, line_name):
    """The five licensing steps for one line, from that line's sourced facts."""
    used = set(PRE + EXAM + FINGER + APPLY + RENEW)
    by_sec = lambda sec: [x for x in extra if x['section'] == sec]
    sec = []
    pre = block(facts, PRE)
    sec.append(('1. Pre-licensing education', pre or [f"We did not find a {line_name} pre-licensing rule on the pages we checked. Confirm it on the [{dept['name']}]({dept['url']}) before you buy a course."]))
    sec.append(('2. The state exam', block(facts, EXAM) or [f"See the [{dept['name']}]({dept['url']}) for the exam details."]))
    fp = block(facts, FINGER) + [line(x) for x in by_sec('fingerprints')]
    sec.append(('3. Fingerprints and background check', fp or [f"We did not find a {line_name} fingerprint rule on the pages we checked. If you already got fingerprinted for another license, ask the [{dept['name']}]({dept['url']}) whether this application needs new prints."]))
    ap = block(facts, APPLY) + [line(x) for x in by_sec('apply')]
    ap += [line(f) for f in facts if f['label'] not in used]
    sec.append(('4. Apply for the license', ap or [f"Apply through the [{dept['name']}]({dept['url']}), usually online."]))
    rn = block(facts, RENEW) + [line(x) for x in by_sec('renew')]
    sec.append(('5. Renew and keep it active', rn or [f"See the [{dept['name']}]({dept['url']}) for renewal and continuing education."]))
    return sec


# Securities registration is national, so every state gets the same short section (issue #1065). Each sentence
# matches a FINRA or NASAA page, listed with the state's sources.
SEC_SOURCES = [
    ('FINRA, Securities Industry Essentials (SIE) exam', 'https://www.finra.org/registration-exams-ce/qualification-exams/securities-industry-essentials-exam-sie'),
    ('FINRA, Qualification exam FAQ', 'https://www.finra.org/registration-exams-ce/qualification-exams/faq'),
    ('FINRA, Series 63 exam', 'https://www.finra.org/registration-exams-ce/qualification-exams/series63'),
    ('NASAA, Exam FAQs', 'https://www.nasaa.org/exams/exam-faqs/'),
    ('NASAA, Contact your regulator', 'https://www.nasaa.org/contact-your-regulator/'),
    ('FINRA, Series 7 exam', 'https://www.finra.org/registration-exams-ce/qualification-exams/series7'),
]


def securities(nm):
    return [
        f"Securities exams are not state exams. The SIE, Series 6 and Series 7 come from FINRA, and the Series 63, 65 and 66 are NASAA exams that FINRA administers. They are the same in {nm} as everywhere else.",
        '',
        f"- **The SIE:** open to anyone 18 or older, no firm needed, and a pass is good for four years. ([source]({SEC_SOURCES[0][1]}))",
        f"- **Series 6 or 7:** you must be associated with a FINRA member firm, which sponsors you. ([source]({SEC_SOURCES[5][1]}))",
        f"- **State law exam:** most states require the Series 63 for people who will sell securities. ([source]({SEC_SOURCES[1][1]})) The Series 65 or 66 covers investment advice. NASAA says you do not need a firm to enroll for these. ([source]({SEC_SOURCES[3][1]}))",
        f"- **{nm} securities regulator:** find it on NASAA's [contact your regulator]({SEC_SOURCES[4][1]}) page. Your firm handles the registration filing.",
        '',
        "For the whole path, read [how to get registered for securities, step by step](/guides/how-to-get-securities-registered), or see [which securities exam you need](/guides/which-securities-exam).",
    ]


def build(code):
    nm = NAMES[code]
    st = FACTS[code]
    pc = PC_FACTS.get(code)
    ok = lambda fs: [f for f in fs if not str(f.get('status', '')).lower().startswith('secondary')]  # unverified facts stay off, like the state pages
    extra = ok(EXTRA.get(code, {}).get('extra', []))
    facts = ok(st['facts'])
    pc_facts = ok(pc['facts']) if pc else []
    dept = st['dept']
    pc_dept = (pc or {}).get('dept') or dept

    lh_first = st['summary'].split('. ')
    quick = '. '.join(lh_first[:2]).rstrip('.') + '.'
    slug = f'how-to-get-licensed-in-{slugify(nm)}'
    head = [
        # Issue #970: a title short enough for search results (the build adds the site name when it fits).
        f'title: {nm} Insurance and Securities License Guide',
        f'h1: How to Get Licensed in {nm}',
        f'mark: {nm}',
        'stage: Getting started',
        'group: state',
        'order: 60',
        f'updated: {UPDATED}',
        f"summary: The {nm} steps for Life and Health and Property and Casualty licenses, plus how securities registration works, with official sources.",
        f"description: How to get licensed in {nm}: Life and Health and Property and Casualty steps, and how securities registration works, linked to official sources.",
        f'quick: {quick} Property and Casualty has its own exam and application, and securities exams are national, with a firm sponsoring you.',
        f'short: {nm} license guide',
        'related: how-to-get-insurance-license, how-to-get-securities-registered',
    ]
    checked = month_day(st['verified'])
    if pc and pc.get('verified') and pc['verified'] != st['verified']:
        checked += f" (Life and Health) and {month_day(pc['verified'])} (Property and Casualty)"
    body = [
        f"This guide covers the Life and Health and the Property and Casualty producer licenses in {nm}, and how securities registration works there. Each fact links to the official page it came from, and the facts were checked on {checked}. Rules and fees change, so confirm the details with the [{dept['name']}]({dept['url']}) before you pay for anything.",
        '',
        '## Life and Health license', '',
    ]
    for title, items in steps(facts, extra, dept, 'Life and Health'):
        body += [f'### {title}', ''] + items + ['']
    body += ['## Property and Casualty license', '']
    if pc_facts:
        body += [pc['summary'], '']
        for title, items in steps(pc_facts, [], pc_dept, 'Property and Casualty'):
            body += [f'### {title}', ''] + items + ['']
    else:
        body += [f"We have not checked the {nm} Property and Casualty rules yet. See the [{pc_dept['name']}]({pc_dept['url']}).", '']
    body += ['## Securities registration', ''] + securities(nm) + ['']
    s_ = slugify(nm)
    body += [
        f'## Practice for the {nm} exams', '',
        f"Practice with {nm} state law questions in the [{nm} Life and Health practice exam](/states/{s_}-life-and-health-practice-exam) or the [{nm} Property and Casualty practice exam](/states/{s_}-property-and-casualty-practice-exam), or try the [SIE practice test](/sie-practice-test). If you are still choosing, read [which insurance license to get first](/guides/which-insurance-license-first) or [which securities exam you need](/guides/which-securities-exam).",
        '',
        '## Official sources', '',
        f"- [{dept['name']}]({dept['url']})",
    ]
    seen = {dept['url']}
    for f in [{'source': pc_dept['name'], 'url': pc_dept['url']}] + facts + extra + pc_facts + [{'source': a, 'url': b} for a, b in SEC_SOURCES]:
        if f['url'] not in seen:
            seen.add(f['url'])
            body.append(f"- [{f['source']}]({f['url']})")
    text = '\n'.join(head) + '\n---\n' + '\n'.join(body) + '\n'
    bad = sorted({c for c in text if ord(c) > 127})
    if bad:
        raise SystemExit(f'{code}: non-ASCII characters {bad}')
    return slug, text


if __name__ == '__main__':
    codes = sys.argv[1:] or sorted(EXTRA)
    for c in codes:
        slug, text = build(c.upper())
        with open(os.path.join(OUT, slug + '.txt'), 'w', encoding='utf-8', newline='') as fh:
            fh.write(text)
        print('wrote', slug)
