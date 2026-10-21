#!/usr/bin/env python3
"""
Builds the static Pass the License site into dist/.

Data: drop question CSVs into data/. Each file is classified by its columns:
  - general bank: ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation
  - state bank:   ID, State, Topic, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type
Rules (from claude/HANDOFF-question-data-for-site.md):
  - LH_Question_Bank_Batch1.csv is an old duplicate and is never imported.
  - State rows whose Source Type starts with "Secondary" are unverified and are hidden.
  - New Line values and new State codes get filters and pages automatically.
Run: python3 build.py
"""
import csv, json, os, re, shutil, html, datetime, glob, posixpath
from state_applicability import validate as validate_applicability
import lastmod

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
DATA = os.path.join(ROOT, 'data')
DIST = os.path.join(ROOT, 'dist')
SITE = 'https://passthelicense.com'
CONTACT = 'hello@passthelicense.com'
ADSENSE_CLIENT = 'ca-pub-8375256374217128'
ADSENSE_SCRIPT = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
                  f'?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>')
# Google Analytics 4 (issue #213; property created 2026-10-20 under the
# Blackwater Digital Solutions Google account). Cloudflare Web Analytics
# stays on as well -- Trevor's call, 2026-10-20.
GA_MEASUREMENT_ID = 'G-2CVVR2BTSH'
GA_SCRIPT = ('<!-- Google tag (gtag.js) -->\n'
             f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>\n'
             '<script>\n'
             'window.dataLayer = window.dataLayer || [];\n'
             'function gtag(){dataLayer.push(arguments);}\n'
             "gtag('js', new Date());\n"
             f"gtag('config', '{GA_MEASUREMENT_ID}');\n"
             '</script>')
# Issue #91 backend: Cloudflare Pages Functions in /functions/api/ save signups and
# test feedback to the D1 database "passthelicense-site" (binding name DB, set in the
# Pages dashboard). Set either to '' to fall back to a prefilled email to CONTACT.
EMAIL_ENDPOINT = '/api/subscribe'
FEEDBACK_ENDPOINT = '/api/feedback'
TODAY = datetime.date.today()
BW_LOGO = 'blackwater-logo.webp'        # Blackwater logo for light backgrounds, in src/
BW_LOGO_DARK = 'blackwater-logo-dark.webp'  # version for dark mode
SKIP_FILES = {'LH_Question_Bank_Batch1.csv'}
STATE_SHARE_TEXT = 'about a quarter'
SAMPLE_ID = 'L-073'  # question shown in the home page hero
# Date shown at the top of each legal page. Change it only when that page's text changes.
LEGAL_UPDATED = {'disclaimer.html': 'October 14, 2026', 'privacy.html': 'October 20, 2026', 'terms.html': 'October 14, 2026'}
FONT_FILES = ['lexend-400.woff2', 'lexend-700.woff2', 'bricolage-grotesque-700.woff2', 'bricolage-grotesque-800.woff2']
IMG_FILES = ['og-image.png', 'favicon.svg', 'favicon-32.png', 'favicon.ico', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png']
# Pass the License logo files (Check Seal, brand/pass-the-license/), copied to /assets/
BRAND_FILES = ['logo-footer.svg', 'logo-mark.svg', 'logo-512.png', 'logo-light.svg', 'logo-dark.svg']

def e(s): return html.escape(str(s), quote=True)
def noun(n, one, many=None): return one if n == 1 else (many or one + 's')  # '1 question', '2 questions'
def plural(n, one, many=None): return f'{n} {noun(n, one, many)}'
def ttl(main):
    # Add the site name only when the whole title stays short enough to show in full in search results.
    full = f'{main} | Pass the License'
    return full if len(full) <= 62 else main
def sentence(s): return s[:1].upper() + s[1:].lower()
def slugify(s): return re.sub(r'[^a-z0-9]+', '-', s.lower().replace('ad&d', 'add').replace('&', 'and')).strip('-')

# ---------------------------------------------------------------- exams
# Which Lines make up each licensing exam, and the single-line page for each Line.
EXAM_DEFS = [
    {'slug': 'life-health', 'name': 'Life and Health', 'prefix': 'LH', 'lines': ['Life', 'Health'],
     'desc': 'Combined life, accident and health producer exam.',
     'state_areas': 'licensing and continuing education, required policy provisions, replacement rules, and the guaranty association',
     'line_pages': {'Life': ('life-insurance-practice-test', 'Life Insurance', 'Life insurance and annuities producer exam.'),
                    'Health': ('health-insurance-practice-test', 'Health Insurance', 'Accident and health (sickness) producer exam.')}},
    {'slug': 'property-casualty', 'name': 'Property and Casualty', 'prefix': 'PC', 'lines': ['Property', 'Casualty'],
     'desc': 'Homeowners, auto, commercial lines, and general liability.',
     'state_areas': 'licensing and continuing education, auto liability minimums, cancellation and nonrenewal notice rules, and the guaranty fund',
     'line_pages': {'Property': ('property-insurance-practice-test', 'Property Insurance', 'Property producer exam.'),
                    'Casualty': ('casualty-insurance-practice-test', 'Casualty Insurance', 'Casualty producer exam.')}},
]
COMING_SOON = [('SIE', 'Securities Industry Essentials, the entry exam for securities careers.'),
               ('Series 6', 'Investment company and variable contracts representative.'),
               ('Series 7', 'General securities representative.'),
               ('Series 63', 'Uniform securities agent state law exam.'),
               ('Series 65 and 66', 'Investment adviser and combined state law exams.')]

STATE_NAMES = {'AL':'Alabama','AK':'Alaska','AZ':'Arizona','AR':'Arkansas','CA':'California','CO':'Colorado','CT':'Connecticut','DE':'Delaware',
 'DC':'District of Columbia','FL':'Florida','GA':'Georgia','HI':'Hawaii','ID':'Idaho','IL':'Illinois','IN':'Indiana','IA':'Iowa','KS':'Kansas',
 'KY':'Kentucky','LA':'Louisiana','ME':'Maine','MD':'Maryland','MA':'Massachusetts','MI':'Michigan','MN':'Minnesota','MS':'Mississippi',
 'MO':'Missouri','MT':'Montana','NE':'Nebraska','NV':'Nevada','NH':'New Hampshire','NJ':'New Jersey','NM':'New Mexico','NY':'New York',
 'NC':'North Carolina','ND':'North Dakota','OH':'Ohio','OK':'Oklahoma','OR':'Oregon','PA':'Pennsylvania','RI':'Rhode Island',
 'SC':'South Carolina','SD':'South Dakota','TN':'Tennessee','TX':'Texas','UT':'Utah','VT':'Vermont','VA':'Virginia','WA':'Washington',
 'WV':'West Virginia','WI':'Wisconsin','WY':'Wyoming','PR':'Puerto Rico'}

TOPIC_BLURB = {
 ('Life','Insurance Basics'): "Risk, hazards, perils, types of insurers, agent authority, and how insurance is regulated. The vocabulary in this section shows up across the whole exam.",
 ('Life','General Concepts'): "Contract law, insurable interest, agent authority, and what makes a risk insurable. These ideas show up all over the exam, so it pays to know them cold.",
 ('Life','Policy Types'): "Term, whole life, universal, variable, and specialty policies. Know how premiums, death benefits, and cash values behave in each one.",
 ('Life','Provisions, Options, and Riders'): "Grace period, incontestability, nonforfeiture and dividend options, settlement options, beneficiaries, and common riders. This is usually the heaviest section on the life exam.",
 ('Life','Underwriting and Delivery'): "Field underwriting, consumer reports, the MIB, receipts, policy delivery, replacement, and unfair trade practices like twisting and rebating.",
 ('Life','Annuities'): "Accumulation and payout, immediate vs. deferred, fixed, variable, and indexed annuities, suitability, taxation, and 1035 exchanges.",
 ('Life','Taxes, Retirement, and Business Uses'): "Taxation of death benefits and cash values, MECs, IRAs and qualified plans, group term life, key person coverage, buy-sell agreements, and Social Security.",
 ('Health','Plan Types and Basics'): "HMOs, PPOs, POS plans, major medical, HSAs, FSAs, dental, and cost containment. A foundation for everything else on the health exam.",
 ('Health','Federal Health Laws'): "The Affordable Care Act, HIPAA, metal tiers, special enrollment, the employer mandate, and Medicare secondary payer rules.",
 ('Health','Uniform Mandatory Provisions'): "The required provisions in every individual health policy: notice and proof of claim, grace periods, reinstatement, legal actions, and more. Expect number-heavy questions.",
 ('Health','Optional Provisions'): "Change of occupation, relation of earnings to insurance, misstatement of age, illegal occupation, intoxicants, and the other optional provisions.",
 ('Health','Renewability'): "Noncancellable, guaranteed renewable, conditionally renewable, optionally renewable, and cancellable policies, ranked from most to least protection.",
 ('Health','Disability Income'): "Definitions of disability, elimination and benefit periods, presumptive, recurrent, residual, and partial benefits, riders, taxation, and business disability coverage.",
 ('Health','Medical Expense and Continuation'): "Deductibles and coinsurance math, stop-loss, coordination of benefits, COBRA, and ACA dependent rules.",
 ('Health','Group Insurance and AD&D'): "Master policies and certificates, participation requirements, METs, self-funding, conversion, experience rating, and AD&D principal and capital sums.",
 ('Health','Medicare, Medicaid, and LTC'): "Medicare Parts A through D, enrollment periods, Medigap, Medicaid, and long-term care triggers, ADLs, partnership policies, and required LTC provisions.",
}

# ---------------------------------------------------------------- load data
GEN, STATEQ, HIDDEN, SKIPPED = [], [], [], []
APPLICABILITY = json.load(open(os.path.join(DATA, 'state_applicability.json'), encoding='utf-8'))
STATE_ROWS = {}
for path in sorted(glob.glob(os.path.join(DATA, '*.csv'))):
    name = os.path.basename(path)
    if name in SKIP_FILES:
        SKIPPED.append(name); continue
    rows = list(csv.DictReader(open(path, encoding='utf-8-sig')))
    if not rows: continue
    cols = set(rows[0].keys())
    prefix = name.split('_')[0].upper()
    for r in rows:
        r = {k: (v or '').strip() for k, v in r.items()}
        if not r.get('ID') or r.get('Answer', '') not in ('A', 'B', 'C', 'D'): continue
        q = {'id': r['ID'], 'q': r['Question'], 'c': [r['Choice A'], r['Choice B'], r['Choice C'], r['Choice D']],
             'a': 'ABCD'.index(r['Answer']), 'e': r['Explanation']}
        if 'State' in cols:
            STATE_ROWS[r['ID']] = r
            if r.get('Source Type', '').lower().startswith('secondary'):
                HIDDEN.append(r['ID']); continue
            exam = next((x['slug'] for x in EXAM_DEFS if x['prefix'] == prefix), 'life-health')
            q.update({'st': r['State'].upper(), 'sec': r['Topic'], 'x': exam, 'src': r.get('Source', ''), 'url': r.get('Source URL', '')})
            q['lines'] = APPLICABILITY.get(r['ID'], {}).get('lines', [])
            STATEQ.append(q)
        elif 'Line' in cols:
            q.update({'line': r['Line'], 'sec': r['Section']})
            GEN.append(q)
validate_applicability(APPLICABILITY, STATE_ROWS, {x['prefix']: x['lines'] for x in EXAM_DEFS})
ids = [q['id'] for q in GEN + STATEQ]
dupes = sorted({i for i in ids if ids.count(i) > 1})
if dupes: raise SystemExit(f'Duplicate question IDs: {dupes[:10]}')

# State licensing facts and FAQs. data/state_facts.json is for the Life and Health exam; facts for
# another exam go in data/state_facts_<exam slug>.json (for example state_facts_property-casualty.json)
# with the same layout. Items whose status starts with "Secondary" are unverified and hidden, the same
# rule as the question banks. FACTS is keyed by (exam slug, state code).
FACTS, HIDDEN_FACTS = {}, []
for _fp in sorted(glob.glob(os.path.join(DATA, 'state_facts*.json'))):
    _fx = os.path.basename(_fp)[len('state_facts'):-len('.json')].lstrip('_-') or 'life-health'
    for code, st in json.load(open(_fp, encoding='utf-8'))['states'].items():
        keep = lambda items: [i for i in items if not i.get('status', '').lower().startswith('secondary')]
        HIDDEN_FACTS += [f"{code}: {i.get('label') or i.get('q')}" for i in st.get('facts', []) + st.get('faqs', [])
                         if i.get('status', '').lower().startswith('secondary')]
        for i in st.get('facts', []) + st.get('faqs', []):
            if not i.get('url', '').startswith('https://'):
                raise SystemExit(f"{os.path.basename(_fp)} {code}: missing https source URL on {i.get('label') or i.get('q')}")
        FACTS[(_fx, code.upper())] = dict(st, facts=keep(st.get('facts', [])), faqs=keep(st.get('faqs', [])))

# The state page FAQ "How much of the exam is state law?" uses the state's own numbers when the
# licensing facts give an exact split (issue #133); otherwise the generic line.
def state_law_share(x_slug, code, nm):
    st = FACTS.get((x_slug, code))
    if st:
        for f in st.get('facts', []):
            if f.get('label') == 'Exam length':
                v = f.get('value', '')
                m = re.search(r'\(\s*(\d+)\s+general\s*,\s*(\d+)\s+[\w ]*?law\s*\)', v, re.I)
                if m:
                    total, state_n = int(m.group(1)) + int(m.group(2)), int(m.group(2))
                    pct = round(100 * state_n / total)
                    return (f"About {pct} percent: {state_n} of the {total} scored questions cover {nm} law. "
                            f"Check the {nm} candidate handbook from your testing provider for the exact content outline.")
                m = re.search(r'(\d+)-minute general section plus a (\d+)-minute (\w+) section', v, re.I)
                if m:
                    gen, state_m = int(m.group(1)), int(m.group(2))
                    pct = round(100 * state_m / (gen + state_m))
                    return (f"About {pct} percent of exam time: a {state_m}-minute {nm} section alongside the {gen}-minute general section. "
                            f"Check the {nm} candidate handbook from your testing provider for the exact content outline.")
    return (f"State law is usually around 20 to 30 percent of a state's producer exam. "
            f"Check the {nm} candidate handbook from your testing provider for the exact content outline.")

# Derive seconds per question only from a verified Exam length fact that names the
# matching license scope. A combined exam's allowance does not describe a single line.
_WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4}
def exam_pace(text):
    t = text.lower().replace(',', '')
    m = re.search(r'(\d+)\s+(?:scored\s+|total\s+|multiple-choice\s+|exam\s+)?(?:questions|items)', t)
    if not m: m = re.search(r'(\d+)\s+(?:scored\s+)?plus\s+\d+\s+(?:unscored|pretest)', t)
    if not m: return None
    q = int(m.group(1))
    extra = re.search(r'(?:plus|and)\s+(\d+)\s+(?:unscored|pretest|non-scored|experimental)', t[m.end():m.end() + 120])
    if not extra and 'plus' in m.group(0):
        extra = re.search(r'plus\s+(\d+)\s+(?:unscored|pretest)', m.group(0))
    if extra: q += int(extra.group(1))
    rest = t[m.start():]
    h = re.search(r'(\d+(?:\.\d+)?|one|two|three|four)\s*-?\s*(?:hours?|hrs?)(?:\s*(?:and\s*)?(\d+)\s*min)?', rest)
    mn = re.search(r'(\d+)\s*min', rest)
    if h and (not mn or h.start() <= mn.start()):
        v = h.group(1); secs = float(_WORDS.get(v, v)) * 3600 + (int(h.group(2)) * 60 if h.group(2) else 0)
    elif mn: secs = int(mn.group(1)) * 60
    else: return None
    pace = round(secs / q)
    return pace if 30 <= pace <= 180 else None

