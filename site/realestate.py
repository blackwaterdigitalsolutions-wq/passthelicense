"""Real estate exam contract (setup #898, master plan #846).

Shared by scripts/banks.py (registry), scripts/validate_wave.py (outline tags)
and site/build.py (hidden build check). Nothing here publishes anything: the
public section stays off until launch #919 (REAL_ESTATE_LIVE in build.py).

National bank rows carry BOTH vendor outline tags, because Pearson VUE and PSI
organize the same 80 scored national questions differently. State rows leave
both tag columns blank and use their own state-portion topics.
Sources: docs/real-estate-research.md section 2.
"""
import json
import os

# Pearson VUE national salesperson outline (effective 2025-04-01): scored items.
PEARSON = {
    'I': ('Real Property Characteristics, Legal Descriptions, and Property Use', 11),
    'II': ('Forms of Ownership, Transfer, and Recording of Title', 9),
    'III': ('Property Value and Appraisal', 11),
    'IV': ('Real Estate Contracts and Agency', 16),
    'V': ('Real Estate Practice', 10),
    'VI': ('Property Disclosures and Environmental Issues', 9),
    'VII': ('Financing and Settlement', 7),
    'VIII': ('Real Estate Math Calculations', 7),
}
# PSI national salesperson outline: percent of the exam.
PSI = {
    'I': ('Property Ownership', 10),
    'II': ('Land Use Controls', 5),
    'III': ('Valuation', 8),
    'IV': ('Financing', 10),
    'V': ('Contracts', 19),
    'VI': ('Agency', 13),
    'VII': ('Property Disclosures', 7),
    'VIII': ('Property Management', 3),
    'IX': ('Transfer of Title', 6),
    'X': ('Practice of Real Estate', 12),
    'XI': ('Real Estate Calculations', 7),
}
SCORED = 80  # scored national questions on both vendors' exams
VENDORS = ('Pearson VUE', 'PSI', 'State-run')
EXAM_SHAPES = ('National + state', 'Single state exam')
DEFINITIONS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content', 'real_estate_exams.json')


def section_mix(vendor, total=SCORED):
    """Scored questions per outline section for a full national practice set.
    Pearson counts are the published item counts; PSI percents are converted
    with the largest-remainder rule so the mix always sums to `total`."""
    if vendor == 'Pearson VUE':
        counts = {k: n for k, (_, n) in PEARSON.items()}
        if total != SCORED:
            raise ValueError('Pearson mix is defined for 80 scored questions')
        return counts
    if vendor == 'PSI':
        raw = {k: total * pct / 100 for k, (_, pct) in PSI.items()}
        counts = {k: int(v) for k, v in raw.items()}
        spare = total - sum(counts.values())
        for k in sorted(raw, key=lambda k: (raw[k] - counts[k], -list(raw).index(k)), reverse=True)[:spare]:
            counts[k] += 1
        return counts
    raise ValueError(f'No national section mix for vendor {vendor!r}')


def load_definitions(path=DEFINITIONS_FILE):
    """Read and check the per-state exam definitions. Returns the parsed dict."""
    with open(path, encoding='utf-8') as fh:
        data = json.load(fh)
    problems = check_definitions(data)
    if problems:
        raise ValueError('real_estate_exams.json: ' + '; '.join(problems))
    return data


def check_definitions(data):
    """List of problems; empty when the file follows the contract."""
    out = []
    states = data.get('states', {})
    if len(states) != 51:
        out.append(f'expected 51 jurisdictions, found {len(states)}')
    for code, d in states.items():
        for key in ('license_name', 'vendor', 'shape', 'vendor_status'):
            if key not in d:
                out.append(f'{code}: missing {key}')
        if d.get('vendor') and d['vendor'] not in VENDORS:
            out.append(f'{code}: unknown vendor {d["vendor"]!r}')
        if d.get('shape') and d['shape'] not in EXAM_SHAPES:
            out.append(f'{code}: unknown shape {d["shape"]!r}')
        if d.get('vendor') and d.get('vendor_status') not in ('confirmed',):
            out.append(f'{code}: a vendor needs vendor_status "confirmed" (official source)')
        if d.get('vendor') and not str(d.get('source', '')).startswith('https://'):
            out.append(f'{code}: a filled-in exam definition needs an HTTPS official source')
        for key, val in d.items():
            if isinstance(val, str):
                try:
                    val.encode('ascii')
                except UnicodeEncodeError:
                    out.append(f'{code}: non-ASCII in {key}')
    return out


# ---------------------------------------------------------------- site section (#918)
# Everything below feeds the hidden real estate pages in build.py. Nothing is built while
# REAL_ESTATE_LIVE is False unless a reviewer sets PTL_PREVIEW_RE=1 for a local preview build.
import csv

