"""NCLEX item and case study schema (setup #1563, master #1560; research docs/nclex-research.md section 8).

One schema for every Next Generation NCLEX (NGN) item type, shared by the site build (site/fields.py) and the
pipeline scripts (scripts/nclex.py: validator, merger, duplicate scan). Keeping the rules in one module means a
bank the validator passes is a bank the build accepts. File names, ID blocks and the status flow are in
docs/workflow/nclex.md.

An item is a JSON object with exactly these keys (no others, so a typo fails instead of being ignored):

    item_id            RN-0001 / PN-0001 (standalone), RN-NGN-0001 (bow-tie and trend), RN-CS-001-3 (case item)
    exam               "RN" or "PN" (PN content is written for PN scope; it is never RN content relabeled)
    case_id            the case study's ID for a case item, else null
    case_step          1-6 for a case item (one per clinical judgment step, in order), else null
    ncjmm_function     one of FUNCTIONS; required for case, bow-tie and trend items, else null or a value
    client_need        one of CLIENT_NEEDS[exam] (the test plan category code)
    integrated_process non-empty list from PROCESSES[exam]
    topic, subtopic    free text (subtopic may be "")
    difficulty         1-5 (author's estimate; seeds the adaptive phase #1607)
    bloom_level        apply / analyze / evaluate / create (the exam tests application or higher)
    item_type          one of TYPES
    is_trend           true for a trend item (standalone, any type but bowtie, exhibit with 3+ time points)
    stem, instructions the question and its how-to-answer line ("Select all that apply.")
    exhibit_refs       case items: [{"tab": name, "version": n}], the client record tab versions it shows
    exhibit            standalone items only, optional ({"tabs": [...]}, required for trend items)
    layout, key        type-specific, see _TYPE_RULES below
    scoring_model      zero_one / plus_minus / rationale / dichotomous (must match the type)
    scoring_unit       what one point is counted over (item, option, group, row, column, slot, pair, target)
    max_points         must equal what the layout and key allow
    ui_constraints     must equal UI[type] (select_n carries its N)
    rationale_overall  why the key is right, in plain words
    rationale_by_option {option id: why right or wrong} for every option, row, slot choice, token or region
    teaching_point     the one thing to remember
    references         [{"source": ..., "detail": edition/chapter/section, "url": https link (optional)}], 1+
    number_sources     [{"value": text, "refs": [reference indexes]}]: every clinical number in the rationales
                       and teaching point (dose, lab range, threshold, timing) that is not scenario data
    status             draft / fact_checked / published / retired; only published items reach the site
    author_id, checked_by, checked_date   checked_* are set from fact_checked on (YYYY-MM-DD)
    guideline_flags    GUIDELINE_FLAGS and DAILYMED:<drug>: the guidelines and labels it depends on (re-review trigger)

A case study:

    case_id, exam, title, setting, client_summary, client_need_tags (client need codes), references,
    tabs               [{"tab": name, "version": n, "entries": [entry, ...]}]; versions of a tab count up from 1,
                       and each later version is the whole tab as it reads by then (the case unfolds)
    item_ids           the six item IDs, <case_id>-1 to <case_id>-6
    status, author_id, checked_by, checked_date, guideline_flags  as for items

An entry is {"time": "1330" (optional, 24-hour), "text": ...} or {"time": ..., "table": {"columns": [...],
"rows": [[...], ...]}}.

Everything must be plain ASCII.
"""
import json
import re

FUNCTIONS = ('recognize_cues', 'analyze_cues', 'prioritize_hypotheses', 'generate_solutions', 'take_action',
             'evaluate_outcomes')

# 2026 test plans (docs/nclex-research.md section 2). The codes are ours; the names are NCSBN's categories.
CLIENT_NEEDS = {
    'RN': {'MOC': 'Management of Care', 'SIPC': 'Safety and Infection Prevention and Control',
           'HPM': 'Health Promotion and Maintenance', 'PSY': 'Psychosocial Integrity',
           'BCC': 'Basic Care and Comfort', 'PPT': 'Pharmacological and Parenteral Therapies',
           'RRP': 'Reduction of Risk Potential', 'PA': 'Physiological Adaptation'},
    'PN': {'CC': 'Coordinated Care', 'SIPC': 'Safety and Infection Prevention and Control',
           'HPM': 'Health Promotion and Maintenance', 'PSY': 'Psychosocial Integrity',
           'BCC': 'Basic Care and Comfort', 'PT': 'Pharmacological Therapies',
           'RRP': 'Reduction of Risk Potential', 'PA': 'Physiological Adaptation'},
}
PROCESSES = {
    'RN': ('Caring', 'Clinical Judgment', 'Communication and Documentation', 'Culture and Spirituality',
           'Nursing Process', 'Teaching/Learning'),
    'PN': ('Caring', 'Clinical Judgment', 'Clinical Problem-solving Process', 'Communication and Documentation',
           'Culture and Spirituality', 'Teaching and Learning'),
}
BLOOM = ('apply', 'analyze', 'evaluate', 'create')
STATUSES = ('draft', 'fact_checked', 'published', 'retired')
# Guideline register (docs/workflow/nclex.md): when one changes, every item carrying its flag goes back to draft
# (python3 scripts/nclex.py reopen <FLAG>).
GUIDELINE_FLAGS = ('AHA2025', 'AHA_BP2025', 'ADA2026', 'SSC2026', 'TJC_NPG2026', 'CDC_ISOLATION', 'NCSBN_2026_PLAN')
# A drug fact also carries DAILYMED:<generic name> (docs/workflow/nclex.md section 8), e.g. DAILYMED:furosemide.
DAILYMED_FLAG = re.compile(r'DAILYMED:[a-z][a-z0-9-]*(?: [a-z0-9-]+)*')

