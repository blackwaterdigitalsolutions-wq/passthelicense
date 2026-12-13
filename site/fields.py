"""Field and exam registry (issue #1131, redesign #1123).

content/fields.json lists the site's fields (Insurance, Securities, Real Estate, and later ones such as
Transportation or Aviation) in the order they show, and the exams that run on the shared exam engine.

A field:
    slug, name        e.g. "insurance", "Insurance"
    icon              one of ICONS (drawn by the site, no image files)
    credential        author.json credential key for this field's bylines, or null for name only (#1130)
    note              one short line for the field card, e.g. "All 50 states plus DC"
    title             optional heading for the field page, e.g. "Transportation practice tests" for a field whose
                      tests are not license exams (#1204). Default: "<name> license practice exams".
    legacy            for the three fields that still run on their own code until they move onto the shared
                      exam page (#1138-#1140): "insurance", "securities" or "real-estate". Leave it out
                      for a new field: its exams come from "exams" below.

An exam on the shared engine (a config entry plus question banks, no new template):
    slug, field, name, desc
    kind              "national" (field -> exam) or "state-run" (field -> exam -> state)
    prefix            question ID prefix, e.g. "CDL" for CDL-001
    bank              general bank CSV in site/data/ (ID, Section, Question, Choice A-D, Answer,
                      Explanation, Source, Source URL, Source Type)
    state_bank        state-run only: state bank CSV (ID, State, Topic, Question, Choice A-D, Answer,
                      Explanation, Source, Source URL, Source Type); IDs look like <prefix>-<ST>-001
    sections          optional {code: {name, count}}: the general bank's Section codes and how many scored
                      questions each has on the real exam. Without sections the general bank is one section,
                      GEN, with every general question.
    facts             {questions, minutes, passing_score, vendor}; questions is the scored total. State-run
                      exams also give state_questions, the scored state portion. Section counts plus
                      state_questions must add up to questions.
    source_url        official page the facts come from (https)
    live              false until the exam launches; a hidden exam is built noindex and unlinked
    state_facts       optional, state-run only (driver permit, setup #1163): a content/*.json file with one entry
                      per state ({"states": {code: {questions, passing, passing_pct, time_limit, agency,
                      official_page, ...}}}). Each state then has its own exam: its page shows that state's
                      facts, and a full practice exam uses the state's question count and passing score, with
                      national_share percent of the questions from the general bank (the rest from the
                      state's own bank). A state with no verified count falls back to the facts above.
    national_share    with state_facts: whole percent of a state's full exam drawn from the general bank
    bank_section      optional, national only (CDL, setup #1348): one Section code of a bank shared by several
                      exams. The exam draws only that Section's rows, and its sections must be exactly that one
                      code. Exams that share a prefix must all share one bank, each with its own bank_section;
                      a row whose Section belongs to no exam in the group stops the build.

An exam on the NGN item engine (NCLEX setup #1563): add "engine": "ngn". Its items are nested JSON, not CSV rows:
    prefix            the exam code inside the bank, "RN" or "PN" (item IDs RN-0001, RN-CS-001-1, ...)
    bank, cases       NCLEX_Items.json and NCLEX_Cases.json in site/data/ (schema: ngn_items.py); the whole bank
                      is checked, and only published items (and published case studies whose six items are all
                      published) are loaded, as x['ngn'] = {'items': [...], 'cases': [...]}; x['qs'] stays empty
    sections          exactly the exam's client need categories (ngn_items.CLIENT_NEEDS), each with its scored
                      count on the minimum-length exam; the counts add up to facts.content_items
    facts             questions (minimum length), max_questions, minutes, passing_score, vendor, and
                      content_items + 6 * case_studies + pretest = questions
    live              true only once the published bank fills the minimum-length form (each section's count of
                      standalone items, the pretest items on top, and the case studies); exam page #1604

A family (optional top-level "families" list, CDL setup #1348) groups national exams that one state licenses
together, such as the eight CDL knowledge tests:
    slug, field, name family name, e.g. "Commercial Driver's License (CDL)"; short (optional) for crumbs, e.g. "CDL"
    exams             the member exam slugs, all in this field; an exam belongs to at most one family
    state_facts       content/*_exams.json with one entry per state plus DC; each entry needs agency,
                      official_page (https) and sources (https links). Other keys are free text or null.
    live              false until launch; pages built from a family come in the site section (#1364)
Each field carries its families as f['families'], each with 'state_facts' loaded as {code: facts}.

Flashcards (#1204): an exam's deck is <prefix>_Cards.csv in site/data/ (one Line for every card, Topic one of the
exam's section names) plus <prefix>_State_Cards.csv for state decks. The deck, its glossary and its cheat sheets
go live with the exam's `live` flag; before that they are built as hidden previews, like the exam pages.

Everything is validated here so a bad entry stops the build with a plain message.
"""
import csv
import json
import os
import re