NATIONAL_LINE = 'National'
PRACTICE_MINUTES = 120  # national page allowance for 80 questions; labeled a practice allowance, not an official time


def _rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline='', encoding='utf-8-sig') as fh:
        return [{k: (v or '').strip() for k, v in r.items()} for r in csv.DictReader(fh)]


def _visible(r):
    return (r.get('Answer') in ('A', 'B', 'C', 'D') and r.get('ID')
            and not r.get('Source Type', '').lower().startswith('secondary'))


def _q(r, line, sec):
    return {'id': r['ID'], 'q': r['Question'], 'c': [r['Choice ' + x] for x in 'ABCD'],
            'a': 'ABCD'.index(r['Answer']), 'e': r['Explanation'], 'line': line, 'sec': sec,
            'src': r.get('Source', ''), 'url': r.get('Source URL', '')}


def load_national(data_dir):
    """National questions. `sec` is the Pearson VUE section name and `ps` the PSI one; the page script
    swaps `sec` to `ps` when the reader's exam is a PSI exam (site/src/re-vendor.js)."""
    out = []
    for r in _rows(os.path.join(data_dir, 'RE_General_Bank.csv')):
        if not _visible(r):
            continue
        q = _q(r, NATIONAL_LINE, PEARSON[r['Pearson Section']][0])
        q['ps'] = PSI[r['PSI Section']][0]
        out.append(q)
    return out


def load_state(data_dir, names):
    """State questions by state code. Line is '<State> law' so results group them apart from national."""
    out = {}
    for r in _rows(os.path.join(data_dir, 'RE_State_Questions.csv')):
        if not _visible(r):
            continue
        code = r['State'].upper()
        out.setdefault(code, []).append(_q(r, f'{names.get(code, code)} law', r['Topic']))
    return out


def vendor_functions(vendor, total):
    """{section name: {'count': n}} in outline order for the vendor's national mix."""
    table = PEARSON if vendor == 'Pearson VUE' else PSI
    if vendor == 'Pearson VUE' and total != SCORED:
        raise ValueError('Pearson mix is defined for 80 scored questions')
    mix = section_mix(vendor, total)
    return {table[k][0]: {'name': table[k][0], 'count': n, 'line': NATIONAL_LINE} for k, n in mix.items()}


def topic_order(qs):
    """State topics in the order they first appear in the bank (the waves follow the state outline)."""
    seen = []
    for q in qs:
        if q['sec'] not in seen:
            seen.append(q['sec'])
    return seen


def national_spec(vendor):
    fns = vendor_functions(vendor, SCORED)
    return {'name': 'Real estate national', 'questions': SCORED, 'minutes': PRACTICE_MINUTES, 'passing_score': '',
            'functions': fns, 'source_url': '', 'section_label': 'section',
            'official_note': ('Each state sets its own passing score for the national portion, and some report a scaled score. '
                              'This practice result is not an official result or a guarantee of passing.')}


def state_spec(code, d, state_qs, state_name):
    """Full-exam spec for one state's page, or None when the state's scored count is not verified (NY)."""
    topics = topic_order(state_qs)
    portion = f'{state_name} state portion'
    note = (f"{state_name} {d['license_name'].lower()} exam passing rule: {d['passing']}. " if d.get('passing') else '') + \
        'This practice result is not an official result or a guarantee of passing.'
    if d['shape'] == 'Single state exam':
        if not d.get('state_scored') or len(state_qs) < d['state_scored']:
            return None
        fns = {portion: {'name': f'{state_name} exam', 'count': d['state_scored'], 'keys': topics, 'line': f'{state_name} law'}}
        total = d['state_scored']
    else:
        nat = d.get('national_scored') or SCORED
        fns = vendor_functions(d['vendor'], nat)
        if not d.get('state_scored') or len(state_qs) < d['state_scored']:
            return None
        fns[portion] = {'name': portion, 'count': d['state_scored'], 'keys': topics, 'line': f'{state_name} law'}
        total = nat + d['state_scored']
    return {'name': f"{state_name} {d['license_name'].lower()}", 'questions': total,
            'minutes': d.get('time_minutes') or round(total * 1.5), 'passing_score': '',
            'functions': fns, 'source_url': d.get('source', ''), 'section_label': 'section', 'official_note': note}


def done_states(data_dir, definitions, names):
    """States with a live page: questions in the state bank and an exam definition with a license name and shape."""
    bank = load_state(data_dir, names)
    out = []
    for code, qs in bank.items():
        d = definitions['states'].get(code) or {}
        if qs and d.get('license_name') and d.get('shape') and d.get('vendor'):
            out.append(code)
    return sorted(out, key=lambda c: names.get(c, c))