TYPES = ('mc', 'sata', 'select_n', 'mr_grouping', 'matrix_mc', 'matrix_mr', 'dropdown_cloze', 'dropdown_table',
         'dropdown_rationale', 'dnd_cloze', 'dnd_rationale', 'highlight_text', 'highlight_table', 'bowtie',
         'ordered_response', 'calc_fib', 'hotspot_image')
MODELS = ('zero_one', 'plus_minus', 'rationale', 'dichotomous')

# What the interface enforces before Next is enabled (select_n adds its N at check time).
UI = {
    'mc': {'select': 1}, 'sata': {'min_select': 1}, 'select_n': {'select': None},
    'mr_grouping': {'min_per_group': 1}, 'matrix_mc': {'one_per_row': True}, 'matrix_mr': {'min_per_column': 1},
    'dropdown_cloze': {'fill_all': True}, 'dropdown_table': {'fill_all': True},
    'dropdown_rationale': {'fill_all': True}, 'dnd_cloze': {'fill_all': True}, 'dnd_rationale': {'fill_all': True},
    'highlight_text': {'min_select': 1}, 'highlight_table': {'min_select': 1},
    'bowtie': {'condition': 1, 'actions': 2, 'parameters': 2},
    'ordered_response': {'order_all': True}, 'calc_fib': {'numeric': True}, 'hotspot_image': {'select': 1},
}

ITEM_KEYS = ('item_id', 'exam', 'case_id', 'case_step', 'ncjmm_function', 'client_need', 'integrated_process',
             'topic', 'subtopic', 'difficulty', 'bloom_level', 'item_type', 'is_trend', 'stem', 'instructions',
             'exhibit_refs', 'layout', 'key', 'scoring_model', 'scoring_unit', 'max_points', 'ui_constraints',
             'rationale_overall', 'rationale_by_option', 'teaching_point', 'references', 'number_sources',
             'status', 'author_id', 'checked_by', 'checked_date', 'guideline_flags')
ITEM_OPTIONAL = ('exhibit', 'body_system')
# Optional body system tag (#1569): lets topic quizzes filter by system. Leave it out when no one system fits
# (delegation, ethics, infection control).
BODY_SYSTEMS = {
    'cardiovascular': 'Cardiovascular', 'respiratory': 'Respiratory', 'neurological': 'Neurological',
    'gastrointestinal': 'Gastrointestinal', 'renal_urinary': 'Renal and urinary', 'endocrine': 'Endocrine',
    'musculoskeletal': 'Musculoskeletal', 'integumentary': 'Integumentary',
    'hematologic_immune': 'Hematologic and immune', 'reproductive': 'Reproductive and maternity',
    'sensory': 'Eyes, ears and senses', 'mental_health': 'Mental health',
}
CASE_KEYS = ('case_id', 'exam', 'title', 'setting', 'client_summary', 'client_need_tags', 'tabs', 'item_ids',
             'references', 'status', 'author_id', 'checked_by', 'checked_date', 'guideline_flags')

STANDALONE_ID = re.compile(r'(RN|PN)-(\d{4})')
NGN_ID = re.compile(r'(RN|PN)-NGN-(\d{4})')
CASE_ID = re.compile(r'(RN|PN)-CS-(\d{3})')
CASE_ITEM_ID = re.compile(r'((?:RN|PN)-CS-\d{3})-([1-6])')
OPT_ID = re.compile(r'[a-z0-9]+(?:[_-][a-z0-9]+)*')
DATE = re.compile(r'20\d\d-[01]\d-[0-3]\d')
TIME = re.compile(r'([01]\d|2[0-3])[0-5]\d')
SLOT = re.compile(r'\{([a-z0-9_]+)\}')
IMAGE = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\.(?:svg|png|webp)')
ROUNDING = {'whole': 0, 'tenth': 1, 'hundredth': 2}

# A clinical number with its unit ("3.5 to 5.0 mEq/L", "30 mL/kg", "within 1 hour", "65 years").
_UNITS = (r'mg/dL|g/dL|mEq/L|mmol/L|mL/kg|mL/hr|mL/h|mcg/kg/min|mg/kg|units/kg|units/hr|mm Hg|mmHg|mcg|mg|kg|g|'
          r'mL|L|units?|percent|%|degrees|bpm|beats|breaths|hours?|minutes?|seconds?|days?|weeks?|months?|years?|'
          r'IU|gtt|cm|mm|lb')
NUMBER = re.compile(r'(?<![\w.])\d+(?:\.\d+)?(?:\s*(?:to|-)\s*\d+(?:\.\d+)?)?\s*(?:' + _UNITS + r')(?![A-Za-z])')

# Words that put a PN key outside LPN/VN scope (warnings: the author re-reads the item, docs/workflow/nclex.md).
PN_SCOPE_WORDS = ('assess', 'evaluate', 'titrate', 'delegate', 'develop the plan', 'initiate the plan',
                  'initial teaching', 'triage')


def _ids(opts):
    return [o.get('id') for o in opts if isinstance(o, dict)]