import ngn_items

ICONS = ('shield', 'chart', 'house', 'truck', 'plane', 'calculator', 'briefcase', 'scale', 'cross')
KINDS = ('national', 'state-run')
LEGACY = ('insurance', 'securities', 'real-estate')
SLUG = re.compile(r'[a-z0-9]+(-[a-z0-9]+)*$')
PREFIX = re.compile(r'[A-Z][A-Z0-9]{1,5}$')
SOURCE_TYPES = ('Statute', 'Regulation', 'Official guidance')
STATES = ('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY '
          'NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY').split()


class RegistryError(SystemExit):
    pass


def _fail(msg):
    raise RegistryError(f'fields.json: {msg}')


def _rows(path):
    with open(path, newline='', encoding='utf-8-sig') as fh:
        for raw in csv.DictReader(fh):
            yield {k: (v or '').strip() for k, v in raw.items() if k}


# Question images (#1164): plain lower-case file names in site/src/q-img/, served from /assets/q-img/.
IMAGE_NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\.(?:svg|png|webp)')
IMAGE_MAX_BYTES = 100 * 1024


def image_dir(data_dir):
    return os.path.join(os.path.dirname(os.path.abspath(data_dir)), 'src', 'q-img')


def _image(row, path):
    """(file, alt) for a question's optional image, or None. A bad name, missing alt text, a missing file or
    an oversized file stops the build: a broken image would show as a hole in the middle of a question."""
    img, alt = row.get('Image', ''), row.get('Image Alt', '')
    if not img and not alt:
        return None
    qid = row.get('ID') or '(no ID)'
    if not img or not alt:
        _fail(f'{qid} in {os.path.basename(path)}: Image and Image Alt go together')
    if not IMAGE_NAME.fullmatch(img):
        _fail(f'{qid} in {os.path.basename(path)}: Image {img!r} must be a lower-case file name like stop-sign.svg')
    if not alt.isascii():
        _fail(f'{qid} in {os.path.basename(path)}: Image Alt must be plain ASCII')
    f = os.path.join(image_dir(os.path.dirname(path)), img)
    if not os.path.isfile(f):
        _fail(f'{qid} in {os.path.basename(path)}: image file site/src/q-img/{img} is missing')
    if os.path.getsize(f) > IMAGE_MAX_BYTES:
        _fail(f'{qid} in {os.path.basename(path)}: site/src/q-img/{img} is over {IMAGE_MAX_BYTES // 1024} KB')
    return img, alt


def _question(row, path, line, sec):
    if (row.get('Answer') not in ('A', 'B', 'C', 'D') or not row.get('Question') or
            any(not row.get('Choice ' + c) for c in 'ABCD') or not row.get('Explanation') or
            not row.get('Source') or not row.get('Source URL', '').startswith('https://') or
            row.get('Source Type') not in SOURCE_TYPES):
        _fail(f'invalid question {row.get("ID") or "(no ID)"} in {os.path.basename(path)}')
    return {'id': row['ID'], 'q': row['Question'], 'c': [row['Choice ' + c] for c in 'ABCD'],
            'a': 'ABCD'.index(row['Answer']), 'e': row['Explanation'], 'line': line, 'sec': sec,
            'src': row['Source'], 'url': row['Source URL'], **_img_fields(row, path)}


def _img_fields(row, path):
    pic = _image(row, path)
    return {'img': pic[0], 'alt': pic[1]} if pic else {}