def exam_paces(text, lines):
    found = {}
    for piece in re.split(r'\.\s+(?=[A-Z])', text):
        t = piece.lower()
        pace = exam_pace(piece)
        if not pace: continue
        if 'combined' in t:
            scopes = ['combined']
        else:
            a, b = lines
            has_a = a.lower() in t
            has_b = b.lower() in t or (b == 'Health' and ('accident' in t or 'disability' in t))
            if has_a and has_b:
                scopes = lines if ' or ' in t and ('alone' in t or 'only' in t) else ['combined']
            elif has_a or has_b:
                scopes = [a if has_a else b]
            else:
                scopes = []  # The fact does not identify which exam the time belongs to.
        for scope in scopes:
            if scope in found and found[scope] != pace: found[scope] = None
            elif scope not in found: found[scope] = pace
    return {scope: pace for scope, pace in found.items() if pace}

PACE = {}
for (slug, code), st in FACTS.items():
    lines = next(x['lines'] for x in EXAM_DEFS if x['slug'] == slug)
    for fact in st['facts']:
        if fact.get('label') == 'Exam length':
            for scope, pace in exam_paces(fact['value'], lines).items():
                PACE[(slug, code, scope)] = pace

def pace_attr(x):
    by_state = {code: {scope: pace for (slug, c, scope), pace in PACE.items() if slug == x['slug'] and c == code}
                for code in x['states']}
    return f' data-paces="{e(json.dumps(by_state, separators=(",", ":")))}"'

# The quiz results screen shows an official passing score only when a state's "Passing score" fact states
# exactly one plain percentage (issue #233). Scaled scores, bare numbers, raw question counts and per-exam
# splits return None, and the quiz then shows a neutral score instead of guessing.
def official_pass_pct(text):
    t = (text or '').strip()
    pcts = re.findall(r'(\d{1,3}(?:\.\d+)?)\s*(?:percent|%)', t, re.I)
    if len(pcts) != 1 or not re.match(r'\d{1,3}(?:\.\d+)?\s*(?:percent|%)', t, re.I):
        return None
    if re.search(r'scaled|alone|only', t, re.I):
        return None
    v = float(pcts[0])
    return int(v) if v == int(v) and 50 <= v <= 95 else None
# keyed like FACTS: (exam slug, state code) -> (percent, source name, source URL); a fact is already
# license-specific because each exam has its own state facts file.
PASS = {}
for _k, _st in FACTS.items():
    for _f in _st['facts']:
        if _f.get('label') == 'Passing score':
            _p = official_pass_pct(_f.get('value', ''))
            if _p: PASS[_k] = (_p, _f.get('source', ''), _f.get('url', ''))

LINES = []
for q in GEN:
    if q['line'] not in LINES: LINES.append(q['line'])

# exams that have data; any Line not in a definition gets its own exam
EXAMS = []
for d in EXAM_DEFS:
    present = [l for l in d['lines'] if l in LINES]
    if present: EXAMS.append(dict(d, lines=present, all_lines=d['lines']))
for l in LINES:
    if not any(l in x['lines'] for x in EXAMS):
        s = slugify(l)
        EXAMS.append({'slug': s, 'name': l, 'prefix': '', 'lines': [l], 'all_lines': [l], 'desc': f'{l} producer exam.', 'line_pages': {},
                      'state_areas': 'licensing and continuing education and other state rules'})
for x in EXAMS:
    x['page'] = f"{x['slug']}-practice-test.html"
    x['n'] = sum(q['line'] in x['lines'] for q in GEN)
    x['states'] = sorted({q['st'] for q in STATEQ if q['x'] == x['slug']}, key=lambda c: STATE_NAMES.get(c, c))
    x['lp'] = {}
    if len(x['lines']) > 1:
        for l in x['lines']:
            slug, title, desc = x['line_pages'].get(l, (f'{slugify(l)}-insurance-practice-test', f'{l} Insurance', f'{l} producer exam.'))
            x['lp'][l] = {'page': slug + '.html', 'title': title, 'desc': desc, 'n': sum(q['line'] == l for q in GEN)}

TOPICS = []
for q in GEN:
    k = (q['line'], q['sec'])
    t = next((t for t in TOPICS if t['key'] == k), None)
    if not t:
        t = {'key': k, 'line': k[0], 'sec': k[1], 'slug': f'{slugify(k[0])}-{slugify(k[1])}'.replace('-and-', '-'), 'n': 0}
        TOPICS.append(t)
    t['n'] += 1

STATES = []  # one entry per (exam, state)
for x in EXAMS:
    for c in x['states']:
        nm = STATE_NAMES.get(c, c)
        qs = [q for q in STATEQ if q['st'] == c and q['x'] == x['slug']]
        STATES.append({'code': c, 'name': nm, 'exam': x, 'qs': qs, 'n': len(qs),
                       'page': f"states/{slugify(nm)}-{slugify(x['name'])}-practice-exam.html"})
STATE_PAGE = {(s['exam']['slug'], s['code']): s for s in STATES}

# Coverage wording follows the data: an exam with every jurisdiction says so, one still filling in
# says "N states so far", and the "not listed / more coming" notes show only while something is missing.
JURISDICTIONS = [c for c in STATE_NAMES if c != 'PR']  # 50 states plus DC
def complete(x): return set(JURISDICTIONS) <= set(x['states'])
def states_phrase(x): return 'all 50 states plus DC' if complete(x) else plural(len(x['states']), 'state')
ALL_LISTED = set(JURISDICTIONS) <= {s['code'] for s in STATES}  # every state has at least one exam's state law
INCOMPLETE = [x for x in EXAMS if not complete(x)]
N_GEN, N_STATE = len(GEN), len(STATEQ)

# ---------------------------------------------------------------- layout
FONTS = ('<link rel="preload" href="/assets/fonts/lexend-400.woff2" as="font" type="font/woff2" crossorigin>'
         '<link rel="preload" href="/assets/fonts/bricolage-grotesque-800.woff2" as="font" type="font/woff2" crossorigin>')
FAVICON = ('<link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png">'
           '<link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">')