def _opts(layout, name, lo, hi, errs, tag):
    """A list of {id, text} options under layout[name], lo-hi long."""
    opts = layout.get(name)
    if not isinstance(opts, list) or not lo <= len(opts) <= hi:
        errs.append(f'{tag}: layout.{name} needs {lo}-{hi} options')
        return []
    for o in opts:
        if not isinstance(o, dict) or set(o) != {'id', 'text'} or not _str(o.get('text')):
            errs.append(f'{tag}: every option in layout.{name} is {{"id", "text"}} with text')
            return []
    return _ids(opts)


def _str(v):
    return isinstance(v, str) and bool(v.strip())


def _slots_in(text):
    return SLOT.findall(text) if isinstance(text, str) else []


def _slot_layout(layout, errs, tag, lo, hi, kind):
    """Shared check for cloze-style layouts. kind 'dropdown': layout.slots {slot: [options]};
    kind 'dnd': layout.tokens [options]. Returns (slot names in order, option ids)."""
    if 'table' in layout:
        tbl = layout['table']
        if not isinstance(tbl, dict) or not isinstance(tbl.get('columns'), list) or not isinstance(tbl.get('rows'), list):
            errs.append(f'{tag}: layout.table needs columns and rows')
            return [], []
        names = []
        for row in tbl['rows']:
            if not isinstance(row, list) or len(row) != len(tbl['columns']):
                errs.append(f'{tag}: every layout.table row needs one cell per column')
                return [], []
            for cell in row:
                names += _slots_in(cell)
    else:
        names = _slots_in(layout.get('text'))
        if not _str(layout.get('text')):
            errs.append(f'{tag}: layout.text is required')
    if len(names) != len(set(names)) or not lo <= len(names) <= hi:
        errs.append(f'{tag}: needs {lo}-{hi} distinct {{slot}} markers, found {names}')
        return [], []
    ids = []
    if kind == 'dropdown':
        slots = layout.get('slots')
        if not isinstance(slots, dict) or set(slots) != set(names):
            errs.append(f'{tag}: layout.slots must list the options for exactly the slots {names}')
            return [], []
        for s in names:
            ids += _opts(slots, s, 3, 5, errs, tag)
    else:
        ids = _opts(layout, 'tokens', 4, 10, errs, tag)
        if ids and len(ids) <= len(names):
            errs.append(f'{tag}: a drag-and-drop item needs more tokens than targets')
    return names, ids


def _slot_key(key, names, layout, errs, tag, kind):
    corr = key.get('correct')
    if not isinstance(corr, dict) or set(corr) != set(names):
        errs.append(f'{tag}: key.correct must give one answer for each slot {names}')
        return
    for s in names:
        allowed = _ids(layout['slots'][s]) if kind == 'dropdown' else _ids(layout['tokens'])
        if corr[s] not in allowed:
            errs.append(f'{tag}: key.correct[{s}] is not one of its options')
    if kind == 'dnd' and len(set(corr.values())) != len(corr):
        errs.append(f'{tag}: each token fills at most one target')


def _pairs(key, names, errs, tag):
    """Rationale items: a dyad (2 slots, 1 pair: cause and effect). Triads are not authored (#1562)."""
    pairs = key.get('pairs')
    if (not isinstance(pairs, list) or len(pairs) != len(names) - 1 or
            any(not isinstance(p, list) or len(p) != 2 or not set(p) <= set(names) or p[0] == p[1] for p in pairs) or
            {s for p in pairs for s in p} != set(names) or len({p[0] for p in pairs}) != 1):
        errs.append(f'{tag}: key.pairs must be [[cause, effect]] using both slots (dyads only)')
        return 0
    return len(pairs)


