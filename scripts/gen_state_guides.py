#!/usr/bin/env python3
"""Writes the how-to-get-licensed state guides (issue #844) into site/content/guides/.

Every sentence comes from a sourced fact: site/data/state_facts.json (Life and Health) plus the
extra facts in site/data/state_license_guides.json. Nothing is written from memory. A step with no
sourced fact says so and links the state insurance department instead of guessing.

Usage: python3 scripts/gen_state_guides.py CA TX FL     (states to write; no args = every state
listed in state_license_guides.json)
"""
import json, os, re, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'site', 'data')
OUT = os.path.join(ROOT, 'site', 'content', 'guides')
NAMES = json.load(open(os.path.join(ROOT, 'site', 'content', 'state_names.json')))
FACTS = json.load(open(os.path.join(DATA, 'state_facts.json')))['states']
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


def build(code):
    nm = NAMES[code]
    st = FACTS[code]
    extra = [x for x in EXTRA.get(code, {}).get('extra', []) if not str(x.get('status', '')).lower().startswith('secondary')]
    facts = [f for f in st['facts'] if not str(f.get('status', '')).lower().startswith('secondary')]  # unverified facts stay off, like the state pages
    used = set(PRE + EXAM + FINGER + APPLY + RENEW)
    by_sec = lambda sec: [x for x in extra if x['section'] == sec]
    dept = st['dept']
    sec = []

    pre = block(facts, PRE)
    sec.append(('1. Pre-licensing education', pre or [f"We did not find a pre-licensing rule on the pages we checked. Confirm it on the [{dept['name']}]({dept['url']}) before you buy a course."]))
    sec.append(('2. The state exam', block(facts, EXAM)))
    fp = block(facts, FINGER) + [line(x) for x in by_sec('fingerprints')]
    sec.append(('3. Fingerprints and background check', fp or [f"We did not find a fingerprint rule on the pages we checked. Ask the [{dept['name']}]({dept['url']}) what your application needs."]))
    ap = block(facts, APPLY) + [line(x) for x in by_sec('apply')]
    ap += [line(f) for f in facts if f['label'] not in used]
    sec.append(('4. Apply for the license', ap or [f"Apply through the [{dept['name']}]({dept['url']}), usually online."]))
    rn = block(facts, RENEW) + [line(x) for x in by_sec('renew')]
    sec.append(('5. Renew and keep it active', rn))

    first = st['summary'].split('. ')
    quick = '. '.join(first[:2]).rstrip('.') + '.'
    slug = f'how-to-get-licensed-in-{slugify(nm)}'
    art = 'an' if nm[0] in 'AEIOU' else 'a'
    head = [
        # Issue #970: a title short enough for search results (the build adds the site name when it fits).
        f'title: {nm} Life and Health Insurance License Guide',
        f'h1: How to Get {art} {nm} Life and Health Insurance License',
        f'mark: {nm}',
        'stage: Getting started',
        'group: state',
        'order: 60',
        f'updated: {UPDATED}',
        f"summary: The {nm} path in five steps: pre-licensing education, exam, fingerprints, application and renewal, with official sources.",
        f"description: How to get {art} {nm} life and health license: pre-licensing, the exam, fingerprints, applying and renewal, each step linked to an official source.",
        f'quick: {quick}',
        f'short: {nm} license guide',
        'related: how-to-get-insurance-license',
    ]
    body = [
        f"This guide covers the Life and Health producer license in {nm}. Each fact links to the official page it came from, and the facts were checked on {month_day(st['verified'])}. Rules and fees change, so confirm the details with the [{dept['name']}]({dept['url']}) before you pay for anything.",
        '',
    ]
    for title, items in sec:
        body += [f'## {title}', '']
        body += items
        body.append('')
    state_page = f"/states/{slugify(nm)}-life-and-health-practice-exam"
    body += [
        f'## Practice for the {nm} exam', '',
        f"Practice with {nm} state law questions in the [{nm} Life and Health practice exam]({state_page}), or start with the [Life and Health practice test](/life-health-practice-test). If you are still choosing which license to get first, read [which insurance license to get first](/guides/which-insurance-license-first), and for the national picture see [how to get your insurance license, step by step](/guides/how-to-get-insurance-license).",
        '',
        '## Official sources', '',
        f"- [{dept['name']}]({dept['url']})",
    ]
    seen = {dept['url']}
    for f in facts + extra:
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