MARK = ('<svg class="mark" width="32" height="32" viewBox="0 0 64 64" aria-hidden="true"><circle class="bg" cx="32" cy="32" r="30" fill="#1d2b6b"/>'
        '<circle cx="32" cy="32" r="25" fill="none" stroke="#ffe14d" stroke-width="1.6"/>'
        '<path d="M19.5 33l8.5 8.5 16.5-17.5" stroke="#ffe14d" stroke-width="6.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
NAV = [('index.html', 'Home'), ('states.html', 'States'), ('topics.html', 'Study topics'), ('about.html', 'About')]
MAIN = EXAMS[0]

def bw_credit(p, big=False, on_dark=False):
    if os.path.exists(os.path.join(SRC, BW_LOGO)):
        h = 84 if big else 22
        img = lambda f: f'<img src="{p}assets/{f}" alt="Blackwater Digital Solutions" width="{round(h*5.2)}" height="{h}" style="height:{h}px;width:auto;vertical-align:middle">'
        if on_dark: return img(BW_LOGO_DARK)
        return f'<span class="theme-logo"><span class="for-light">{img(BW_LOGO)}</span><span class="for-dark">{img(BW_LOGO_DARK)}</span></span>'
    return '<strong>Blackwater Digital Solutions</strong>'

def _quiz_scripts(body, p):
    """Question-data <script> tags for a page (issue #145). The bank is split at build time:
    q-meta.js (states + topic URLs), q-<exam>.js (general bank), q-state-<CODE>.js (state law).
    Every file appends to window.QUESTIONS, so quiz.js reads it unchanged. Pages with a fixed
    state get that state's file; the exam test pages load state files on demand in quiz.js.
    The home page inlines its one sample question and loads no question files."""
    m = re.search(r'data-sample="([^"]+)"', body)
    if m and 'data-quiz' not in body:
        sq = next((q for q in GEN if q['id'] == m.group(1)), None)
        if sq:
            return '<script>window.SAMPLE_QUESTION=' + json.dumps(sq, ensure_ascii=True).replace('</', '<\\/') + ';</script>\n'
        return ''
    m = re.search(r'data-exam="([^"]+)"', body)
    if not m:
        return ''
    tags = (f'<script src="{p}assets/q-meta.js"></script>\n'
            f'<script src="{p}assets/q-{m.group(1)}.js"></script>\n')
    ms = re.search(r'data-state="([A-Z]{2})"', body)
    if ms:
        tags += f'<script src="{p}assets/q-state-{ms.group(1)}.js"></script>\n'
    return tags


def page(path, title, desc, body, active='', schema=None, noindex=False):
    p = '../' * path.count('/')
    canon = SITE + '/' + ('' if path == 'index.html' else path[:-5])
    nav = ''.join(f'<a href="{p}{h}"' + (' aria-current="page"' if h == active else '') + f'>{t}</a>' for h, t in NAV)
    # with more than one exam live, "Practice now" opens the homepage exam picker
    # (issue #231: "#start" alone resolved to a fragment on the current page for
    # root-level pages; "index.html#start" lets clean_links rewrite it to /#start)
    nav += f'<a class="cta" href="{p}{MAIN["page"] if len(EXAMS) == 1 else "index.html#start"}">Practice now</a>'
    ld = ''.join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=True)}</script>' for s in (schema or []))
    col_tests = ''.join(f'<a href="{p}{x["page"]}">{e(x["name"])}</a>' + ''.join(f'<a href="{p}{v["page"]}">{e(l)} only</a>' for l, v in x['lp'].items()) for x in EXAMS)
    # footer links to each exam's state section instead of listing all 51 states (issue #111)
    col_states = ''.join(f'<a href="{p}states.html#{x["slug"]}">{e(x["name"])} by state</a>' for x in EXAMS)
    col_states += f'<a href="{p}states.html">All states</a>'
    states_h = 'State exams'
    col_topics = ''.join(f'<a href="{p}topics.html#{x["slug"]}">{e(x["name"])} topics</a>' for x in EXAMS)
    qjs = _quiz_scripts(body, p) if ('data-quiz' in body or 'data-sample' in body) else ''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{'<meta name="robots" content="noindex">' if noindex else f'<link rel="canonical" href="{canon}">'}
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Pass the License">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE}/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1d2b6b">
<meta name="p:domain_verify" content="6a43f7d412e6b9397fa7392e6b1dadfd">
{FAVICON}
{FONTS}
<script src="{p}assets/theme.js"></script>
<link rel="stylesheet" href="{p}assets/site.css">
{ld}
{ADSENSE_SCRIPT}
{GA_SCRIPT}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap">
    <a class="logo" href="{p}index.html" aria-label="Pass the License home">{MARK}Pass the License</a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="nav">Menu</button>
    <nav class="main" id="nav" aria-label="Main">{nav}<label class="theme-control" for="theme-choice">Theme <select id="theme-choice" autocomplete="off"><option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select></label></nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site">
  <div class="wrap">
    <a class="fbrand" href="{p}index.html"><img src="{p}assets/logo-footer.svg" alt="Pass the License, by Blackwater Digital Solutions" width="344" height="60"></a>
    <div class="fcols">
      <div><h4>Practice tests</h4>{col_tests}<a href="{p}exams.html">All exams</a></div>
      <div><h4>{states_h}</h4>{col_states}</div>
      <div><h4>Study</h4>{col_topics}<a href="{p}topics.html">All topics</a></div>
      <div><h4>Site</h4>
        <a href="{p}about.html">About</a>
        <a href="{p}contact.html">Contact</a>
        <a href="{p}disclaimer.html">Disclaimer</a>
        <a href="{p}privacy.html">Privacy policy</a>
        <a href="{p}terms.html">Terms of use</a></div>
    </div>
    <p class="fine">Pass the License is an independent study aid. It is not affiliated with or endorsed by Pearson VUE, PSI, Prometric, any state insurance department, or any insurer. Practice questions are original and are not taken from any real exam. <a href="{p}disclaimer.html">Read the full disclaimer</a>.</p>
    <div class="newsletter">
      <h4>Get updates by email</h4>
      <p>One short email when we add new exams or states. No spam, ever.</p>
      <form data-newsletter>
        <input type="email" name="email" required maxlength="120" placeholder="you@example.com" aria-label="Email address" autocomplete="email">
        <input type="text" name="website" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
        <button type="submit" class="btn go">Subscribe</button>
      </form>
      <p class="nl-status" data-nl-status role="status" aria-live="polite" hidden></p>
    </div>
    <p class="fine">&copy; <span data-year>{TODAY.year}</span> Pass the License. A {bw_credit(p, on_dark=True)} site.</p>
  </div>