def load_general(data_dir, x, shared=None):
    """General bank for one exam. Secondary-sourced rows stay hidden, the same rule as every other bank.
    shared: for an exam with bank_section, every bank_section in its prefix group (rows of a sibling's
    section are skipped, any other Section stops the build)."""
    path = os.path.join(data_dir, x['bank'])
    if not os.path.exists(path):
        return []
    out = []
    for row in _rows(path):
        if row.get('Source Type', '').startswith('Secondary'):
            continue
        if not re.fullmatch(re.escape(x['prefix']) + r'-(\d{3}|[1-9]\d{3})', row.get('ID', '')):  # 4 digits from 1000 on (CDL)
            _fail(f'{x["slug"]}: ID {row.get("ID")!r} in {x["bank"]} must look like {x["prefix"]}-001')
        sec = row.get('Section', '') if x.get('sections') else 'GEN'
        if shared and sec in shared and sec not in x['functions']:
            continue  # a sibling exam's test in the shared bank (#1348)
        if sec not in x['functions']:
            _fail(f'{x["slug"]}: {row["ID"]} has Section {sec!r}, not one of {sorted(x["functions"])}')
        out.append(_question(row, path, 'General', sec))
    return out


def load_states(data_dir, x):
    """State bank for a state-run exam: {state code: [questions]}."""
    if not x.get('state_bank'):
        return {}
    path = os.path.join(data_dir, x['state_bank'])
    if not os.path.exists(path):
        return {}
    out = {}
    for row in _rows(path):
        if row.get('Source Type', '').startswith('Secondary'):
            continue
        st = row.get('State', '')
        if st not in STATES:
            _fail(f'{x["slug"]}: {row.get("ID")} has unknown State {st!r}')
        if not re.fullmatch(re.escape(x['prefix']) + '-' + st + r'-\d{3}', row.get('ID', '')):
            _fail(f'{x["slug"]}: ID {row.get("ID")!r} in {x["state_bank"]} must look like {x["prefix"]}-{st}-001')
        if not row.get('Topic'):
            _fail(f'{x["slug"]}: {row.get("ID")} needs a Topic')
        q = _question(row, path, '', row['Topic'])
        q['state'] = st
        out.setdefault(st, []).append(q)
    return out


def _functions(x):
    """The general bank's scored sections, {code: {name, count}}, checked against facts.questions."""
    facts = x['facts']
    state_n = facts.get('state_questions', 0) if x['kind'] == 'state-run' else 0
    if x['kind'] == 'state-run' and not isinstance(facts.get('state_questions'), int):
        _fail(f'exam {x["slug"]}: a state-run exam needs facts.state_questions (the scored state portion)')
    if not isinstance(facts['questions'], int) or facts['questions'] <= state_n:
        _fail(f'exam {x["slug"]}: facts.questions must be a whole number above the state portion')
    if not x.get('sections'):
        return {'GEN': {'name': 'General', 'count': facts['questions'] - state_n}}
    out = {}
    for code, sdef in x['sections'].items():
        if not isinstance(sdef, dict) or not sdef.get('name') or not isinstance(sdef.get('count'), int) or sdef['count'] < 1:
            _fail(f'exam {x["slug"]}: section {code} needs a name and a scored count')
        out[code] = {'name': sdef['name'], 'count': sdef['count']}
    if sum(v['count'] for v in out.values()) + state_n != facts['questions']:
        _fail(f'exam {x["slug"]}: section counts plus the state portion must add up to facts.questions')
    return out