def _check_type(it, errs, tag):
    """Check layout and key for the item's type. Returns (model options, unit, max points, option ids)."""
    t, lay, key = it['item_type'], it.get('layout'), it.get('key')
    if not isinstance(lay, dict) or not isinstance(key, dict):
        errs.append(f'{tag}: layout and key must be objects')
        return None
    if t == 'mc':
        ids = _opts(lay, 'options', 4, 4, errs, tag)  # style guide section 7: 4 options, 1 key
        if ids and key.get('correct') not in ids:
            errs.append(f'{tag}: key.correct must be one option id')
        return ('zero_one',), 'item', 1, ids
    if t in ('sata', 'select_n'):
        ids = _opts(lay, 'options', 5 if t == 'sata' else 6, 10, errs, tag)  # select N: 6-10 options
        corr = key.get('correct')
        if not isinstance(corr, list) or not corr or len(set(corr)) != len(corr) or not set(corr) <= set(ids):
            errs.append(f'{tag}: key.correct must be a list of distinct option ids')
            return None
        if t == 'sata':
            return ('plus_minus',), 'item', len(corr), ids
        n = lay.get('select')
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n < len(ids) or len(corr) != n:
            errs.append(f'{tag}: select_n needs layout.select = N (fewer than the options) and exactly N keys')
            return None
        return ('zero_one',), 'option', n, ids
    if t == 'mr_grouping':
        groups = lay.get('groups')
        if not isinstance(groups, list) or not 2 <= len(groups) <= 5:
            errs.append(f'{tag}: layout.groups needs 2-5 groups')
            return None
        ids, gids, total = [], [], 0
        corr = key.get('correct') if isinstance(key.get('correct'), dict) else {}
        for g in groups:
            if not isinstance(g, dict) or set(g) != {'id', 'label', 'options'} or not _str(g.get('label')):
                errs.append(f'{tag}: each group is {{"id", "label", "options"}}')
                return None
            gids.append(g['id'])
            gopts = _opts(g, 'options', 2, 4, errs, tag)
            ids += gopts
            k = corr.get(g['id'])
            if not isinstance(k, list) or not k or len(set(k)) != len(k) or not set(k) <= set(gopts):
                errs.append(f'{tag}: key.correct[{g["id"]}] must list 1+ of that group\'s option ids')
                return None
            total += len(k)
        if set(corr) != set(gids):
            errs.append(f'{tag}: key.correct must have exactly one entry per group')
        return ('plus_minus',), 'group', total, ids + gids
    if t in ('matrix_mc', 'matrix_mr'):
        mc = t == 'matrix_mc'  # style guide: matrix MC 3-7 rows, 2-4 columns
        rows = _opts(lay, 'rows', 3 if mc else 2, 7 if mc else 10, errs, tag)
        cols = _opts(lay, 'columns', 2, 4 if mc else 5, errs, tag)
        corr = key.get('correct')
        if not rows or not cols or not isinstance(corr, dict):
            errs.append(f'{tag}: matrix items need rows, columns and key.correct')
            return None
        if t == 'matrix_mc':
            if set(corr) != set(rows) or not set(corr.values()) <= set(cols):
                errs.append(f'{tag}: key.correct must map every row id to one column id')
            return ('zero_one',), 'row', len(rows), rows + cols
        total = 0
        if set(corr) != set(cols):
            errs.append(f'{tag}: key.correct must map every column id to its keyed row ids')
            return None
        for c in cols:
            k = corr[c]
            if not isinstance(k, list) or not k or len(set(k)) != len(k) or not set(k) <= set(rows):
                errs.append(f'{tag}: key.correct[{c}] must list 1+ row ids (at least one per column)')
                return None
            total += len(k)
        return ('plus_minus',), 'column', total, rows + cols
    if t in ('dropdown_cloze', 'dropdown_table', 'dropdown_rationale', 'dnd_cloze', 'dnd_rationale'):
        kind = 'dropdown' if t.startswith('dropdown') else 'dnd'
        if (t == 'dropdown_table') != ('table' in lay):
            errs.append(f'{tag}: dropdown_table (and only it) uses layout.table')
            return None
        # Rationale items are dyads only: triad scoring is not published (style guide section 7, #1562).
        lo, hi = (2, 2) if t.endswith('rationale') else (1, 5)  # section 7: 1-5 drop-downs or targets
        names, ids = _slot_layout(lay, errs, tag, lo, hi, kind)
        if not names or not ids:
            return None
        _slot_key(key, names, lay, errs, tag, kind)
        if t.endswith('rationale'):
            n = _pairs(key, names, errs, tag)
            return ('rationale',), 'pair', n, ids
        return ('zero_one',), 'slot', len(names), ids
    if t in ('highlight_text', 'highlight_table'):
        if t == 'highlight_text':
            segs = lay.get('segments')
            if not isinstance(segs, list) or any(not isinstance(s, dict) or not _str(s.get('text')) or
                                                 not set(s) <= {'id', 'text'} for s in segs):
                errs.append(f'{tag}: layout.segments is a list of {{"text"}} (fixed) and {{"id", "text"}} (selectable)')
                return None
            ids = [s['id'] for s in segs if 'id' in s]
        else:
            cols = lay.get('columns')
            rows = lay.get('rows')
            if (not isinstance(cols, list) or not isinstance(rows, list) or
                    any(not isinstance(r, dict) or set(r) != {'id', 'cells'} or not isinstance(r['cells'], list) or
                        len(r['cells']) != len(cols) for r in rows)):
                errs.append(f'{tag}: layout needs columns and rows of {{"id", "cells"}} with one cell per column')
                return None
            ids = [r['id'] for r in rows]
        corr = key.get('correct')
        if not 6 <= len(ids) <= 15 or not isinstance(corr, list) or not corr or len(set(corr)) != len(corr) or \
                not set(corr) <= set(ids) or len(corr) >= len(ids):
            errs.append(f'{tag}: highlight needs 6-15 selectable parts and 1+ keys (fewer than the parts)')
            return None
        return ('plus_minus', 'zero_one'), 'item', len(corr), ids
    if t == 'bowtie':
        if it.get('case_id') is not None:
            errs.append(f'{tag}: a bow-tie is a standalone item, never part of a case study')
        ids = (_opts(lay, 'condition', 3, 6, errs, tag) + _opts(lay, 'actions', 4, 6, errs, tag) +
               _opts(lay, 'parameters', 4, 6, errs, tag))
        acts, pars = key.get('actions'), key.get('parameters')
        if (key.get('condition') not in _ids(lay.get('condition') or []) or
                not isinstance(acts, list) or len(set(acts)) != 2 or not set(acts) <= set(_ids(lay.get('actions') or [])) or
                not isinstance(pars, list) or len(set(pars)) != 2 or
                not set(pars) <= set(_ids(lay.get('parameters') or []))):
            errs.append(f'{tag}: key needs one condition, two distinct actions and two distinct parameters from the layout')
        return ('zero_one',), 'target', 5, ids
    if t == 'ordered_response':
        ids = _opts(lay, 'options', 4, 6, errs, tag)
        seq = key.get('sequence')
        if not isinstance(seq, list) or sorted(seq) != sorted(ids):
            errs.append(f'{tag}: key.sequence must order every option id once')
        return ('dichotomous',), 'item', 1, ids
    if t == 'calc_fib':
        dec = ROUNDING.get(lay.get('rounding'))
        ans, tol = key.get('answer'), key.get('tolerance')
        if dec is None or not _str(lay.get('units')):
            errs.append(f'{tag}: layout needs units and rounding (whole, tenth or hundredth)')
        elif (not isinstance(ans, (int, float)) or isinstance(ans, bool) or ans <= 0 or
              round(ans, dec) != ans or not isinstance(tol, (int, float)) or isinstance(tol, bool) or tol < 0):
            errs.append(f'{tag}: key.answer must be a positive number already rounded as layout.rounding says, '
                        'and key.tolerance a number 0 or more')
        return ('dichotomous',), 'item', 1, []
    if t == 'hotspot_image':
        regions = lay.get('regions')
        if not IMAGE.fullmatch(str(lay.get('image', ''))) or not _str(lay.get('alt')) or \
                not isinstance(regions, list) or len(regions) < 2:
            errs.append(f'{tag}: layout needs image (a site/src/q-img file name), alt text and 2+ regions')
            return None
        for r in regions:
            if not isinstance(r, dict) or not _str(r.get('label')):
                errs.append(f'{tag}: each region needs a label: where it is on the image, in words (its name for '
                            'keyboard and screen reader users; never the answer itself)')
                return None
            c = r.get('coords')
            n = {'rect': 4, 'circle': 3}.get(r.get('shape')) if isinstance(r, dict) else None
            if (not isinstance(c, list) or any(not isinstance(v, (int, float)) for v in c) or
                    (r.get('shape') == 'poly' and (len(c) < 6 or len(c) % 2)) or
                    (r.get('shape') != 'poly' and n != len(c))):
                errs.append(f'{tag}: each region is {{"id", "label", "shape": rect|circle|poly, "coords"}} with matching coords')
                return None
        ids = [r['id'] for r in regions]
        if key.get('correct') not in ids:
            errs.append(f'{tag}: key.correct must be one region id')
        return ('dichotomous',), 'item', 1, ids
    return None