</footer>
{qjs}<script>window.PTL_EMAIL_ENDPOINT="{EMAIL_ENDPOINT}";window.PTL_FEEDBACK_ENDPOINT="{FEEDBACK_ENDPOINT}";</script>
<script src="{p}assets/quiz.js"></script>
</body>
</html>
'''

def crumbs(p, items):
    out = [f'<a href="{p}index.html">Home</a>']
    for href, label in items:
        out.append(f'<a href="{p}{href}">{e(label)}</a>' if href else e(label))
    return '<div class="crumbs">' + ' / '.join(out) + '</div>'

def crumb_schema(items):
    lst = [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'}]
    for i, (href, label) in enumerate(items, 2):
        lst.append({'@type': 'ListItem', 'position': i, 'name': label, 'item': SITE + '/' + href.split('#')[0][:-5]})
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': lst}

def faq_html(faqs):
    # Each FAQ is (question, answer) or (question, answer, source name, source URL).
    out = ''
    for f in faqs:
        cite = (f'<span class="cite">Source: <a href="{e(f[3])}" target="_blank" rel="nofollow noopener">{e(f[2])}</a></span>'
                if len(f) > 3 and f[3] else '')
        out += f'<details class="faq"><summary>{e(f[0])}</summary><p>{e(f[1])}{cite}</p></details>'
    return out

def faq_schema(faqs):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': f[0], 'acceptedAnswer': {'@type': 'Answer', 'text': f[1]}} for f in faqs]}

def topic_grid(p, x, h='h3'):
    """One exam's topics, grouped by Line. A Line the exam is defined with but that has no questions yet
    (for example Casualty before its bank is published) shows as coming soon."""
    out = ''
    for line in x['all_lines']:
        ts = [t for t in TOPICS if t['line'] == line]
        if ts:
            out += f'<div class="tgroup" id="{slugify(line)}"><{h}>{e(line)}</{h}><div class="tlist">'
            out += ''.join(f'<a href="{p}topics/{t["slug"]}.html">{e(t["sec"])}<span>{plural(t["n"], "question")}</span></a>' for t in ts)
            out += '</div></div>'
        else:
            out += (f'<div class="tgroup" id="{slugify(line)}"><{h}>{e(line)} <span class="pill soon">Coming soon</span></{h}>'
                    f'<p class="note">{e(line)} topics are being written now.</p></div>')
    return out

def exam_jump(exams, label='Jump to an exam'):
    """Jump links to the per-exam sections on the same page (ids are the exam slugs)."""
    if len(exams) < 2: return ''
    return f'<nav class="jump" aria-label="{e(label)}">' + ''.join(f'<a href="#{x["slug"]}">{e(x["name"])}</a>' for x in exams) + '</nav>'

def state_soon(p, x, nm=''):
    """Shown where an exam has no state law questions yet."""
    where = f'{e(nm)} ' if nm else ''
    return (f'<div class="soon-box"><span class="pill soon">Coming soon</span>'
            f'<p>{where}{e(x["name"])} state law questions are being written now. Until they are ready, the '
            f'<a href="{p}{x["page"]}">general {e(x["name"].lower())} practice test</a> covers what every state\'s exam has in common.</p></div>')

def state_law(p, x, az=True):
    """State picker for one exam, or the coming-soon note when it has no state questions yet."""
    return state_quick(p, x, az) if x['states'] else state_soon(p, x)

POPULAR = ['CA', 'TX', 'FL', 'NY', 'PA', 'IL', 'OH', 'GA']  # largest states first

def state_grid(p, exam=None):
    """Full A-Z list (States page): light rows grouped by first letter."""
    ss = sorted([s for s in STATES if not exam or s['exam'] is exam], key=lambda s: s['name'])
    out = ''
    for letter in sorted({s['name'][0] for s in ss}):
        rows = ''.join(f'<a href="{p}{s["page"]}"><span class="nm">{e(s["name"])}</span>'
                       f'<span class="ct">{plural(s["n"], "state question")}</span></a>' for s in ss if s['name'][0] == letter)
        out += f'<div class="sgroup"><h3>{letter}</h3>{rows}</div>'
    return f'<div class="states">{out}</div>'

def state_quick(p, exam=None, az=True):
    """Compact picker (test and topic pages): big-state cards, then one-tap A-Z state buttons.
    az=False (home) keeps only the big-state cards and a link to the full list, to keep the page short."""
    ss = sorted([s for s in STATES if not exam or s['exam'] is exam], key=lambda s: s['name'])
    by_code = {s['code']: s for s in ss}
    pop = [by_code[c] for c in POPULAR if c in by_code]
    cards = ''.join(f'<a href="{p}{s["page"]}"><b>{e(s["name"])}</b><span>{plural(s["n"], "state question")}</span></a>' for s in pop)
    btns = ''.join(f'<a href="{p}{s["page"]}" title="{e(s["name"])}" aria-label="{e(s["name"])} practice exam">{s["code"]}</a>' for s in ss)
    if not az:
        label = 'all 50 states plus DC' if exam and complete(exam) else f'all {plural(len(ss), "state")}'
        return (f'<div class="spop">{cards}</div>'
                f'<p class="note"><a href="{p}states.html{"#" + exam["slug"] if exam else ""}">See {label}</a></p>')
    return (f'<div class="spop">{cards}</div>'
            f'<p class="az-label">{"All 50 states plus DC" if exam and complete(exam) else plural(len(ss), "state")}, A-Z</p><div class="az">{btns}</div>'
            f'<p class="note"><a href="{p}states.html{"#" + exam["slug"] if exam else ""}">See every state with question counts</a></p>')

def state_law_all(p):
    """State law for pages that are not tied to one exam (home): one labeled block per exam,
    a picker where state questions exist and a coming-soon note where they do not."""
    if len(EXAMS) == 1: return state_law(p, EXAMS[0], az=False)
    return ''.join(f'<div class="xblock"><h3>{e(x["name"])}</h3>{state_law(p, x, az=False)}</div>' for x in EXAMS)

def exam_cards(p, include_soon=True):
    out = '<div class="exams">'
    for x in EXAMS:
        extra = f' Plus state law for {states_phrase(x)}.' if x['states'] else ' State law questions coming soon.'
        out += (f'<a class="exam" href="{p}{x["page"]}"><span class="pill">Available</span><h3>{e(x["name"])}</h3>'
                f'<p>{e(x["desc"])} {plural(x["n"], "question")}.{extra}</p><span class="go">Start practicing</span></a>')
    if include_soon:
        soon = [(d['name'], d['desc']) for d in EXAM_DEFS if d['slug'] not in [x['slug'] for x in EXAMS]] + COMING_SOON
        for name, d in soon:
            out += f'<div class="exam dim"><span class="pill soon">Coming soon</span><h3>{e(name)}</h3><p>{e(d)}</p></div>'
    return out + '</div>'

def study_list(qs, show_source=False):
    out = ''
    for i, q in enumerate(qs, 1):
        choices = ''.join(f'<li>{e(c)}</li>' for c in q['c'])
        cite = (f'<div class="cite">Source: <a href="{e(q["url"])}" target="_blank" rel="nofollow noopener">{e(q["src"])}</a></div>'
                if show_source and q.get('url') else '')
        out += (f'<div class="sq"><p class="qt">{i}. {e(q["q"])}</p><ol>{choices}</ol>'
                f'<details><summary>Show answer</summary><div><b>{"ABCD"[q["a"]]}. {e(q["c"][q["a"]])}</b><br>{e(q["e"])}{cite}</div></details></div>')
    return out

FILES = {}
soon_names = [d['name'] for d in EXAM_DEFS if d['slug'] not in [x['slug'] for x in EXAMS]] + [n for n, _ in COMING_SOON]

# ---------------------------------------------------------------- home
def _and(names): return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
def _state_law_status(x):
    if complete(x): return f"{x['name']} state law questions are available for all 50 states plus DC"
    return (f"{x['name']} state law questions are available for {plural(len(x['states']), 'state')} so far, and more are being added"
            if x['states'] else f"{x['name']} state law questions are coming soon")
home_faqs = [
    ("Is Pass the License really free?", "Yes. Every practice test and study page is free with no account or sign-up. The site is supported by ads."),
    ("What score do I need to pass the insurance exam?", "The passing score differs by state and license, and some states report it as a scaled score instead of a percentage. Check your state's page or your exam provider's candidate handbook for the official requirement. Separately, we suggest aiming for 80 percent or better on longer practice tests. That is our own study target, not an official score, and it does not guarantee a result on the real exam."),
    ("Does the practice exam include my state's laws?", '. '.join(_state_law_status(x) for x in EXAMS) +
     ". Pick your exam and state, and your practice exam will mix in state law questions at about the same share as the real test."),
    ("How many questions are on the insurance license exam?", "It depends on your state, the license, and the testing provider. Combined exams such as life and health or property and casualty often have 100 to 150 scored questions. Check your state's candidate handbook for the exact count and time limit."),
    ("Are these the actual exam questions?", "No. These are original practice questions written to match the concepts on the exam. Real exam questions are confidential, so be wary of anyone claiming to sell them."),
]
# Home page study links: one card per Line (Life, Health, Property, Casualty) instead of every topic,
# pointing at that Line's section of the topics page. Topic pages stay linked from topics.html.
home_topic_links = ''.join(
    f'<a href="topics.html#{slugify(line)}">{e(line)}<span>{plural(len(ts), "topic")}, {plural(sum(t["n"] for t in ts), "question")}</span></a>'
    for x in EXAMS for line in x['all_lines'] for ts in [[t for t in TOPICS if t['line'] == line]] if ts)
exams_block = (f'<section class="block"><h2>Choose your exam</h2>{exam_cards("", include_soon=False)}<p class="note">Coming later: {e(", ".join(soon_names))}. <a href="exams.html">See all exams</a></p></section>'
               if len(EXAMS) > 1 else
               f'<section class="block"><h2>More exams on the way</h2><p class="sub">{e(MAIN["name"])} is live now. Next up: {e(", ".join(soon_names))}. <a href="exams.html">See all exams</a></p></section>')
# Hero picker: choose the exam, then the state. quiz.js sends you to that exam's state page, or to the
# exam's general test when that state (or that exam's state law) is not live yet. Routes are clean URLs.
def _clean(page): return '/' + page[:-5]
_routes = {x['slug']: {'name': x['name'], 'test': _clean(x['page']),
                       'states': {s['code']: _clean(s['page']) for s in STATES if s['exam'] is x}} for x in EXAMS}
_pick_codes = sorted({s['code'] for s in STATES}, key=lambda c: STATE_NAMES.get(c, c))
state_opts = ''.join(f'<option value="{c}">{e(STATE_NAMES.get(c, c))}</option>' for c in _pick_codes)
exam_pick = ('<fieldset class="xpick"><legend>Which license?</legend><div class="opts">' +
             ''.join(f'<label><input type="radio" name="exam" value="{x["slug"]}"{" checked" if x is MAIN else ""}><span>{e(x["name"])}</span></label>' for x in EXAMS) +
             '</div></fieldset>') if len(EXAMS) > 1 else f'<input type="hidden" name="exam" value="{MAIN["slug"]}">'
# the sample's "keep practicing" link goes to the exam the sample question belongs to
_sample_exam = next((x for x in EXAMS for q in GEN if q['id'] == SAMPLE_ID and q['line'] in x['lines']), MAIN)
general_links = (f'Or go straight to the <a href="{MAIN["page"]}">general {e(MAIN["name"].lower())} practice test</a>.' if len(EXAMS) == 1 else
                 'Or go straight to a general practice test: ' + ' or '.join(f'<a href="{x["page"]}">{e(x["name"])}</a>' for x in EXAMS) + '.')
body = f'''
<section class="hero">
  <div class="wrap hero-grid">
    <div>
      <h1>Practice for your insurance license exam</h1>
      <p class="lede">Exam-style questions with every answer explained, and your state's laws mixed in the way the real test does it. Free, no account.</p>
      <form class="state-pick" id="start" data-state-pick data-routes="{e(json.dumps(_routes, ensure_ascii=True, separators=(',', ':')))}">
        {exam_pick}
        <label for="hs">Which state are you testing in?</label>
        <div class="row">
          <select id="hs" name="state" required><option value="" disabled selected>Choose your state</option>{state_opts}{'' if ALL_LISTED else '<option value="other">My state is not listed</option>'}</select>
          <button class="btn go" type="submit">Start practicing</button>
        </div>
        <p class="pick-note" data-pick-note hidden></p>
      </form>
      <div class="resume home-resume" data-continue hidden role="status" aria-live="polite"></div>
      <p class="small">{general_links}</p>
    </div>
    <div class="sample" data-sample="{SAMPLE_ID}" data-next="{_sample_exam['page']}"></div>
  </div>
</section>
<div class="wrap">
  <div class="ad-slot" data-ad="home-top"></div>
  {exams_block}

  <section class="block">
    <h2>State practice exams</h2>
    <p class="sub">General questions plus that state's insurance laws, each one linked to the statute or regulation it comes from.</p>
    {state_law_all('')}
    {'' if ALL_LISTED else '<p class="note">Testing somewhere else? More states are on the way. The general practice tests cover what every state' + "'" + 's exam has in common.</p>'}
  </section>

  <section class="block">
    <h2>How to use it</h2>
    <div class="steps">
      <div><b>Learn one topic at a time</b>Use practice mode and read every explanation, even on the ones you get right.</div>
      <div><b>Drill your state's laws</b>State law is roughly a quarter of the real exam, and it's mostly numbers you have to memorize.</div>
      <div><b>Take full timed exams</b>Run 100 questions in exam mode. Scoring 80 percent or better a few times in a row is a good sign you're ready.</div>
    </div>
  </section>
</div>
<div class="band"><div class="wrap">
  <section class="block">
    <h2>Study by topic</h2>
    <p class="sub">Every section of {'the ' + MAIN['name'].lower() + ' exam' if len(EXAMS) == 1 else 'each exam'}. Each topic has a short quiz and every question with its answer.</p>
    <div class="tlist">{home_topic_links}</div>
    <p class="note"><a href="topics.html">See every topic</a></p>
  </section>
</div></div>
<div class="wrap">
  <section class="block narrow">
    <h2>Common questions</h2>
    {faq_html(home_faqs)}
  </section>
