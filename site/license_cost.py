"""License cost calculator (#1754): turns the sourced state facts into cost lines and totals.

The facts in site/data are sentences ("$50 per line of authority ... up to $40 can also apply"), so nothing here
reads a price out of a sentence. site/content/license_costs.json holds the amounts for each state, checked by hand
for someone who gets both lines (life and health, or property and casualty). An amount counts only while every
dollar figure in it still appears in the state's own facts for that line. When a fact changes and the amount does
not, the line drops out of the total and the page shows the sentence and its source instead of a stale number.

Amounts are written like "55+43" (added up) or "100..100+40" (a range). They are kept in cents to add exactly.
"""
import re

LINES = [  # key, heading, fact labels
    ('exam', 'State exam', ('Exam fee', 'PSI convenience fee')),
    ('license', 'License application', ('License fee', 'License filing fee', 'Application fee', 'Application processing fee')),
    ('prints', 'Fingerprints or background check', ('Fingerprints', 'Background check', 'Background check fee')),
]
EDUCATION = 'Pre-licensing education'
FIG = re.compile(r'\$\s?(\d[\d,]*(?:\.\d\d)?)')
SPEC = re.compile(r'\d+(?:\.\d\d)?(?:\+\d+(?:\.\d\d)?)*(?:\.\.\d+(?:\.\d\d)?(?:\+\d+(?:\.\d\d)?)*)?')


def cents(s): return int(round(float(s.replace(',', '')) * 100))


def parse(spec):
    """'100..100+40' -> (10000, 14000, {10000, 4000}). Raises ValueError on anything else."""
    if not isinstance(spec, str) or not SPEC.fullmatch(spec): raise ValueError(f'bad amount {spec!r}')
    ends = [[cents(x) for x in part.split('+')] for part in spec.split('..')]
    lo, hi = sum(ends[0]), sum(ends[-1])
    if lo > hi: raise ValueError(f'range runs backwards: {spec!r}')
    return lo, hi, {x for part in ends for x in part}


def line(facts, labels, spec):
    """One cost line: status 'ok' (amount in lo, hi), 'none' (sourced "Not required"), 'open' (on file, but not
    counted) or 'missing', with the facts it came from."""
    mine = [f for f in facts if f['label'] in labels and str(f.get('url', '')).startswith('https://')]
    out = {'facts': [{k: f[k] for k in ('label', 'value', 'source', 'url')} for f in mine]}
    figs = {cents(x) for f in mine for x in FIG.findall(f['value'])}
    if spec and figs:
        lo, hi, need = parse(spec)
        if need <= figs: return dict(out, status='ok', lo=lo, hi=hi)
    if any(f['value'].lower().startswith('not required') for f in mine) and not figs: return dict(out, status='none', lo=0, hi=0)
    # A fact with no price in it ("Required, by Livescan") tells the visitor something, but the cost is still missing.
    return dict(out, status='open' if figs else 'missing')


def state(facts, specs):
    """All lines for one state, plus the total of the ones that count."""
    lines = [dict(line(facts, labels, (specs or {}).get(k)), key=k, name=nm) for k, nm, labels in LINES]
    counted = [x for x in lines if x['status'] in ('ok', 'none')]
    edu = [{k: f[k] for k in ('label', 'value', 'source', 'url')} for f in facts
           if f['label'] == EDUCATION and str(f.get('url', '')).startswith('https://')]
    return {'lines': lines, 'education': edu, 'lo': sum(x['lo'] for x in counted), 'hi': sum(x['hi'] for x in counted),
            'uncounted': len(lines) - len(counted), 'complete': len(counted) == len(lines) and bool(edu)}


def money(c): return f'${c // 100:,}' + (f'.{c % 100:02d}' if c % 100 else '')
def span(lo, hi): return money(lo) if lo == hi else f'{money(lo)} to {money(hi)}'