def _check_tabs(tabs, errs, tag):
    """Client record tabs (case studies and standalone exhibits). Returns {(tab, version)}."""
    seen = {}
    if not isinstance(tabs, list) or not tabs:
        errs.append(f'{tag}: tabs needs at least one tab')
        return set()
    for t in tabs:
        if not isinstance(t, dict) or set(t) != {'tab', 'version', 'entries'} or not _str(t.get('tab')):
            errs.append(f'{tag}: each tab is {{"tab", "version", "entries"}}')
            continue
        v = t['version']
        if not isinstance(v, int) or isinstance(v, bool) or v < 1:
            errs.append(f'{tag}: tab {t["tab"]} version must be a whole number from 1')
            continue
        seen.setdefault(t['tab'], []).append(v)
        ents = t['entries']
        if not isinstance(ents, list) or not ents:
            errs.append(f'{tag}: tab {t["tab"]} v{v} needs entries')
            continue
        for en in ents:
            ok = isinstance(en, dict) and set(en) - {'time'} in ({'text'}, {'table'})
            if ok and 'time' in en:
                ok = isinstance(en['time'], str) and bool(TIME.fullmatch(en['time']))
            if ok and 'text' in en:
                ok = _str(en['text'])
            if ok and 'table' in en:
                tb = en['table']
                ok = (isinstance(tb, dict) and set(tb) == {'columns', 'rows'} and isinstance(tb['columns'], list) and
                      isinstance(tb['rows'], list) and tb['rows'] and
                      all(isinstance(r, list) and len(r) == len(tb['columns']) for r in tb['rows']))
            if not ok:
                errs.append(f'{tag}: tab {t["tab"]} v{v}: an entry is {{"time": "HHMM" (optional), "text"}} or '
                            '{"time", "table": {"columns", "rows"}}')
                break
    for name, vs in seen.items():
        if sorted(vs) != list(range(1, len(vs) + 1)):
            errs.append(f'{tag}: tab {name} versions must count up from 1 with no gaps or repeats')
    return {(name, v) for name, vs in seen.items() for v in vs}


def _time_points(tabs):
    """The most time points any one tab shows: timed entries, or rows of a table."""
    best = 0
    for t in tabs if isinstance(tabs, list) else []:
        ents = t.get('entries') if isinstance(t, dict) else None
        if not isinstance(ents, list):
            continue
        timed = len({e.get('time') for e in ents if isinstance(e, dict) and e.get('time')})
        rows = max([len(e['table'].get('rows') or []) for e in ents if isinstance(e, dict) and
                    isinstance(e.get('table'), dict)] or [0])
        best = max(best, timed, rows)
    return best


def _scenario_text(it, case=None):
    """Everything the candidate is shown about the client: numbers here are scenario data, not claims."""
    parts = [it.get('stem'), it.get('layout'), it.get('exhibit')]
    if case:
        parts += [case.get('client_summary'), case.get('tabs')]
    return json.dumps(parts)


def _claims_text(it):
    rbo = it.get('rationale_by_option')
    vals = list(rbo.values()) if isinstance(rbo, dict) else []
    return ' '.join(str(v) for v in [it.get('rationale_overall') or '', it.get('teaching_point') or ''] + vals)