</div>'''
FILES['index.html'] = page('index.html', ttl('Free Insurance License Practice Tests'),
    f'Free insurance license practice tests: {", ".join(x["name"].lower() for x in EXAMS)}. {N_GEN + N_STATE} exam-style questions with explanations, state law questions, timed exams, and study by topic.',
    body, 'index.html', [
        {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Pass the License', 'url': SITE + '/'},
        {'@context': 'https://schema.org', '@type': 'Organization', 'name': 'Pass the License', 'url': SITE + '/',
         'logo': SITE + '/assets/logo-512.png',
         'parentOrganization': {'@type': 'Organization', 'name': 'Blackwater Digital Solutions'}},
        faq_schema(home_faqs)])

# ---------------------------------------------------------------- exam + line practice tests
def test_faqs(x):
    return [
    ("What is the difference between practice and exam mode?", "Practice mode shows the correct answer and an explanation right after each question. Exam mode is timed and holds your score until the end, like the real test, then breaks your score down by topic."),
    ("Can I add my state's laws?", f"Yes. Choose your state in the setup and {STATE_SHARE_TEXT} of your test will be state law questions, similar to the real exam. Or use your state's page for state-specific study."
     if x['states'] else f"Not yet. {x['name']} state law questions are being written now. Until they are ready, this test covers the general {x['name'].lower()} concepts that every state's exam has in common."),
    ("What score should I aim for?", "Passing scores differ by state and license, so check your state's page for the official score. As a study target, we suggest consistently scoring 80 percent or higher on longer practice exams. That is our own benchmark, and no practice score guarantees a result on the real exam."),
    ("Are the questions in the same order every time?", "No. Questions are shuffled on every attempt, so you learn the concept instead of memorizing a position. Answer choices are shuffled too, except choices that are numbers or dollar amounts, which are listed smallest to largest the way real exams do it."),
]
def test_page(fname, x, lines, label, h1, title, desc, intro):
    tops = [t for t in TOPICS if t['line'] in lines]
    tlinks = ''.join(f'<a href="topics/{t["slug"]}.html">{e(t["sec"])}<span>{plural(t["n"], "question")}</span></a>' for t in tops)
    states_block = (f'''<section class="block"><h2>Practice for your state</h2><p class="sub">State pages mix these questions with that state's insurance laws.</p>{state_quick('', x)}</section>''' if x['states'] else
                    f'''<section class="block"><h2>State law</h2>{state_soon('', x)}</section>''')
    base_faqs = test_faqs(x)
    body = f'''
<div class="wrap">
  <div class="page-head">
    {crumbs('', [(None, label)])}
    <h1>{e(h1)}</h1>
    <p class="lede">{e(intro)}</p>
  </div>
  <div class="quiz" data-quiz data-exam="{x['slug']}" data-lines="{e(','.join(lines))}" data-states="{','.join(x['states'])}"{pace_attr(x)} data-title="Build your {e(label.lower())} test"><p class="quiz-loading" role="status">Loading practice test... If it does not open, <a href="">reload this page</a>.</p><noscript><p class="note">Turn on JavaScript to take the practice test, or scroll down to study the questions.</p></noscript></div>
  <div class="ad-slot" data-ad="test-below"></div>
  {states_block}
  <section class="block">
    <h2>Study one topic at a time</h2>
    <p class="sub">Each topic page has every question with its answer, plus a quiz for just that section.</p>
    <div class="tlist">{tlinks}</div>
  </section>
  <section class="block narrow">
    <h2>About this practice test</h2>
    {faq_html(base_faqs)}
  </section>
</div>'''
    FILES[fname] = page(fname, title, desc, body, '', [crumb_schema([(fname, label)]), faq_schema(base_faqs)])

for x in EXAMS:
    test_page(x['page'], x, x['lines'], x['name'], f"{sentence(x['name'])} insurance practice test",
              ttl(f"Free {x['name']} Insurance Practice Test"),
              f"Free {x['name'].lower()} insurance license practice test with {plural(x['n'], 'exam-style question')} and explanations{', plus state law questions' if x['states'] else ''}. Practice mode, timed exams, and score by topic.",
              f"{plural(x['n'], 'exam-style question')} across every {x['name'].lower()} topic, each with an explanation." +
              (" Add your state's law questions to practice the way the real exam is built." if x['states'] else f" {x['name']} state law questions are coming soon."))
    for l, v in x['lp'].items():
        test_page(v['page'], x, [l], v['title'], f"{v['title'].lower().capitalize()} practice test",
                  ttl(f"Free {v['title']} Exam Practice Test"),
                  f"Free {v['title'].lower()} license practice test. {plural(v['n'], 'exam-style question')} with answers and explanations.",
                  f"{plural(v['n'], 'question')} built for the {l.lower()} portion of your producer exam, each with an explanation.")

# ---------------------------------------------------------------- topic pages
for t in TOPICS:
    fname = f"topics/{t['slug']}.html"
    p = '../'
    x = next(x for x in EXAMS if t['line'] in x['lines'])
    qs = [q for q in GEN if q['line'] == t['line'] and q['sec'] == t['sec']]
    same = [s for s in TOPICS if s['line'] == t['line']]
    nxt = same[(same.index(t) + 1) % len(same)]
    full, full_label = ((x['lp'][t['line']]['page'], t['line']) if t['line'] in x['lp'] else (x['page'], x['name']))
    blurb = TOPIC_BLURB.get(t['key'], f"Practice questions on {t['sec'].lower()} for the {t['line'].lower()} exam, each with an answer and explanation.")
    body = f'''
<div class="wrap">
  <div class="page-head">
    {crumbs(p, [('topics.html', 'Study topics'), (f"topics.html#{x['slug']}", x['name']), (None, t['sec'])])}
    <h1>{e(t['sec'])}</h1>
    <p class="lede">{e(blurb)}</p>
  </div>
  <div class="quiz" data-quiz data-exam="{x['slug']}" data-lines="{e(t['line'])}" data-sec="{e(t['sec'])}" data-title="Quiz yourself on {e(t['sec'].lower())}"><p class="quiz-loading" role="status">Loading practice test... If it does not open, <a href="">reload this page</a>.</p><noscript><p class="note">Turn on JavaScript to take the practice test, or scroll down to study the questions.</p></noscript></div>
  <div class="ad-slot" data-ad="topic-mid"></div>
  <section class="block narrow">
    <h2>Study questions and answers</h2>
    <p class="sub">Try each question first, then tap to check your answer.</p>
    <div class="study">{study_list(qs)}</div>
  </section>
  <section class="block">
    <div class="actions">
      <a class="btn" href="{p}topics/{nxt['slug']}.html">Next topic: {e(nxt['sec'])}</a>
      <a class="btn ghost" href="{p}{full}">Full {e(full_label.lower())} practice test</a>
    </div>
  </section>
</div>'''
    FILES[fname] = page(fname, ttl(f"{t['sec']} Practice Questions | {t['line']} Exam"),
        f"{t['n']} free {t['line'].lower()} insurance exam practice {noun(t['n'], 'question')} on {t['sec'].lower()}, with answers and explanations.",
        body, 'topics.html', [crumb_schema([('topics.html', 'Study topics'), (fname, t['sec'])])])

def exam_section(p, x):
    """One exam's part of the Study topics page: its topics, then its state law."""
    n_top = sum(t['line'] in x['lines'] for t in TOPICS)
    return f'''
  <section class="block exam-sec" id="{x['slug']}">
    <h2>{e(x['name'])}</h2>
    <p class="sub">{plural(x['n'], 'question')} across {plural(n_top, 'topic')}. Or take the <a href="{p}{x['page']}">full {e(x['name'].lower())} practice test</a>.</p>
    {topic_grid(p, x)}
    <div class="tgroup"><h3>{e(x['name'])} state law</h3>
    {'<p class="note">State law questions live on each state page, mixed with these general questions the way the real exam is built.</p>' if x['states'] else ''}
    {state_law(p, x)}</div>
  </section>'''

body = f'''
<div class="wrap">
  <div class="page-head">
    {crumbs('', [(None, 'Study topics')])}
    <h1>Study topics</h1>
    <p class="lede">Every section of {'each exam' if len(EXAMS) > 1 else 'the exam'}. Each topic has a short quiz plus every question with its answer and explanation.</p>
    {exam_jump(EXAMS)}
  </div>
  {''.join(exam_section('', x) for x in EXAMS)}
</div>'''
FILES['topics.html'] = page('topics.html', 'Insurance Exam Study Topics | Pass the License',
    'Study every topic on the insurance licensing exam, with free practice questions, answers, and explanations.',
    body, 'topics.html', [crumb_schema([('topics.html', 'Study topics')])])

# ---------------------------------------------------------------- state pages
def other_exams(p, s):
    """On a state page, one line for each other exam: that state's page for it, or a coming-soon note
    that points to the exam's general test until that state's questions are live."""
    out = ''
    for ox in EXAMS:
        if ox is s['exam']: continue
        twin = STATE_PAGE.get((ox['slug'], s['code']))
        if twin:
            msg = f'<a href="{p}{twin["page"]}">{e(s["name"])} {e(ox["name"].lower())} practice exam</a>'
        else:
            msg = (f'{e(s["name"])} {e(ox["name"].lower())} state law questions are coming soon. For now, use the '
                   f'<a href="{p}{ox["page"]}">general {e(ox["name"].lower())} practice test</a>.')
        out += f'<p class="xlink"><b>Studying for {e(ox["name"])}?</b> {msg}</p>'
    return out

for s in STATES:
    fname, p, x, nm = s['page'], '../', s['exam'], s['name']
    topics = []
    for q in s['qs']:
        if q['sec'] not in topics: topics.append(q['sec'])
    sections = ''
    for tp in topics:
        tq = [q for q in s['qs'] if q['sec'] == tp]
        sections += (f'<details class="sect"{" open" if not sections else ""}><summary><h3>{e(tp)}</h3><span>{plural(len(tq), "question")}</span></summary>'
                     f'<div class="study">{study_list(tq, show_source=True)}</div></details>')
    faqs = [
        (f"How much of the {nm} {x['name'].lower()} exam is state law?", state_law_share(x['slug'], s['code'], nm)),
        (f"What does the {nm} state law section cover?", f"Common areas include {x['state_areas']}. This page covers: {', '.join(topics)}."),
        ("Where do these state questions come from?", "Each state question is written from the state's statutes, regulations, or insurance department guidance, and the source is linked under the answer so you can read it yourself."),
        ("Do I still need the general questions?", f"Yes. Most of the exam is general {x['name'].lower()} knowledge. The full exam option here mixes {plural(x['n'], 'general question')} with the {nm} state law questions."),
    ]
    st = FACTS.get((x['slug'], s['code']))
    facts_block = ''
    if st and st['facts']:
        d = datetime.date.fromisoformat(st['verified'])
        rows = ''.join(f'<div><dt>{e(f["label"])}</dt><dd>{e(f["value"])}</dd></div>'
                       for f in st['facts'])
        src_items, seen_src = [], set()
        for f in st['facts']:
            if f.get('url') and f['url'] not in seen_src:
                seen_src.add(f['url'])
                src_items.append(f'<li><a href="{e(f["url"])}" target="_blank" rel="nofollow noopener">{e(f["source"])}</a></li>')
        sources = (f'<div class="sources"><h3>Sources</h3><ul>{"".join(src_items)}</ul></div>'
                   if src_items else '')
        dept = st.get('dept') or {}
        dept_link = (f'the <a href="{e(dept["url"])}" target="_blank" rel="noopener">{e(dept["name"])}</a>'
                     if dept.get('url') else f'the {e(nm)} insurance department')
        prov = next((f for f in st['facts'] if f.get('label') == 'Exam provider' and f.get('url')), None)
        link_items = []
        if dept.get('url') and dept.get('name'):
            link_items.append(f'<li><a href="{e(dept["url"])}" target="_blank" rel="noopener">{e(dept["name"])}</a> - official state insurance department</li>')
        if prov:
            link_items.append(f'<li><a href="{e(prov["url"])}" target="_blank" rel="nofollow noopener">{e(prov["source"])}</a> - exam provider information</li>')
        olinks = (f'<div class="olinks"><h3>Official links</h3><ul>{"".join(link_items)}</ul></div>'
                  if link_items else '')
        facts_block = f'''
  <section class="block narrow" id="licensing">
    <h2>Getting your {e(nm)} {e(x['name'].lower())} license</h2>
    <p class="sub">{e(st.get('summary', ''))}</p>
    <dl class="facts">{rows}</dl>
    {olinks}
    <p class="note">Checked against official sources on {d.strftime('%B')} {d.day}, {d.year}. Fees and rules change, so confirm with {dept_link} and your exam's candidate handbook before you register.</p>
    {sources}
  </section>'''
        faqs = [(f['q'], f['a'], f['source'], f['url']) for f in st['faqs']] + faqs
    body = f'''
<div class="wrap">
  <div class="page-head">
    {crumbs(p, [(f"states.html#{x['slug']}", 'States'), (None, nm)])}
    <h1>{e(nm)} {e(x['name'].lower())} practice exam</h1>
    <p class="lede">Free {e(x['name'].lower())} practice for the {e(nm)} producer exam: {plural(x['n'], 'general question')} plus {plural(s['n'], e(nm) + ' state law question')}, each with an explanation.</p>
  </div>
  <div class="quiz" data-quiz data-exam="{x['slug']}" data-lines="{e(','.join(x['lines']))}" data-state="{s['code']}"{pace_attr(x)}{(lambda ps: f' data-pass-pct="{ps[0]}" data-pass-src="{e(ps[1])}" data-pass-url="{e(ps[2])}" data-pass-lic="{e(x["name"].lower())}"' if ps else '')(PASS.get((x["slug"], s["code"])))} data-title="Build your {e(nm)} practice exam"><p class="quiz-loading" role="status">Loading practice test... If it does not open, <a href="">reload this page</a>.</p><noscript><p class="note">Turn on JavaScript to take the practice test, or scroll down to study the questions.</p></noscript></div>
  {other_exams(p, s)}
  <div class="ad-slot" data-ad="state-mid"></div>{facts_block}
  <section class="block narrow">
    <h2>{e(nm)} state law questions</h2>
    <p class="sub">Every {e(nm)} question with its answer, explanation, and the law it comes from.</p>
    <div class="callout">State laws change. Always confirm details with the {e(nm)} insurance department and your exam's content outline.</div>
    {sections}
  </section>
  <section class="block">
    <h2>Keep studying</h2>
    <p class="sub">The general topics make up most of the exam.</p>
    <div class="tlist">{''.join(f'<a href="{p}topics/{t["slug"]}.html">{e(t["sec"])}<span>{e(t["line"])}</span></a>' for t in TOPICS if t['line'] in x['lines'])}</div>
  </section>
  <section class="block narrow">
    <h2>{e(nm)} exam questions</h2>
    {faq_html(faqs)}
  </section>
</div>'''
    title = ttl(f"{nm} {x['name']} Practice Exam")
    desc = f"Free {nm} {x['name'].lower()} insurance practice exam. {plural(x['n'] + s['n'], 'question')} including {plural(s['n'], nm + ' state law question')} with explanations and sources."
    FILES[fname] = page(fname, title, desc, body, 'states.html',
                        [crumb_schema([('states.html', 'States'), (fname, nm)]), faq_schema(faqs)])

