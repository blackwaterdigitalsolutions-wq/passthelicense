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