def check_numbers(it, case=None):
    """Clinical numbers in the rationales and teaching point need an entry in number_sources (unless the same
    text is scenario data the item shows). Returns errors."""
    tag = it.get('item_id') or '(no item_id)'
    covered = [ns.get('value', '') for ns in it.get('number_sources') or [] if isinstance(ns, dict)]
    scenario = _scenario_text(it, case)
    errs = []
    for m in dict.fromkeys(n.group(0) for n in NUMBER.finditer(_claims_text(it))):
        if m in scenario or any(m in v for v in covered):
            continue
        errs.append(f'{tag}: the number "{m}" in the rationale or teaching point needs a number_sources entry '
                    '(or it must be scenario data shown in the item)')
    return errs


def _people(v, errs, tag):
    if not _str(v):
        errs.append(f'{tag}: author_id is required')


def _status(obj, errs, tag):
    st = obj.get('status')
    if st not in STATUSES:
        errs.append(f'{tag}: status must be one of {", ".join(STATUSES)}')
        return
    by, when = obj.get('checked_by'), obj.get('checked_date')
    if st in ('fact_checked', 'published'):
        if not _str(by) or not isinstance(when, str) or not DATE.fullmatch(when):
            errs.append(f'{tag}: a {st} entry needs checked_by and checked_date (YYYY-MM-DD)')
    elif st == 'draft' and (by or when):
        errs.append(f'{tag}: a draft has empty checked_by and checked_date (they are set by the fact-check)')


def _refs(obj, errs, tag):
    refs = obj.get('references')
    if not isinstance(refs, list) or not refs:
        errs.append(f'{tag}: needs at least one reference')
        return []
    for r in refs:
        if (not isinstance(r, dict) or not set(r) <= {'source', 'detail', 'url'} or not _str(r.get('source')) or
                ('url' in r and not str(r['url']).startswith('https://'))):
            errs.append(f'{tag}: each reference is {{"source", "detail", "url" (https, optional)}} with a source')
            return []
    return refs


def _flags(obj, errs, tag):
    fl = obj.get('guideline_flags')
    if (not isinstance(fl, list) or len(set(map(str, fl))) != len(fl) or
            any(f not in GUIDELINE_FLAGS and not (isinstance(f, str) and DAILYMED_FLAG.fullmatch(f)) for f in fl)):
        errs.append(f'{tag}: guideline_flags must be a list from {", ".join(GUIDELINE_FLAGS)} or DAILYMED:<drug>')


def expected_ui(it):
    ui = dict(UI.get(it.get('item_type'), {}))
    if it.get('item_type') == 'select_n':
        ui['select'] = (it.get('layout') or {}).get('select')
    return ui