general_links_short = (f'<a href="{MAIN["page"]}">practice test</a>' if len(EXAMS) == 1 else
    'practice test for your exam (' + ' or '.join(f'<a href="{x["page"]}">{e(x["name"])}</a>' for x in EXAMS) + ')')
# "More states are being added" names only the exams still filling in; the "Don't see your state?"
# box shows only while some jurisdiction has no state law page for any exam.
states_adding = (' ' + _and([x['name'] for x in INCOMPLETE]) + ' state law questions are being added.') if INCOMPLETE else ''
not_listed = ('' if ALL_LISTED else f'''<section class="block narrow prose">
    <h2>Don't see your state?</h2>
    <p>Use the general {general_links_short} for now. It covers the concepts on every state's exam. Want your state added sooner? Email <a href="mailto:{CONTACT}?subject=State%20request">{CONTACT}</a>.</p>
  </section>''')
body = f'''
<div class="wrap">
  <div class="page-head">
    {crumbs('', [(None, 'States')])}
    <h1>State practice exams</h1>
    <p class="lede">Each state page mixes general exam questions with that state's insurance laws, about the same mix as the real test.{states_adding}</p>
    {exam_jump(EXAMS)}
  </div>
  {''.join(f'<section class="block exam-sec" id="{x["slug"]}"><h2>{e(x["name"])}</h2>' +
           (f'<p class="sub">{"All 50 states plus DC." if complete(x) else str(len(x["states"])) + " states so far."}</p>{state_grid("", x)}' if x['states'] else state_soon('', x)) +
           '</section>' for x in EXAMS)}
  {not_listed}
</div>'''
FILES['states.html'] = page('states.html', 'State Insurance Exam Practice Tests | Pass the License',
    'Free state-specific insurance licensing practice exams with state law questions, explanations, and sources.',
    body, 'states.html', [crumb_schema([('states.html', 'States')])])

# ---------------------------------------------------------------- exams
body = f'''
<div class="wrap">
  <div class="page-head">
    {crumbs('', [(None, 'All exams')])}
    <h1>Licensing exams</h1>
    <p class="lede">Free practice tests for insurance and securities licensing exams. More are on the way.</p>
  </div>
  <section class="block">{exam_cards('')}</section>
  <section class="block narrow prose">
    <h2>Want your exam next?</h2>
    <p>Tell us which exam you are studying for and we will move it up the list. Email <a href="mailto:{CONTACT}?subject=Exam%20request">{CONTACT}</a>.</p>
  </section>
</div>'''
FILES['exams.html'] = page('exams.html', 'Insurance and Securities Licensing Exam Practice Tests | Pass the License',
    'Free practice tests for insurance and securities licensing exams, with more exams coming soon.',
    body, '', [crumb_schema([('exams.html', 'All exams')])])

# ---------------------------------------------------------------- about / contact
body = f'''
<div class="wrap narrow">
  <div class="page-head">
    {crumbs('', [(None, 'About')])}
    <span class="about-logo theme-logo"><img class="for-light" src="assets/logo-light.svg" alt="Pass the License, by Blackwater Digital Solutions" width="331" height="60"><img class="for-dark" src="assets/logo-dark.svg" alt="Pass the License, by Blackwater Digital Solutions" width="331" height="60"></span>
    <h1>About Pass the License</h1>
  </div>
  <div class="prose">
    <p>Pass the License is a free place to study for insurance and securities licensing exams. Prep courses can cost hundreds of dollars, and a lot of free practice material online is thin, outdated, or missing explanations. We wanted something better that anyone can use. Every practice test here is free, works on a phone or a computer, and shows the explanation as soon as you answer, while the question is still fresh in your mind. There is nothing to install and no account to create, so you can get a few questions in whenever you have a spare ten minutes.</p>
    <h2>Built by someone who took the exams</h2>
    <p>Pass the License was started by a licensed financial professional who holds life, health, property, casualty, and securities licenses, and who remembers what it felt like to sit for these tests. Every question has an explanation, because knowing why an answer is right is what gets you through the real test. State law questions link to the statute, regulation, or insurance department page they come from, so you can check anything against the official source. The question banks are organized the way the real exams are: a general section that works in every state, plus state law questions matched to your state.</p>
    <h2>How the site stays free</h2>
    <p>Pass the License is supported by advertising. There are no accounts, paywalls, or upsells for the practice tests, and there is no paid tier waiting behind the free questions. The ads pay for hosting and for the work of writing and checking new questions, so the tests can stay free for everyone studying.</p>
    <h2>Found a mistake?</h2>
    <p>If an answer looks wrong or a question is unclear, use the report link under the explanation or email <a href="mailto:{CONTACT}">{CONTACT}</a>. Reports go straight to the top of the review list. Licensing rules change, and a question that was right last year can drift out of date, so every report gets checked against the current statute or regulator page.</p>
    <h2>Who runs the site</h2>
    <p>Pass the License is built and operated by <strong>Blackwater Digital Solutions</strong>, a small digital products company based in West Virginia. Blackwater Digital Solutions builds practical study tools and reference material and publishes them online, with Pass the License as its home for licensing exam prep. The site stays independent: no exam provider, insurer, or test prep company has a hand in the questions, the answers, or what gets published.</p>
    <div class="brand-card">{bw_credit('', big=True)}</div>
    <p>Questions about the company or this site: <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>
  </div>
</div>'''
FILES['about.html'] = page('about.html', 'About | Pass the License',
    'Pass the License offers free insurance licensing exam practice tests and state law questions.',
    body, 'about.html', [crumb_schema([('about.html', 'About')])])

body = f'''
<div class="wrap narrow">
  <div class="page-head">
    {crumbs('', [(None, 'Contact')])}
    <h1>Contact</h1>
    <p class="lede">Questions, corrections, or an exam or state you want us to add next.</p>
  </div>
  <div class="card prose">
    <p><strong>Email:</strong> <a href="mailto:{CONTACT}">{CONTACT}</a></p>
    <p class="muted" style="margin:0">Reporting a question? Include the question ID shown in the report link so we can find it fast.</p>
  </div>
</div>'''
FILES['contact.html'] = page('contact.html', 'Contact | Pass the License', 'Contact Pass the License with questions, corrections, or exam requests.',
    body, '', [crumb_schema([('contact.html', 'Contact')])])

# ---------------------------------------------------------------- legal
upd = f"{TODAY.strftime('%B')} {TODAY.day}, {TODAY.year}"
def legal(fname, label, title, desc, inner):
    body = f'''
<div class="wrap narrow">
  <div class="page-head">
    {crumbs('', [(None, label)])}
    <h1>{e(label)}</h1>
    <p class="muted">Last updated {LEGAL_UPDATED.get(fname, upd)}</p>
  </div>
  <div class="prose">{inner}</div>
</div>'''
    FILES[fname] = page(fname, title, desc, body, '', [crumb_schema([(fname, label)])])

legal('disclaimer.html', 'Disclaimer', 'Disclaimer | Pass the License', 'Pass the License is a study aid only and is not affiliated with any testing provider or regulator.', f'''
    <h2>Study aid only</h2>
    <p>Pass the License (passthelicense.com, the "Site") is an independent study aid for people preparing for insurance and securities licensing exams. It provides original practice questions, explanations, and study organization tools. It is not a school, a course provider, or a licensing authority.</p>
    <h2>Not a pre-licensing course</h2>
    <p>Using this Site does not satisfy any state pre-licensing education requirement, continuing education requirement, or any other regulatory training obligation. If your state requires pre-licensing education from an approved provider, you must complete it separately through a provider approved by your state's insurance department or regulator.</p>
    <h2>Not affiliated</h2>
    <p>Pass the License is operated by Blackwater Digital Solutions and is not affiliated with, endorsed by, or sponsored by Pearson VUE, PSI Services, Prometric, FINRA, the NAIC, any state insurance department or securities regulator, or any insurance company or brokerage. All trademarks, service marks, and exam names belong to their respective owners and are used here only to describe the exams our study material covers.</p>
    <h2>Original questions</h2>
    <p>Every practice question on this Site is original and written by our team. None are taken from any real licensing exam. Real exam questions are confidential and proprietary to the testing providers. Our questions are written to cover the same concepts found in published exam content outlines, but the wording, format, difficulty, and emphasis of the real exam will differ.</p>
    <h2>No guarantee of passing</h2>
    <p>We do not guarantee that you will pass any exam, and we make no promise about any specific score or outcome. Practice scores on this Site do not predict your score on the real test. Your results depend on your own preparation, study habits, and familiarity with the official materials for your exam.</p>
    <h2>Accuracy and state law</h2>
    <p>We work to keep the content accurate and current, but insurance laws, regulations, and exam content outlines change frequently and vary by state. State law questions on this Site cite their sources so you can verify them. Always confirm important details with your state's insurance department, the official candidate handbook for your exam, and your pre-licensing education provider before relying on them.</p>
    <h2>Not professional advice</h2>
    <p>Nothing on this Site is legal, tax, financial, investment, or insurance advice, and nothing here creates an advisor-client or agent-client relationship. If you need advice about licensing requirements, compliance, or your specific situation, consult a qualified professional or your state regulator.</p>
    <h2>Third-party links and advertising</h2>
    <p>The Site may link to third-party websites and display third-party advertisements. We do not control and are not responsible for the content, accuracy, or practices of third-party sites or advertisers.</p>
    <p>Questions about this disclaimer: <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>''')