def load_ngn(data_dir, x):
    """An NGN exam (#1563): check its client need sections and facts, check the whole JSON bank, and return the
    published items and case studies for this exam."""
    if x['kind'] != 'national' or x['prefix'] not in ngn_items.CLIENT_NEEDS:
        _fail(f'exam {x["slug"]}: an ngn exam is national with prefix RN or PN')
    if not x.get('cases'):
        _fail(f'exam {x["slug"]}: an ngn exam needs cases (the case study bank)')
    needs = ngn_items.CLIENT_NEEDS[x['prefix']]
    secs = x.get('sections') or {}
    if list(secs) != list(needs) or any(secs[c].get('name') != needs[c] for c in needs):
        _fail(f'exam {x["slug"]}: sections must be the {x["prefix"]} client needs in order: {needs}')
    facts = x['facts']
    for k in ('max_questions', 'content_items', 'case_studies', 'pretest'):
        if not isinstance(facts.get(k), int) or isinstance(facts.get(k), bool) or facts[k] < 1:
            _fail(f'exam {x["slug"]}: facts.{k} must be a whole number')
    if facts['content_items'] + 6 * facts['case_studies'] + facts['pretest'] != facts['questions']:
        _fail(f'exam {x["slug"]}: content_items + 6 x case_studies + pretest must equal facts.questions')
    if sum(s.get('count', 0) for s in secs.values()) != facts['content_items']:
        _fail(f'exam {x["slug"]}: section counts must add up to facts.content_items')
    items, cases = [], []
    for name, key, out in ((x['bank'], 'items', items), (x['cases'], 'cases', cases)):
        path = os.path.join(data_dir, name)
        if os.path.exists(path):
            data = ngn_items.load_json(path)
            if not isinstance(data, dict) or not isinstance(data.get(key), list):
                _fail(f'{name}: must be {{"{key}": [...]}}')
            out += data[key]
    errs, _ = ngn_items.check_bank(items, cases)
    errs += ngn_items.missing_images(items, image_dir(data_dir))
    if errs:
        _fail(f'exam {x["slug"]}: {len(errs)} problem(s) in {x["bank"]} / {x["cases"]}, first: {errs[0]}')
    pub_items, pub_cases = ngn_items.published(items, cases, x['prefix'])
    if x['live']:  # launch gate (#1605, #1606): the practice exam must not come up short for real users
        stand = [it for it in pub_items if it['case_id'] is None]
        short = [f'{c} {sum(it["client_need"] == c for it in stand)} of {s["count"]}' for c, s in secs.items()
                 if sum(it['client_need'] == c for it in stand) < s['count']]
        if short or len(stand) < facts['content_items'] + facts['pretest'] or len(pub_cases) < facts['case_studies']:
            _fail(f'exam {x["slug"]}: an ngn exam cannot go live until its published bank fills the '
                  f'{facts["questions"]}-item form ({facts["content_items"]} content items by section, '
                  f'{facts["pretest"]} pretest, {facts["case_studies"]} case studies); published: '
                  f'{len(stand)} standalone, {len(pub_cases)} case studies' + (f'; short: {", ".join(short)}' if short else ''))
    return {'items': pub_items, 'cases': pub_cases}


def load_family_facts(content_dir, fam):
    """Per-state facts for an exam family (CDL #1348): {code: facts}. Checks one entry per state plus DC,
    agency, an https official_page and https sources, and plain ASCII, so a bad edit stops the build."""
    name = fam['state_facts']
    if not re.fullmatch(r'[a-z0-9_]+_exams\.json', name):
        _fail(f'family {fam["slug"]}: state_facts must be a content file named like cdl_exams.json')
    with open(os.path.join(content_dir, name), encoding='utf-8') as fh:
        data = json.load(fh)
    states = data.get('states', {})
    if sorted(states) != sorted(STATES):
        _fail(f'{name}: needs exactly one entry per state plus DC')
    for code, d in states.items():
        if not d.get('agency'):
            _fail(f'{name}: {code} needs an agency')
        if not str(d.get('official_page') or '').startswith('https://'):
            _fail(f'{name}: {code} official_page must be an https link')
        src = d.get('sources')
        if not isinstance(src, list) or not src or any(not str(u).startswith('https://') for u in src):
            _fail(f'{name}: {code} sources must be a list of https links')
        for k, v in d.items():
            vals = v if isinstance(v, list) else [v]
            if any(isinstance(t, str) and not t.isascii() for t in vals):
                _fail(f'{name}: {code} {k} has non-ASCII characters')
    return states