def check_item(it):
    """Schema and consistency checks for one item on its own (case links are checked in check_bank).
    Returns (errors, warnings)."""
    errs, warns = [], []
    if not isinstance(it, dict):
        return ['an item is not a JSON object'], []
    tag = it.get('item_id') or '(no item_id)'
    keys = set(it)
    missing = [k for k in ITEM_KEYS if k not in keys]
    extra = sorted(keys - set(ITEM_KEYS) - set(ITEM_OPTIONAL))
    if missing or extra:
        return [f'{tag}: ' + '; '.join(([f'missing keys {missing}'] if missing else []) +
                                       ([f'unknown keys {extra}'] if extra else []))], []
    if not json.dumps(it, ensure_ascii=False).isascii():
        errs.append(f'{tag}: must be plain ASCII (no smart quotes, dashes or symbols)')
    exam = it['exam']
    if exam not in CLIENT_NEEDS:
        return errs + [f'{tag}: exam must be RN or PN'], warns
    iid = it['item_id']
    m = (CASE_ITEM_ID.fullmatch(iid) or NGN_ID.fullmatch(iid) or STANDALONE_ID.fullmatch(iid)) if isinstance(iid, str) else None
    if not m or not iid.startswith(exam + '-'):
        errs.append(f'{tag}: item_id must look like {exam}-0001, {exam}-NGN-0001 or {exam}-CS-001-1')
    case_item = bool(isinstance(iid, str) and CASE_ITEM_ID.fullmatch(iid))
    t = it['item_type']
    if t not in TYPES:
        return errs + [f'{tag}: item_type must be one of {", ".join(TYPES)}'], warns
    fn = it['ncjmm_function']
    if fn is not None and fn not in FUNCTIONS:
        errs.append(f'{tag}: ncjmm_function must be one of {", ".join(FUNCTIONS)} or null')
    if case_item:
        cm = CASE_ITEM_ID.fullmatch(iid)
        step = int(cm.group(2))
        if it['case_id'] != cm.group(1) or it['case_step'] != step:
            errs.append(f'{tag}: case_id and case_step must match the item_id ({cm.group(1)}, step {step})')
        if fn != FUNCTIONS[step - 1]:
            errs.append(f'{tag}: step {step} of a case study is {FUNCTIONS[step - 1]}')
        if it['is_trend'] or 'exhibit' in it:
            errs.append(f'{tag}: a case item shows the case record (exhibit_refs), not its own exhibit or trend')
        refs = it['exhibit_refs']
        if (not isinstance(refs, list) or not refs or
                any(not isinstance(r, dict) or set(r) != {'tab', 'version'} for r in refs) or
                len({r['tab'] for r in refs}) != len(refs)):
            errs.append(f'{tag}: exhibit_refs lists the case tabs shown, [{{"tab", "version"}}], one version per tab')
    else:
        if it['case_id'] is not None or it['case_step'] is not None or it['exhibit_refs'] != []:
            errs.append(f'{tag}: a standalone item has case_id and case_step null and exhibit_refs []')
        ngn = bool(isinstance(iid, str) and NGN_ID.fullmatch(iid))
        if ngn != (t == 'bowtie' or it['is_trend'] is True):
            errs.append(f'{tag}: bow-tie and trend items (and only they) use the {exam}-NGN-0001 IDs')
        if (t == 'bowtie' or it['is_trend']) and fn is None:
            errs.append(f'{tag}: bow-tie and trend items name their ncjmm_function')
        if 'exhibit' in it:
            ex = it['exhibit']
            if not isinstance(ex, dict) or set(ex) != {'tabs'}:
                errs.append(f'{tag}: exhibit is {{"tabs": [...]}}')
            else:
                _check_tabs(ex['tabs'], errs, tag)
                if it['is_trend'] and _time_points(ex['tabs']) < 3:
                    errs.append(f'{tag}: a trend item shows data over at least 3 time points')
        elif it['is_trend']:
            errs.append(f'{tag}: a trend item needs an exhibit with the data over time')
    if not isinstance(it['is_trend'], bool) or (it['is_trend'] and t == 'bowtie'):
        errs.append(f'{tag}: is_trend is true or false, and a bow-tie is never a trend item')
    if it['client_need'] not in CLIENT_NEEDS[exam]:
        errs.append(f'{tag}: client_need must be one of {", ".join(CLIENT_NEEDS[exam])} for {exam}')
    ip = it['integrated_process']
    if not isinstance(ip, list) or not ip or not set(ip) <= set(PROCESSES[exam]):
        errs.append(f'{tag}: integrated_process must list 1+ of {", ".join(PROCESSES[exam])}')
    if 'body_system' in it and it['body_system'] not in BODY_SYSTEMS:
        errs.append(f'{tag}: body_system, when given, is one of {", ".join(BODY_SYSTEMS)}')
    if not _str(it['topic']) or not isinstance(it['subtopic'], str):
        errs.append(f'{tag}: topic is required and subtopic is text (may be empty)')
    d = it['difficulty']
    if not isinstance(d, int) or isinstance(d, bool) or not 1 <= d <= 5:
        errs.append(f'{tag}: difficulty is a whole number 1-5')
    if it['bloom_level'] not in BLOOM:
        errs.append(f'{tag}: bloom_level must be one of {", ".join(BLOOM)} (application level or higher)')
    for k in ('stem', 'rationale_overall', 'teaching_point'):
        if not _str(it[k]):
            errs.append(f'{tag}: {k} is required')
    if not isinstance(it['instructions'], str) or (t != 'mc' and not it['instructions'].strip()):
        errs.append(f'{tag}: instructions are required (how to answer), except for plain multiple choice')
    res = _check_type(it, errs, tag)
    if res:
        models, unit, mx, ids = res
        if it['scoring_model'] not in models:
            errs.append(f'{tag}: scoring_model for {t} must be {" or ".join(models)}')
        if it['scoring_unit'] != unit:
            errs.append(f'{tag}: scoring_unit for {t} is {unit}')
        if it['max_points'] != mx:
            errs.append(f'{tag}: max_points must be {mx} for this layout and key')
        if it['ui_constraints'] != expected_ui(it):
            errs.append(f'{tag}: ui_constraints must be {json.dumps(expected_ui(it))}')
        if len(ids) != len(set(ids)) or any(not isinstance(i, str) or not OPT_ID.fullmatch(i) for i in ids):
            errs.append(f'{tag}: option, row, column, group and region ids must be distinct lower-case ids')
        rbo = it['rationale_by_option']
        need = [i for i in ids if not (t in ('matrix_mc', 'matrix_mr') and i in _ids(it['layout'].get('columns', [])))
                and not (t == 'mr_grouping' and i in [g.get('id') for g in it['layout'].get('groups', [])])]
        if not isinstance(rbo, dict) or set(rbo) != set(need) or any(not _str(v) for v in rbo.values()):
            errs.append(f'{tag}: rationale_by_option needs a rationale for each of {need} and nothing else')
        if exam == 'PN':
            warns += _pn_scope(it, tag)
    refs = _refs(it, errs, tag)
    ns = it['number_sources']
    if not isinstance(ns, list) or any(
            not isinstance(n, dict) or set(n) != {'value', 'refs'} or not _str(n.get('value')) or
            not isinstance(n.get('refs'), list) or not n['refs'] or
            any(not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(refs) for i in n['refs'])
            for n in ns):
        errs.append(f'{tag}: number_sources is a list of {{"value", "refs": [reference indexes]}}')
    _status(it, errs, tag)
    _people(it['author_id'], errs, tag)
    _flags(it, errs, tag)
    if not case_item:
        errs += check_numbers(it)
    return errs, warns


def _keyed_text(it):
    lay, key, t = it['layout'], it['key'], it['item_type']
    out = []
    if t in ('mc', 'sata', 'select_n', 'ordered_response'):
        keyed = [key.get('correct')] if t == 'mc' else (key.get('correct') or key.get('sequence') or [])
        out = [o['text'] for o in lay.get('options', []) if o['id'] in keyed]
    elif t == 'bowtie':
        keyed = set(key.get('actions') or [])
        out = [o['text'] for o in lay.get('actions', []) if o['id'] in keyed]
    return out