legal('privacy.html', 'Privacy policy', 'Privacy Policy | Pass the License', 'How Pass the License handles information, cookies, and advertising.', f'''
    <p>This Privacy Policy explains what information passthelicense.com (the "Site") collects, how it is used, and the choices you have. The Site is operated by Blackwater Digital Solutions ("we," "us," or "our"). By using the Site, you agree to this policy.</p>
    <h2>Information we collect</h2>
    <h3>No account required</h3>
    <p>You do not need an account to use the Site, and we do not ask for your name, email address, or other personal details to take a practice test. Your quiz answers are processed in your browser and are not sent to us.</p>
    <h3>On-device storage</h3>
    <p>To help you study, the Site saves a few things in your browser's local storage on your own device: the question numbers of questions you missed, so you can review them later; a test you have not finished, including your answers and the time used, so you can resume it; whether you have already rated a test, so we do not ask again; and your recent exam attempts (date, exam, license lines, state and content mix, actual question count, score, and whether the test was timed, including its time limit), so you can track your readiness. This data never leaves your device and is never sent to us. You can clear missed questions with the Clear button, a saved test with the Discard button, and your exam history with the Clear history link on any practice test, or clear all of it by clearing this site's data in your browser settings. A saved test is removed when you finish it and expires after 30 days.</p>
    <h3>Email correspondence</h3>
    <p>If you email us, we receive your email address and whatever you include in the message. We use it only to read and reply to your message. Emailing us does not add you to any mailing list.</p>
    <h3>Email list</h3>
    <p>If you join our email list through the signup form, we collect the email address you enter, the page you signed up from, and the date of signup. We store this in our own database hosted by our hosting provider (Cloudflare, Inc.) and use it only to send you the emails you signed up for, such as announcements about new exams or states. Our list emails are delivered through Buttondown, our email service provider, which processes your email address to deliver them. We do not sell, rent, or share your email address with any other party. You can unsubscribe at any time using the link in any email, or by emailing us.</p>
    <h3>Feedback, ratings, and question reports</h3>
    <p>If you rate a practice test or report a question, we receive your rating or report, any note you type, the question ID for a report, your score for test feedback, the page you were on, and the date. We do not ask for your name or email address with these forms, and we use the information to improve the Site. Question reports are stored in the same feedback database.</p>
    <h3>Spam prevention</h3>
    <p>To block spam and abuse on the signup and feedback forms, we keep a scrambled, one-way cryptographic hash of your IP address for up to 24 hours. We never store your actual IP address for this purpose, and the hash cannot be reversed to reveal it.</p>
    <h2>How we use information</h2>
    <p>We use the limited information we collect to operate and maintain the Site, respond to your messages, send the emails you signed up for, improve our study material, and protect the Site from spam and abuse. We do not sell your personal information, and we do not share it with third parties except the service providers described in this policy (hosting, email delivery, analytics, and advertising), who may only use it to provide their services to us.</p>
    <h2>Cookies and similar technologies</h2>
    <p>The Site and its third-party partners use cookies and similar technologies. Cookies are small text files stored on your device. We use them for basic site operation, and Google Analytics and our advertising partners use them as described below. You can block or delete cookies in your browser settings; doing so may affect how some parts of the Site work.</p>
    <h2>Advertising</h2>
    <p>The Site displays advertisements served by third parties, including Google. Third-party vendors, including Google, use cookies to serve ads based on your prior visits to this Site or other websites. Google's use of advertising cookies, including the DoubleClick cookie, enables it and its partners to serve ads to you based on your visits to this Site and other sites on the internet.</p>
    <p>You may opt out of personalized advertising by visiting <a href="https://adssettings.google.com" rel="nofollow">Google Ads Settings</a>. You may also opt out of some third-party vendors' use of cookies for personalized advertising at <a href="https://www.aboutads.info/choices/" rel="nofollow">www.aboutads.info/choices</a>. If you are in the European Economic Area or the United Kingdom, you will be asked for consent before personalized ads and related cookies are used.</p>
    <h2>Analytics and hosting</h2>
    <h3>Cloudflare hosting and Web Analytics</h3>
    <p>The Site is hosted by Cloudflare, Inc., which may process technical data such as your IP address to deliver the Site and protect it from abuse. We also use Cloudflare Web Analytics to measure page visits and site performance. Cloudflare Web Analytics does not use cookies. The Site's fonts are served from our own host, not from a third-party font service.</p>
    <h3>Google Analytics (GA4)</h3>
    <p>We also use Google Analytics 4 (GA4), provided by Google, to understand how visitors use the Site and measure which guides and pages perform well. GA4 collects usage and page data, such as pages visited, referring sites, and interactions with the Site, along with device and browser information. It uses cookies to distinguish visitors and visits, and this information is sent to Google for analytics processing.</p>
    <p>You can opt out of Google Analytics by installing the <a href="https://tools.google.com/dlpage/gaoptout" rel="nofollow">Google Analytics opt-out browser add-on</a> in a supported browser. You can also block or delete cookies in your browser settings to limit cookie-based measurement. The add-on applies to Google Analytics; it does not stop Cloudflare Web Analytics or other services described in this policy. For more about Google's handling of data, see <a href="https://policies.google.com/technologies/partner-sites" rel="nofollow">how Google uses information from sites that use its services</a>.</p>
    <h2>Data retention</h2>
    <p>We keep email list addresses until you unsubscribe. We keep correspondence for as long as needed to handle your request. Spam-prevention hashes are deleted after 24 hours. On-device storage stays on your device until you clear it.</p>
    <h2>Data security</h2>
    <p>We use reasonable administrative and technical measures to protect the information we hold. No method of transmission or storage is completely secure, and we cannot guarantee absolute security.</p>
    <h2>Children's privacy</h2>
    <p>The Site is intended for adults preparing for professional licensing exams. We do not knowingly collect personal information from children under 13. If you believe a child has provided us personal information, contact us and we will delete it.</p>
    <h2>Your privacy rights</h2>
    <p>Depending on where you live, you may have the right to request access to, correction of, or deletion of personal information we hold about you, and to opt out of certain uses. To make a request, email <a href="mailto:{CONTACT}">{CONTACT}</a>. We will respond as required by applicable law.</p>
    <h2>International visitors</h2>
    <p>The Site is operated in the United States. If you visit from outside the United States, your information will be processed in the United States, where data protection laws may differ from those in your country.</p>
    <h2>Changes to this policy</h2>
    <p>We may update this policy from time to time. The "Last updated" date at the top of this page shows when it last changed. Continued use of the Site after changes means you accept the updated policy.</p>
    <p>Questions about this policy: <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>''')

legal('terms.html', 'Terms of use', 'Terms of Use | Pass the License', 'Terms of use for Pass the License.', f'''
    <p>These Terms of Use ("Terms") govern your use of passthelicense.com (the "Site"). The Site is operated by Blackwater Digital Solutions ("we," "us," or "our"). By accessing or using the Site, you agree to these Terms and to our <a href="disclaimer.html">Disclaimer</a> and <a href="privacy.html">Privacy Policy</a>. If you do not agree, do not use the Site.</p>
    <h2>Personal, non-commercial use</h2>
    <p>We grant you a limited, non-exclusive, non-transferable license to access the Site and use its questions, explanations, and pages for your own personal study. You may not use the Site for any commercial purpose without our prior written permission.</p>
    <h2>Intellectual property</h2>
    <p>The questions, explanations, text, design, graphics, logos, and arrangement of the Site are owned by Blackwater Digital Solutions and are protected by copyright and other intellectual property laws. You may not copy, reproduce, republish, scrape, frame, mirror, distribute, or sell any part of the Site without our prior written permission, except for the limited personal use described above. All trademarks and service marks on the Site belong to their respective owners.</p>
    <h2>Prohibited conduct</h2>
    <p>You agree not to: (a) use automated tools, bots, or scrapers to access or copy the Site; (b) attempt to gain unauthorized access to the Site or its systems; (c) interfere with the operation of the Site or any other user's use of it; (d) submit false, misleading, or abusive content through our forms; (e) use the Site in violation of any applicable law or regulation; or (f) misrepresent your affiliation with us.</p>
    <h2>Feedback</h2>
    <p>If you send us feedback, ratings, or suggestions, you grant us the right to use them to improve the Site without any obligation or compensation to you.</p>
    <h2>Third-party content, links, and advertising</h2>
    <p>The Site may contain links to third-party websites and display advertisements from third parties. We do not control, endorse, or assume responsibility for third-party content, sites, products, or services. Your dealings with advertisers or third parties are solely between you and them.</p>
    <h2>No warranty</h2>
    <p>The Site is provided "as is" and "as available," without warranties of any kind, whether express or implied, including warranties of accuracy, completeness, reliability, merchantability, fitness for a particular purpose, or non-infringement. We do not warrant that the Site will be uninterrupted, error-free, or free of harmful components, or that any exam outcome will result from using it.</p>
    <h2>Limitation of liability</h2>
    <p>To the fullest extent permitted by applicable law, Blackwater Digital Solutions and its owners, operators, and contributors will not be liable for any indirect, incidental, special, consequential, or punitive damages, or for any loss of profits, data, or goodwill, arising from or related to your use of or inability to use the Site, even if advised of the possibility of such damages. To the fullest extent permitted by applicable law, our total liability for any claim arising from the Site will not exceed the amount you paid us to use it.</p>
    <h2>Indemnification</h2>
    <p>You agree to indemnify and hold harmless Blackwater Digital Solutions and its owners and operators from any claims, damages, losses, and expenses (including reasonable attorneys' fees) arising from your violation of these Terms or your misuse of the Site.</p>
    <h2>Termination</h2>
    <p>We may suspend or terminate your access to the Site at any time, for any reason, without notice. The provisions on intellectual property, warranty, liability, and indemnification survive termination.</p>
    <h2>Governing law</h2>
    <p>These Terms are governed by the laws of the State of West Virginia, without regard to its conflict-of-law principles. Any dispute arising from these Terms or the Site will be resolved in the state or federal courts located in West Virginia, and you consent to their jurisdiction.</p>
    <h2>Changes to these terms</h2>
    <p>We may update these Terms from time to time. The "Last updated" date at the top of this page shows when they last changed. Your continued use of the Site after changes means you accept the updated Terms.</p>
    <h2>Severability</h2>
    <p>If any provision of these Terms is found unenforceable, the remaining provisions continue in full force.</p>
    <p>Questions about these Terms: <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>''')