def load_family_guide(content_dir, fam):
    """The family hub's study chart and federal baseline (site section #1364), from the same *_exams.json:
    'hub' {intro, license_rows, endorsement_rows, sources} and 'federal' {..., sources}. Every test a chart row
    names must be one of the family's exams. Returns {'hub': ..., 'federal': ..., 'page': ...} (empty dicts when absent)."""
    with open(os.path.join(content_dir, fam['state_facts']), encoding='utf-8') as fh:
        data = json.load(fh)
    hub, fed = data.get('hub') or {}, data.get('federal') or {}
    for row in hub.get('license_rows', []) + hub.get('endorsement_rows', []):
        if not row.get('tests') or any(t not in fam['exams'] for t in row['tests']):
            _fail(f'family {fam["slug"]}: a hub chart row names a test outside the family: {row}')
    for src in (hub.get('sources', []), fed.get('sources', [])):
        if any(not str(u).startswith('https://') for u in src):
            _fail(f'family {fam["slug"]}: hub and federal sources must be https links')
    if not json.dumps([hub, fed]).isascii():
        _fail(f'family {fam["slug"]}: hub and federal text must be plain ASCII')
    # Optional page wording and at-a-glance rows (#1480); build.py falls back to the CDL wording for any key left out.
    page = data.get('page') or {}
    for r in page.get('state_rows', []):
        if not isinstance(r, dict) or not r.get('key') or not r.get('label'):
            _fail(f'family {fam["slug"]}: each page.state_rows entry needs a key and a label')
    for f in page.get('hub_faqs', []):  # #1629: every hub FAQ answer carries its official source
        if not isinstance(f, dict) or not f.get('q') or not f.get('a') or not f.get('source') or not str(f.get('url', '')).startswith('https://'):
            _fail(f'family {fam["slug"]}: each page.hub_faqs entry needs q, a, source and an https url')
    if not json.dumps(page).isascii():
        _fail(f'family {fam["slug"]}: page text must be plain ASCII')
    return {'hub': hub, 'federal': fed, 'page': page}


STATE_FACT_KEYS = ('questions', 'passing', 'passing_pct', 'time_limit', 'agency', 'official_page')


def load_state_facts(content_dir, x):
    """Per-state exam facts for an exam with state_facts (#1163). Returns {code: facts}; checks the file so a
    bad edit stops the build with a plain message."""
    name = x['state_facts']
    if not re.fullmatch(r'[a-z0-9_]+_exams\.json', name):
        _fail(f'exam {x["slug"]}: state_facts must be a content file named like permit_exams.json')
    with open(os.path.join(content_dir, name), encoding='utf-8') as fh:
        data = json.load(fh)
    states = data.get('states', {})
    if sorted(states) != sorted(STATES):
        _fail(f'{name}: needs exactly one entry per state plus DC')
    for code, d in states.items():
        for k in STATE_FACT_KEYS:
            if k not in d:
                _fail(f'{name}: {code} is missing {k!r}')
        q, pct = d['questions'], d['passing_pct']
        if q is not None and (not isinstance(q, int) or isinstance(q, bool) or q < 1):
            _fail(f'{name}: {code} questions must be a whole number or null')
        if pct is not None and (not isinstance(pct, int) or isinstance(pct, bool) or not 1 <= pct <= 100):
            _fail(f'{name}: {code} passing_pct must be a whole percent or null')
        if d['official_page'] is not None and not str(d['official_page']).startswith('https://'):
            _fail(f'{name}: {code} official_page must be an https link')
        for k, v in d.items():
            vals = v if isinstance(v, list) else [v]
            if any(isinstance(t, str) and not t.isascii() for t in vals):
                _fail(f'{name}: {code} {k} has non-ASCII characters')
    return states


