#!/usr/bin/env python3
"""Fee data audit for the license cost calculator (issue #1754, step 1).

For every exam and state the site covers, reports which cost lines the site already has from an
official source: exam fee, license or application fee, fingerprint or background check fee, and
pre-licensing education. A line counts only when the data holds a dollar amount (or, for education,
a stated requirement; for insurance fingerprints, a stated "Not required") with an https source URL.
Facts marked "Secondary" are unverified and do not count. Writes docs/fee-audit.md; run again after fee data is added.

  python3 scripts/fee_audit.py            write docs/fee-audit.md
  python3 scripts/fee_audit.py --summary  print the coverage table only
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(ROOT, 'site', 'content')
D = os.path.join(ROOT, 'site', 'data')
OUT = os.path.join(ROOT, 'docs', 'fee-audit.md')
LINES = ['Exam fee', 'License fee', 'Fingerprints', 'Pre-license education']
CELL = {'Y': 'Y', '-': 'no field', '': 'missing'}
FP = ('Fingerprints', 'Background check', 'Background check fee')
MONEY = re.compile(r'\$\s?\d')


def load(p): return json.load(open(p, encoding='utf-8'))


def ok(v, url, money=True):
    """'Y' when there is a sourced value (with a dollar amount when money), 'n/a' style handled by caller."""
    if not v or not (url or '').startswith('https://'): return ''
    return 'Y' if (not money or MONEY.search(str(v))) else ''


def not_required(f):
    """A sourced "Not required" answers a fingerprint line: the cost is zero, not unknown."""
    return str(f.get('value', '')).lower().startswith('not required') and f.get('url', '').startswith('https://')


def insurance(fname, extras=None):
    """extras: a second file of facts the build shows on the same state pages (the merged licensing guides, #1779)."""
    more = load(os.path.join(D, extras))['states'] if extras else {}
    rows = {}
    for code, st in load(os.path.join(D, fname))['states'].items():
        facts = [f for f in st.get('facts', []) + more.get(code, {}).get('extra', []) if not f.get('status', '').lower().startswith('secondary')]
        def find(*labels, money=True):
            return 'Y' if any(f['label'] in labels and ok(f.get('value'), f.get('url'), money) for f in facts) else ''
        rows[code] = {'Exam fee': find('Exam fee'),
                      'License fee': find('License fee', 'Application fee', 'License filing fee', 'Application processing fee'),
                      'Fingerprints': find(*FP) or ('Y' if any(f['label'] in FP and not_required(f) for f in facts) else ''),
                      'Pre-license education': find('Pre-licensing education', money=False)}
    return rows


def first_url(s):
    for k in ('source_url', 'official_page', 'url'):
        if str(s.get(k, '')).startswith('https://'): return s[k]
    src = s.get('sources') or s.get('source')
    if isinstance(src, str) and src.startswith('https://'): return src
    if isinstance(src, list):
        for x in src:
            u = x.get('url') if isinstance(x, dict) else x
            if isinstance(u, str) and u.startswith('https://'): return u
    if isinstance(src, dict):
        for u in src.values():
            if isinstance(u, str) and u.startswith('https://'): return u
    return ''


def per_state(fname, fields):
    """fields: line -> key in each state's record (None = the data has no such field yet)."""
    rows = {}
    for code, s in load(os.path.join(C, fname))['states'].items():
        url = first_url(s)
        rows[code] = {line: (ok(s.get(k), url, money=line != 'Pre-license education') if k else '-') for line, k in fields.items()}
    return rows


def national():
    """Exams with one national fee (no state exam fee). A fee counts only with an https source URL:
    for securities exams the exam's own source_url (the FINRA or NASAA page that states the fee), for
    NCLEX the fee block's source_url. PTCE and SAFE test fees have no field in the data yet."""
    out = []
    ex = load(os.path.join(C, 'exams.json'))
    for x in ex['securities_defs']:
        out.append((x.get('name') or x['slug'], ok(x.get('fee'), x.get('source_url'))))
    n = load(os.path.join(C, 'nclex_exams.json')).get('fee') or {}
    out.append(('NCLEX-RN and NCLEX-PN', ok(n.get('now'), n.get('source_url'))))
    out.append(('PTCB PTCE (national exam fee)', '-'))
    out.append(('NMLS SAFE MLO test (national test fee)', '-'))
    return out


EXAMS = [
    ('Life and health insurance', lambda: insurance('state_facts.json', 'state_license_guides.json')),
    ('Property and casualty insurance', lambda: insurance('state_facts_property-casualty.json')),
    ('Real estate salesperson', lambda: per_state('real_estate_exams.json', {'Exam fee': 'fee', 'License fee': None, 'Fingerprints': None, 'Pre-license education': None})),
    ('Pharmacy technician (state registration)', lambda: per_state('ptcb_exams.json', {'Exam fee': None, 'License fee': 'fee', 'Fingerprints': None, 'Pre-license education': None})),
    ('Mortgage loan originator (state license)', lambda: per_state('mlo_exams.json', {'Exam fee': None, 'License fee': None, 'Fingerprints': None, 'Pre-license education': 'total_pe_hours'})),
    ('CDL learner permit', lambda: per_state('cdl_exams.json', {'Exam fee': None, 'License fee': 'clp_fee', 'Fingerprints': None, 'Pre-license education': None})),
    ('Driver permit', lambda: per_state('permit_exams.json', {'Exam fee': None, 'License fee': None, 'Fingerprints': None, 'Pre-license education': None})),
]


def main(argv):
    lines, summary = [], []
    summary.append('| Exam | States | ' + ' | '.join(LINES) + ' | All four |')
    summary.append('|---|---|' + '---|' * (len(LINES) + 1))
    detail = []
    for name, fn in EXAMS:
        rows = fn()
        n = len(rows)
        cells = []
        for line in LINES:
            vals = [r[line] for r in rows.values()]
            cells.append('no field' if all(v == '-' for v in vals) else f"{sum(v == 'Y' for v in vals)}")
        full = sum(all(r[l] == 'Y' for l in LINES) for r in rows.values())
        summary.append(f'| {name} | {n} | ' + ' | '.join(cells) + f' | {full} |')
        detail.append(f'\n### {name}\n\n| State | ' + ' | '.join(LINES) + ' |\n|---|' + '---|' * len(LINES))
        for code in sorted(rows):
            detail.append(f'| {code} | ' + ' | '.join({'Y': 'Y', '-': 'no field', '': 'missing'}[rows[code][l]] for l in LINES) + ' |')
    nat = national()
    if '--summary' in argv:
        print('\n'.join(summary)); return 0
    out = ['# Fee data audit (issue #1754)', '',
           'Made by `scripts/fee_audit.py` from the site data; do not edit by hand. A cell counts only when the data has a',
           'dollar amount (for education, a stated requirement) with an official https source. "no field" means the data',
           'for that exam has no place for this line yet; "missing" means the field exists but this state has no sourced value.',
           '', '## Coverage by exam (number of states with a sourced value)', ''] + summary + [
           '', '## Exams with one national fee', '', '| Exam | National exam fee sourced |', '|---|---|'] + [
           f'| {a} | {CELL[b]} |' for a, b in nat] + [
           '', 'National exams still have state costs (state registration or board licensing fees, fingerprints); those are not',
           'in the data yet.', '',
           '## How to read the counts', '',
           '- Insurance facts are checked one by one: each counted fact has its own https source URL.',
           '- For the other per-state files, a state counts when its value is present and the state record cites at least one',
           '  https source. That is an approximation: the cited page is not checked line by line against the fee.',
           '- Pre-license education counts any sourced statement, including "Not required".',
           '  For mortgage loan originators it is the required hours, not a course price.',
           '- Insurance fingerprints count when there is a sourced dollar amount or a sourced "Not required" answer.',
           '- Pharmacy technician fees include capped amounts and several-part fees (for example registration plus background',
           '  check), so a "Y" there does not always mean one simple number.', '', '## By state'] + detail
    open(OUT, 'w', encoding='ascii').write('\n'.join(out) + '\n')
    print('\n'.join(summary)); print('wrote', os.path.relpath(OUT, ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