def _pn_scope(it, tag):
    words = [w for w in PN_SCOPE_WORDS for txt in _keyed_text(it) if w in txt.lower()]
    return [f'{tag}: PN key uses "{w}": re-read it for LPN/VN scope (collect data, reinforce, contribute, '
            'recognize and report)' for w in dict.fromkeys(words)]


def check_case(c):
    """Schema checks for one case study on its own. Returns errors."""
    if not isinstance(c, dict):
        return ['a case study is not a JSON object']
    tag = c.get('case_id') or '(no case_id)'
    if set(c) != set(CASE_KEYS):
        return [f'{tag}: case keys must be exactly {", ".join(CASE_KEYS)}']
    errs = []
    if not json.dumps(c, ensure_ascii=False).isascii():
        errs.append(f'{tag}: must be plain ASCII')
    m = CASE_ID.fullmatch(c['case_id']) if isinstance(c['case_id'], str) else None
    if not m or m.group(1) != c['exam']:
        errs.append(f'{tag}: case_id must look like RN-CS-001 or PN-CS-001 and match exam')
        return errs
    for k in ('title', 'setting', 'client_summary'):
        if not _str(c[k]):
            errs.append(f'{tag}: {k} is required')
    tags = c['client_need_tags']
    if not isinstance(tags, list) or not tags or not set(tags) <= set(CLIENT_NEEDS[c['exam']]):
        errs.append(f'{tag}: client_need_tags lists 1+ client need codes for {c["exam"]}')
    if c['item_ids'] != [f'{c["case_id"]}-{n}' for n in range(1, 7)]:
        errs.append(f'{tag}: item_ids must be {c["case_id"]}-1 to {c["case_id"]}-6')
    _check_tabs(c['tabs'], errs, tag)
    _refs(c, errs, tag)
    _status(c, errs, tag)
    _people(c['author_id'], errs, tag)
    _flags(c, errs, tag)
    return errs


def check_links(items, cases):
    """Checks that need items and cases together: each case has its six items, each case item has its case,
    exams agree, exhibit_refs point at real tab versions and never go back a version, numbers in case items
    are covered, and a published case has only published items. Returns errors."""
    errs = []
    by_case = {c['case_id']: c for c in cases if isinstance(c, dict) and 'case_id' in c}
    by_item = {it['item_id']: it for it in items if isinstance(it, dict) and 'item_id' in it}
    for it in by_item.values():
        cid = it.get('case_id')
        if cid is not None and cid not in by_case:
            errs.append(f'{it["item_id"]}: its case study {cid} is missing')
    for cid, c in by_case.items():
        tag_versions = set()
        try:
            tag_versions = {(t['tab'], t['version']) for t in c['tabs']}
        except (TypeError, KeyError):
            pass
        last = {}
        for iid in c.get('item_ids') or []:
            it = by_item.get(iid)
            if not it:
                errs.append(f'{cid}: item {iid} is missing')
                continue
            if it.get('exam') != c.get('exam'):
                errs.append(f'{iid}: exam must match its case study {cid}')
            for r in it.get('exhibit_refs') or []:
                if not isinstance(r, dict):
                    continue
                if (r.get('tab'), r.get('version')) not in tag_versions:
                    errs.append(f'{iid}: exhibit_refs names {r.get("tab")} v{r.get("version")}, not in {cid}')
                elif r['version'] < last.get(r['tab'], 0):
                    errs.append(f'{iid}: {r["tab"]} goes back to v{r["version"]}; a case only moves forward')
                else:
                    last[r['tab']] = r['version']
            errs += check_numbers(it, c)
            if c.get('status') == 'published' and it.get('status') != 'published':
                errs.append(f'{cid}: a published case study needs all six items published ({iid} is not)')
    return errs


def check_bank(items, cases):
    """Every check for a whole bank or file. Returns (errors, warnings)."""
    errs, warns = [], []
    seen = set()
    for it in items:
        e, w = check_item(it)
        errs += e
        warns += w
        iid = it.get('item_id') if isinstance(it, dict) else None
        if iid in seen:
            errs.append(f'{iid}: duplicate item_id')
        seen.add(iid)
    cseen = set()
    for c in cases:
        errs += check_case(c)
        cid = c.get('case_id') if isinstance(c, dict) else None
        if cid in cseen:
            errs.append(f'{cid}: duplicate case_id')
        cseen.add(cid)
    if not errs:
        errs += check_links(items, cases)
    return errs, warns


def missing_images(items, image_dir):
    """Hot spot images that are not in site/src/q-img/ (image_dir). Returns errors."""
    import os
    return [f'{it["item_id"]}: image site/src/q-img/{it["layout"]["image"]} is missing' for it in items
            if isinstance(it, dict) and it.get('item_type') == 'hotspot_image' and isinstance(it.get('layout'), dict)
            and isinstance(it['layout'].get('image'), str)
            and not os.path.isfile(os.path.join(image_dir, it['layout']['image']))]


def published(items, cases, exam):
    """What the site may show for one exam: published standalone items, and published case studies whose six
    items are all published (check_bank already refuses anything else). Returns (items, cases)."""
    pub_items = [it for it in items if it['exam'] == exam and it['status'] == 'published']
    pub_cases = [c for c in cases if c['exam'] == exam and c['status'] == 'published']
    live_cases = {c['case_id'] for c in pub_cases}
    return [it for it in pub_items if it['case_id'] is None or it['case_id'] in live_cases], pub_cases


def load_json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)