def load(content_dir, data_dir, credential_keys):
    """Read and check content/fields.json. Returns (fields, exams); each exam carries its loaded
    questions ('qs') and, for state-run exams, 'states' {code: [questions]}."""
    with open(os.path.join(content_dir, 'fields.json'), encoding='utf-8') as fh:
        reg = json.load(fh)
    fields, seen = [], set()
    for f in reg.get('fields', []):
        for k in ('slug', 'name', 'icon', 'note'):
            if not f.get(k):
                _fail(f'a field is missing {k!r}: {f}')
        if not SLUG.match(f['slug']) or f['slug'] in seen:
            _fail(f'field slug {f["slug"]!r} must be unique, lower case and hyphenated')
        seen.add(f['slug'])
        if f['icon'] not in ICONS:
            _fail(f'field {f["slug"]}: icon must be one of {ICONS}')
        if f.get('credential') is not None and f['credential'] not in credential_keys:
            _fail(f'field {f["slug"]}: credential must be one of {sorted(credential_keys)} or null')
        if 'title' in f and not (isinstance(f['title'], str) and f['title'].strip() and f['title'].isascii()):
            _fail(f'field {f["slug"]}: title must be a plain ASCII heading')
        if f.get('legacy') is not None and f['legacy'] not in LEGACY:
            _fail(f'field {f["slug"]}: legacy must be one of {LEGACY}')
        fields.append(dict(f, credential=f.get('credential'), legacy=f.get('legacy')))
    by_field = {f['slug']: f for f in fields}
    groups = {}  # prefix -> [bank_section, ...] for exams that share a bank (#1348)
    for x in reg.get('exams', []):
        groups.setdefault(x.get('prefix'), []).append(x.get('bank_section'))
    # Check the shared-bank setup before any rows load: with a sibling's bank_section missing or doubled,
    # its rows would otherwise stop the build as a bad Section in another exam and hide the real mistake.
    for pre in groups:
        grp = [x for x in reg.get('exams', []) if x.get('prefix') == pre]
        if any(x.get('engine') == 'ngn' for x in grp) and len(grp) > 1:
            _fail(f'two exams share a prefix ({pre}): each ngn exam has its own prefix (RN, PN)')
        if not pre or len(grp) == 1:
            continue  # a missing prefix is reported per exam below
        secs = groups[pre]
        if None in secs or len(set(secs)) != len(secs) or len({x.get('bank') for x in grp}) != 1:
            _fail(f'two exams share a prefix ({pre}): only exams with their own bank_section in one shared bank may')
    exams, xseen = [], set()
    for x in reg.get('exams', []):
        for k in ('slug', 'field', 'name', 'desc', 'kind', 'prefix', 'bank', 'facts', 'source_url'):
            if not x.get(k):
                _fail(f'an exam is missing {k!r}: {x.get("slug") or x}')
        if not SLUG.match(x['slug']) or x['slug'] in xseen:
            _fail(f'exam slug {x["slug"]!r} must be unique, lower case and hyphenated')
        xseen.add(x['slug'])
        if x['field'] not in by_field:
            _fail(f'exam {x["slug"]}: unknown field {x["field"]!r}')
        if by_field[x['field']]['legacy']:
            _fail(f'exam {x["slug"]}: field {x["field"]} still runs on its own code; add its exams there until it moves over')
        if x['kind'] not in KINDS:
            _fail(f'exam {x["slug"]}: kind must be one of {KINDS}')
        if x['kind'] == 'state-run' and not x.get('state_bank'):
            _fail(f'exam {x["slug"]}: a state-run exam needs a state_bank')
        if x['kind'] == 'national' and x.get('state_bank'):
            _fail(f'exam {x["slug"]}: a national exam has no state_bank')
        if not PREFIX.match(x['prefix']):
            _fail(f'exam {x["slug"]}: prefix must be 2-6 capital letters or digits, starting with a letter')
        missing = [k for k in ('questions', 'minutes', 'passing_score', 'vendor') if k not in x['facts']]
        if missing:
            _fail(f'exam {x["slug"]}: facts is missing {missing}')
        if not str(x['source_url']).startswith('https://'):
            _fail(f'exam {x["slug"]}: source_url must be an https link')
        x = dict(x, live=bool(x.get('live')), page=x['slug'] + '-practice-test.html')
        if x.get('engine') not in (None, 'ngn'):
            _fail(f'exam {x["slug"]}: engine must be "ngn" or left out')
        if x.get('engine') == 'ngn':  # NCLEX (#1563): JSON items, not CSV rows; its own exam page (#1604)
            x['ngn'] = load_ngn(data_dir, x)
            x['functions'] = {c: {'name': s['name'], 'count': s['count']} for c, s in x['sections'].items()}
            x['qs'], x['states'] = [], {}
            exams.append(x)
            continue
        if x.get('state_facts'):
            if x['kind'] != 'state-run':
                _fail(f'exam {x["slug"]}: state_facts is for state-run exams only')
            share = x.get('national_share')
            if not isinstance(share, int) or isinstance(share, bool) or not 0 <= share <= 100:
                _fail(f'exam {x["slug"]}: state_facts needs national_share, a whole percent from 0 to 100')
            x['state_facts'] = load_state_facts(content_dir, x)
        elif 'national_share' in x:
            _fail(f'exam {x["slug"]}: national_share only applies with state_facts')
        x['functions'] = _functions(x)
        shared = None
        if 'bank_section' in x:
            if x['kind'] != 'national':
                _fail(f'exam {x["slug"]}: bank_section is for national exams only')
            if list(x.get('sections') or {}) != [x['bank_section']]:
                _fail(f'exam {x["slug"]}: with bank_section, sections must be exactly {{"{x["bank_section"]}": ...}}')
            shared = set(groups[x['prefix']])
        x['qs'] = load_general(data_dir, x, shared)
        x['states'] = load_states(data_dir, x)
        if x['live'] and not x['qs']:
            _fail(f'exam {x["slug"]}: live but its bank {x["bank"]} has no questions')
        exams.append(x)
    by_slug = {x['slug']: x for x in exams}
    families, fseen, member = [], set(), {}
    for fam in reg.get('families', []):
        for k in ('slug', 'field', 'name', 'exams', 'state_facts'):
            if not fam.get(k):
                _fail(f'a family is missing {k!r}: {fam.get("slug") or fam}')
        if not SLUG.match(fam['slug']) or fam['slug'] in fseen or fam['slug'] in by_slug:
            _fail(f'family slug {fam["slug"]!r} must be unique (exams included), lower case and hyphenated')
        fseen.add(fam['slug'])
        if fam['field'] not in by_field or by_field[fam['field']]['legacy']:
            _fail(f'family {fam["slug"]}: field {fam["field"]!r} must be a registry field')
        for slug in fam['exams']:
            if slug not in by_slug or by_slug[slug]['field'] != fam['field']:
                _fail(f'family {fam["slug"]}: {slug!r} is not an exam in field {fam["field"]}')
            if slug in member:
                _fail(f'family {fam["slug"]}: {slug} is already in family {member[slug]}')
            member[slug] = fam['slug']
        fam = dict(fam, live=bool(fam.get('live')), state_facts=load_family_facts(content_dir, fam),
                   **load_family_guide(content_dir, fam))
        families.append(fam)
    for x in exams:
        x['family'] = member.get(x['slug'])
    for f in fields:
        f['exams'] = [x for x in exams if x['field'] == f['slug']]
        f['families'] = [fam for fam in families if fam['field'] == f['slug']]
    return fields, exams