# ---------------------------------------------------------------- 404
body = f'''
<div class="wrap narrow notfound">
  <img class="nf-mark" src="/assets/logo-mark.svg" alt="" width="88" height="88">
  <h1>That page is not on the exam</h1>
  <p class="lede">The link may be old or mistyped. Try one of these instead.</p>
  <div class="actions"><a class="btn" href="{MAIN['page'] if len(EXAMS) == 1 else 'exams.html'}">Take a practice test</a><a class="btn ghost" href="states.html">Find your state</a></div>
</div>'''
FILES['404.html'] = page('404.html', 'Page not found | Pass the License', 'Page not found.', body, '', None, noindex=True)

# ---------------------------------------------------------------- clean links
# Cloudflare Pages serves /states for states.html, and the sitemap and canonical tags use those clean URLs.
# Rewrite every internal link to a root-relative clean URL so no click goes through a redirect.
def clean_links(path, doc):
    base = posixpath.dirname(path)
    def fix(m):
        attr, target, frag = m.group(1), m.group(2), m.group(3) or ''
        full = posixpath.normpath(posixpath.join(base, target))
        url = '/' if full == 'index' else '/' + full
        return f'{attr}="{url}{frag}"'
    doc = re.sub(r'(href|value|data-next)="(?!/|https?:|mailto:|#)([^"#]+)\.html(#[^"]*)?"', fix, doc)
    def asset(m):
        return f'{m.group(1)}="/' + posixpath.normpath(posixpath.join(base, m.group(2))) + '"'
    return re.sub(r'(href|src|srcset)="(?!/|https?:|mailto:|#|data:)([^"]*assets/[^"]+)"', asset, doc)
FILES = {f: clean_links(f, c) for f, c in FILES.items()}

# ---------------------------------------------------------------- write
if os.path.exists(DIST): shutil.rmtree(DIST)
for d in ('assets', 'topics', 'states'): os.makedirs(os.path.join(DIST, d))
for f, c in FILES.items():
    if any(ord(ch) > 127 for ch in c):
        bad = sorted({ch for ch in c if ord(ch) > 127})
        raise SystemExit(f'Non-ASCII characters in {f}: {bad}')
    open(os.path.join(DIST, f), 'w', encoding='ascii').write(c)
shutil.copy(os.path.join(SRC, 'site.css'), os.path.join(DIST, 'assets', 'site.css'))
shutil.copy(os.path.join(SRC, 'quiz.js'), os.path.join(DIST, 'assets', 'quiz.js'))
shutil.copy(os.path.join(SRC, 'theme.js'), os.path.join(DIST, 'assets', 'theme.js'))
os.makedirs(os.path.join(DIST, 'assets', 'fonts'))
for f in FONT_FILES:
    shutil.copy(os.path.join(SRC, 'fonts', f), os.path.join(DIST, 'assets', 'fonts', f))
for f in IMG_FILES:
    dest = os.path.join(DIST, 'assets', f) if f == 'og-image.png' else os.path.join(DIST, f)
    shutil.copy(os.path.join(SRC, 'img', f), dest)
for f in BRAND_FILES:
    shutil.copy(os.path.join(SRC, 'img', f), os.path.join(DIST, 'assets', f))
# web app manifest: name and icons for "Add to Home Screen" on phones
open(os.path.join(DIST, 'site.webmanifest'), 'w').write(json.dumps({
    'name': 'Pass the License', 'short_name': 'Pass the License', 'start_url': '/', 'display': 'browser',
    'background_color': '#ffffff', 'theme_color': '#1d2b6b',
    'icons': [{'src': '/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
              {'src': '/icon-512.png', 'sizes': '512x512', 'type': 'image/png'}]}, indent=2) + '\n')
for lg in (BW_LOGO, BW_LOGO_DARK):
    if os.path.exists(os.path.join(SRC, lg)):
        shutil.copy(os.path.join(SRC, lg), os.path.join(DIST, 'assets', lg))
states_js = {c: STATE_NAMES.get(c, c) for c in sorted({q['st'] for q in STATEQ})}
topic_urls = {f"{t['line']} / {t['sec']}": f"/topics/{t['slug']}" for t in TOPICS}
def _qfile(name, qs):
    open(os.path.join(DIST, 'assets', name), 'w', encoding='ascii').write(
        'window.QUESTIONS=(window.QUESTIONS||[]).concat(' +
        json.dumps(qs, ensure_ascii=True, separators=(',', ':')) + ');\n')
open(os.path.join(DIST, 'assets', 'q-meta.js'), 'w', encoding='ascii').write(
    'window.STATES=' + json.dumps(states_js, ensure_ascii=True) + ';\n' +
    'window.TOPIC_URLS=' + json.dumps(topic_urls, ensure_ascii=True, separators=(',', ':')) + ';\n')
for _xd in EXAM_DEFS:
    _qfile(f"q-{_xd['slug']}.js", [q for q in GEN if q['line'] in _xd['lines']])
_sq_by_state = {}
for q in STATEQ:
    _sq_by_state.setdefault(q['st'], []).append(q)
for _code in sorted(_sq_by_state):
    _qfile(f'q-state-{_code}.js', _sq_by_state[_code])
# Small, non-personal index loaded on the homepage only when a saved attempt exists.
# It lets the continuation shortcut reject removed questions without loading question banks.
resume_routes = {}
def _resume_route(path, exam, label, state=''):
    for url in ('/' + path, '/' + path.removesuffix('.html')):
        resume_routes[url] = [exam, label, state]
for x in EXAMS:
    _resume_route(x['page'], x['slug'], x['name'] + ' general test')
    for line, lp in x['lp'].items():
        _resume_route(lp['page'], x['slug'], lp['title'] + ' test')
    for s in STATES:
        if s['exam'] is x:
            _resume_route(s['page'], x['slug'], s['name'] + ' ' + x['name'] + ' practice exam', s['code'])
    for t in TOPICS:
        if t['line'] in x['lines']:
            _resume_route('topics/' + t['slug'] + '.html', x['slug'], t['line'] + ' / ' + t['sec'])
resume_ids = {q['id']: [q['x'] if q.get('st') else next(x['slug'] for x in EXAMS if q['line'] in x['lines']), len(q['c']), q.get('st', '')]
              for q in GEN + STATEQ}
open(os.path.join(DIST, 'assets', 'q-resume-index.js'), 'w', encoding='ascii').write(
    'window.PTL_RESUME_INDEX=' + json.dumps({'routes': resume_routes, 'ids': resume_ids, 'states': states_js},
                                             ensure_ascii=True, separators=(',', ':')) + ';\n')
urls = [u for u in FILES if u != '404.html']
# Issue #280: lastmod comes from the git history of each page's own inputs, so unchanged pages keep a
# stable date. With no usable history (shallow clone, no git) lastmod is left out; see site/lastmod.py.
LM = lastmod.LastMod(ROOT, DATA)
def page_lastmod(u):
    if not LM.ok: return None
    gen_ids = lambda lines: [q['id'] for q in GEN if q['line'] in lines]
    for t in TOPICS:
        if u == f"topics/{t['slug']}.html":
            return LM.newest([q['id'] for q in GEN if (q['line'], q['sec']) == t['key']])
    for x in EXAMS:
        scope = {x['page']: x['lines'], **{lp['page']: [l] for l, lp in x['lp'].items()}}
        if u in scope:
            return LM.newest(gen_ids(scope[u]) + [q['id'] for q in STATEQ if q['x'] == x['slug']])
    for s in STATES:
        if u == s['page']:
            return LM.newest(gen_ids(s['exam']['lines']) + [q['id'] for q in s['qs']], [(s['exam']['slug'], s['code'])])
    if u in ('index.html', 'exams.html', 'states.html', 'topics.html'): return LM.all_inputs()
    return LM.newest()  # about, contact, legal: templates only
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
for u in urls:
    lm = page_lastmod(u)
    sm += f'  <url><loc>{SITE}/{"" if u == "index.html" else u[:-5]}</loc>{f"<lastmod>{lm.isoformat()}</lastmod>" if lm else ""}</url>\n'
open(os.path.join(DIST, 'sitemap.xml'), 'w').write(sm + '</urlset>\n')
open(os.path.join(DIST, '_routes.json'), 'w').write('{"version": 1, "include": ["/api/*"], "exclude": []}\n')
open(os.path.join(DIST, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
open(os.path.join(DIST, 'ads.txt'), 'w').write(f'google.com, {ADSENSE_CLIENT.replace("ca-", "")}, DIRECT, f08c47fec0942fa0\n')
# CSP: Google's published lists for AdSense and GA4 (issue #277). Everything not listed stays blocked.
CSP_DIRECTIVES = [
    ("default-src", "'self'"),
    ("script-src", "'self' 'unsafe-inline' https://pagead2.googlesyndication.com https://partner.googleadservices.com "
                   "https://tpc.googlesyndication.com https://adservice.google.com https://www.google.com "
                   "https://*.adtrafficquality.google https://www.googletagmanager.com"),
    ("style-src", "'self' 'unsafe-inline'"),
    ("img-src", "'self' data: https:"),
    ("font-src", "'self'"),
    ("connect-src", "'self' https://api.buttondown.com https://www.google-analytics.com "
                    "https://*.google-analytics.com https://analytics.google.com https://*.analytics.google.com "
                    "https://stats.g.doubleclick.net https://*.g.doubleclick.net https://www.googletagmanager.com "
                    "https://pagead2.googlesyndication.com https://*.adtrafficquality.google https://www.google.com"),
    ("frame-src", "https://googleads.g.doubleclick.net https://tpc.googlesyndication.com "
                  "https://*.adtrafficquality.google https://www.google.com https://www.googletagmanager.com"),
    ("base-uri", "'self'"),
    ("object-src", "'none'"),
    ("frame-ancestors", "'none'"),
]
headers_content = (
    "/*\n"
    "  X-Content-Type-Options: nosniff\n"
    "  X-Frame-Options: DENY\n"
    "  Referrer-Policy: strict-origin-when-cross-origin\n"
    "  Permissions-Policy: geolocation=(), microphone=(), camera=()\n"
    "  Cross-Origin-Opener-Policy: same-origin\n"
    "  Content-Security-Policy: " + "; ".join(f"{k} {v}" for k, v in CSP_DIRECTIVES) + ";\n"
)
open(os.path.join(DIST, '_headers'), 'w').write(headers_content)

print(f'Built {len(FILES)} pages')
line_counts = ', '.join(f"{l} {sum(q['line'] == l for q in GEN)}" for l in LINES)
print(f'State applicability reviewed: {sum(bool(q["lines"]) for q in STATEQ)}/{len(STATEQ)}; unclassified state questions are combined-exam only')
print(f'General questions: {N_GEN} ({line_counts})')
print(f'Sitemap lastmod: ' + ('per page from git history' if LM.ok else f'left out ({LM.reason})'))
print(f'State questions live: {N_STATE} across {len(states_js)} states; hidden as unverified: {HIDDEN}')
print(f'Skipped files: {SKIPPED or "none"}')
print(f'State licensing facts: {len(FACTS)} states; hidden as unverified: {HIDDEN_FACTS or "none"}')