def load_top(content_dir, live):
    """Homepage Top exams (issue #1134): content/top_exams.json in ranked order. live maps exam slug to its card
    entry; returns the first 'show' live entries, each with the figure and source it was ranked on. Every listed
    exam must exist on the site (live or not) and carry an https source."""
    with open(os.path.join(content_dir, 'top_exams.json'), encoding='utf-8') as fh:
        top = json.load(fh)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(top.get('refreshed', ''))):
        raise RegistryError('top_exams.json: refreshed must be a YYYY-MM-DD date')
    show, seen, out = top.get('show'), set(), []
    if not isinstance(show, int) or show < 1:
        raise RegistryError('top_exams.json: show must be a whole number above 0')
    for t in top.get('exams', []):
        slug = t.get('exam')
        if slug in seen:
            raise RegistryError(f'top_exams.json: {slug} is listed twice')
        seen.add(slug)
        for k in ('figure', 'basis', 'source', 'source_url'):
            if not t.get(k):
                raise RegistryError(f'top_exams.json: {slug} is missing {k!r}')
        for k in ('source_url', 'source_2_url'):
            if k in t and not str(t[k]).startswith('https://'):
                raise RegistryError(f'top_exams.json: {slug} {k} must be an https link')
        if slug not in live['all']:
            raise RegistryError(f'top_exams.json: {slug!r} is not an exam on the site')
        if slug in live['live'] and len(out) < show:
            out.append(dict(live['live'][slug], top=t))
    return out
