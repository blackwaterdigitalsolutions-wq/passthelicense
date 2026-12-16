#!/usr/bin/env python3
"""Flashcard files: validate, scan for duplicates, and merge (issue #450).

Card files live in incoming/ next to question files but always start with
"FC_" (see scripts/banks.py for the deck registry):

  General deck batch N   FC_LH_N.csv / FC_PC_N.csv    branch fc-lh-N / fc-pc-N
  Securities batch N     FC_SEC_N.csv                 branch fc-sec-N
  Real estate batch N    FC_RE_N.csv                  branch fc-re-N
  Driver permit batch N  FC_DP_N.csv                  branch fc-dp-N
  CDL batch N            FC_CDL_N.csv                 branch fc-cdl-N
  NMLS batch N           FC_MLO_N.csv                 branch fc-mlo-N
  PTCB batch N           FC_PTCB_N.csv                branch fc-ptcb-N
  NCLEX batch N          FC_RN_N.csv / FC_PN_N.csv    branch fc-nclex-N (both files in one PR)
  State deck wave N      FC_LH_Wave_N_<ST-ST>.csv     branch fc-lh-wave-N-<ST-ST>
                         FC_PC_Wave_N_<ST-ST>.csv     branch fc-pc-wave-N-<ST-ST>

validate_wave.py, check_duplicates.py and merge_wave.py hand card files to
this module, so the usual commands and CI cover cards too. Full rules:
docs/workflow/flashcards.md.

Run directly for a card-only check:  python3 scripts/cards.py
"""
import csv
import difflib
import glob
import os
import re
import shutil
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banks  # noqa: E402

ARCHIVE = 'question-bank/waves-archive'
DEF_TARGET = 160   # characters: warn above this
DEF_MAX = 240      # characters: hard cap, fits the 8-per-sheet printed card
TERM_MAX = 60
BATCH_MIN, BATCH_MAX = 30, 70   # general batches aim for about 50 cards
NEAR_TERM = 0.90
NEAR_DEF = 0.85

NAME_GENERAL = re.compile(r'^FC_(LH|PC|SEC|RE|DP|CDL|MLO|PTCB|RN|PN)_([1-9]\d*)\.csv$')
NAME_STATE = re.compile(r'^FC_(LH|PC|RE|DP)_Wave_([1-9]\d*)_([A-Z]{2}(?:-[A-Z]{2})*)\.csv$')

errors = []
warnings = []
_running_names = {}
_running_max = {}   # (bank path, key) -> highest number claimed in this run


def err(path, msg):
    errors.append(f'{path}: {msg}')


def warn(path, msg):
    warnings.append(f'{path}: {msg}')


def norm(text):
    text = re.sub(r'[^a-z0-9 ]', ' ', (text or '').lower())
    return re.sub(r'\s+', ' ', text).strip()


def aliases(cell):
    return [a.strip() for a in (cell or '').split(';') if a.strip()]


# Sentence ends, skipping abbreviations like "W. Va.", "U.S." and "e.g."
SENTENCE_END = re.compile(r'(?<!\b[A-Za-z])(?<!\b[A-Z][a-z])(?<!\.[A-Za-z])[.!?](?=\s|$)')


def sentence_count(text):
    return len(SENTENCE_END.findall(text or ''))


def is_ascii(s):
    try:
        s.encode('ascii')
        return True
    except UnicodeEncodeError:
        return False


def parse_name(path):
    """(deck, kind, batch or wave number, states or None), or None if the name is wrong."""
    name = os.path.basename(path)
    m = NAME_GENERAL.match(name)
    if m:
        return m.group(1), 'general', int(m.group(2)), None
    m = NAME_STATE.match(name)
    if m:
        return m.group(1), 'state', int(m.group(2)), m.group(3).split('-')
    return None


def headers_for(deck, kind, images=None):
    """Bank headers for a deck. Image decks (#1226) end with Image, Image Alt; pass images=False for the
    shorter header a card file without images may use."""
    if kind == 'state':
        base = banks.CARD_STATE_HEADERS
    else:
        base = banks.CARD_SEC_HEADERS if deck == 'SEC' else banks.CARD_GENERAL_HEADERS
    if images is None:
        images = deck_has_images(deck)
    return base + banks.DP_IMAGE_HEADERS if images else base


def deck_has_images(deck):
    return bool(banks.CARD_DECKS.get(deck, {}).get('images'))


# Card images (#1226) follow the question image rules (#1164): a lower-case file in site/src/q-img/,
# alt text required, 100 KB cap.
IMAGE_DIR = 'site/src/q-img'
IMAGE_NAME = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\.(?:svg|png|webp)$')
IMAGE_MAX_BYTES = 100 * 1024


def check_image(path, tag, q):
    img, alt = q.get('Image', '').strip(), q.get('Image Alt', '').strip()
    if not img and not alt:
        return
    if not img:
        err(path, f'{tag}: Image Alt is set but Image is blank')
        return
    if not IMAGE_NAME.match(img):
        err(path, f'{tag}: Image must be a lower-case file name like stop-sign.svg (svg, png or webp)')
        return
    if not alt:
        err(path, f'{tag}: a card with an Image needs Image Alt text')
    f = os.path.join(IMAGE_DIR, img)
    if not os.path.isfile(f):
        err(path, f'{tag}: image file {IMAGE_DIR}/{img} is missing (add it in the same PR)')
    elif os.path.getsize(f) > IMAGE_MAX_BYTES:
        err(path, f'{tag}: {IMAGE_DIR}/{img} is over {IMAGE_MAX_BYTES // 1024} KB')


def id_pattern(deck, kind):
    """Regex whose group(1) is the sequence key and group(2) the number."""
    if kind == 'state':
        return re.compile(r'^FC-' + deck + r'-([A-Z]{2})-(\d{3})$')
    num = r'(\d{3}|[1-9]\d{3})'   # 001..999, then 1000..9999 (#1696: the SEC deck outgrew 999)
    if deck == 'SEC':
        return re.compile(r'^FC-(SEC)-' + num + '$')
    keys = '|'.join(re.escape(k) for k in banks.CARD_DECKS[deck]['lines'].values())
    return re.compile(r'^FC-(' + keys + r')-' + num + '$')


def id_fmt(deck, kind, key, n):
    if kind == 'state':
        return f'FC-{deck}-{key}-{n:03d}'
    return f'FC-{key}-{n:03d}'


def read_csv(path):
    if not os.path.exists(path):
        return [], []
    with open(path, newline='', encoding='utf-8-sig') as f:
        raw = list(csv.reader(f))
    if not raw:
        return [], []
    header = [c.strip() for c in raw[0]]
    rows = [r for r in raw[1:] if any(c.strip() for c in r)]
    return header, rows


def read_dicts(path):
    header, rows = read_csv(path)
    return [dict(zip(header, r + [''] * (len(header) - len(r)))) for r in rows]


def allowed_topics(deck, kind):
    """Topics a card may use, taken from the matching question bank, so cards
    and practice-test topics always line up. {line: set} for general decks,
    {'*': set} for state decks."""
    exam = banks.CARD_DECKS[deck]['exam']
    if banks.CARD_DECKS[deck].get('ngn'):  # NCLEX (#1599): the item bank is JSON; topics are the client needs
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site'))
        import ngn_items  # noqa: E402
        line = next(iter(banks.CARD_DECKS[deck]['lines']))
        return {line: set(ngn_items.CLIENT_NEEDS[exam].values())}
    if kind == 'state':
        path = banks.bank_paths(exam, 'state')[0]
        return {'*': {r['Topic'].strip() for r in read_dicts(path) if r.get('Topic', '').strip()}}
    out = defaultdict(set)
    for r in read_dicts(banks.bank_paths(exam, 'general')[0]):
        out[r.get('Line', '').strip()].add(r.get('Section', '').strip())
    return out


def allowed_states(deck):
    exam = banks.CARD_DECKS[deck]['exam']
    return {r['State'].strip() for r in read_dicts(banks.bank_paths(exam, 'state')[0])}


def parse_exams(cell):
    """'S6=F3; SIE=2' -> [('S6', 'F3'), ('SIE', '2')]; malformed parts -> (part, None)."""
    out = []
    for part in (cell or '').split(';'):
        part = part.strip()
        if not part:
            continue
        if '=' not in part:
            out.append((part, None))
            continue
        tag, sec = (p.strip() for p in part.split('=', 1))
        out.append((tag, sec or None))
    return out


def deck_rows(deck, kind, extra_paths=()):
    """Bank rows for a deck plus rows from other incoming files of the same deck."""
    rows = read_dicts(banks.card_bank_paths(deck, kind)[0])
    for p in extra_paths:
        rows += read_dicts(p)
    return rows


def reset_validation():
    errors.clear()
    warnings.clear()
    _running_max.clear()
    _running_names.clear()


def file_order(path):
    """Sort question and card batch numbers numerically within each family."""
    parsed = parse_name(path)
    if parsed:
        deck, kind, number, states = parsed
        return (1, deck, kind, number, '-'.join(states or []))
    name = os.path.basename(path)
    batch = re.fullmatch(r'([A-Z0-9]+)_(?:Batch|General)_(\d+)\.csv', name)
    if batch:
        return (0, batch.group(1) + '_N_', int(batch.group(2)))
    return (0, str(path), 0)


def incoming_card_files():
    return sorted((p for p in glob.glob('incoming/*.csv') if banks.is_card_file(p)), key=file_order)


def bank_max(deck, kind):
    rx, out = id_pattern(deck, kind), {}
    for r in read_dicts(banks.card_bank_paths(deck, kind)[0]):
        m = rx.match(r.get('ID', '').strip())
        if m:
            out[m.group(1)] = max(out.get(m.group(1), 0), int(m.group(2)))
    return out


def check_source(path, tag, q, required):
    src, url, st = (q.get(c, '').strip() for c in ('Source', 'Source URL', 'Source Type'))
    if not required and not (src or url or st):
        return
    for col, val in (('Source', src), ('Source URL', url), ('Source Type', st)):
        if not val:
            err(path, f'{tag}: {col} is required' + ('' if required else ' when any source column is filled'))
    allowed = ('Statute', 'Regulation', 'Official guidance', 'State insurance department')
    if st and st not in allowed and not (st.startswith('Secondary - ') and st[12:].strip()):
        err(path, f'{tag}: invalid Source Type')
    if url and not re.match(r'^https://\S+$', url):
        err(path, f'{tag}: Source URL must be a single HTTPS URL')


def validate(path, used_ids=None):
    """Validate one incoming card file. used_ids collects IDs claimed by
    earlier files in the same run."""
    parsed = parse_name(path)
    if not parsed:
        err(path, 'card files must be named FC_LH_N.csv, FC_PC_N.csv, FC_SEC_N.csv, FC_RE_N.csv, FC_DP_N.csv, FC_CDL_N.csv, FC_MLO_N.csv, FC_PTCB_N.csv, FC_RN_N.csv, FC_PN_N.csv, '
                  'FC_LH_Wave_N_<ST-ST>.csv, FC_PC_Wave_N_<ST-ST>.csv, FC_RE_Wave_N_<ST-ST>.csv or FC_DP_Wave_N_<ST-ST>.csv')
        return
    deck, kind, number, file_states = parsed
    expected = headers_for(deck, kind)
    header, rows = read_csv(path)
    if header != expected and not (deck_has_images(deck) and header == headers_for(deck, kind, images=False)):
        err(path, 'headers must be exactly: ' + ', '.join(expected) +
            (' (or the same without Image, Image Alt)' if deck_has_images(deck) else ''))
        return
    if not rows:
        err(path, 'no card rows found')
        return
    if kind == 'general' and not BATCH_MIN <= len(rows) <= BATCH_MAX:
        warn(path, f'{len(rows)} cards; general batches aim for about 50 ({BATCH_MIN}-{BATCH_MAX})')

    rx = id_pattern(deck, kind)
    bank_path = banks.card_bank_paths(deck, kind)[0]
    nxt = bank_max(deck, kind)
    for (bp, key), n in _running_max.items():
        if bp == bank_path:
            nxt[key] = max(nxt.get(key, 0), n)
    taken = {r.get('ID', '').strip() for _, _, p in banks.all_card_banks() for r in read_dicts(p)}
    taken |= used_ids if used_ids is not None else set()

    # Names already used in this deck (bank), keyed per state for state decks.
    def scope(q):
        return q.get('State', '').strip() if kind == 'state' else '*'
    names = defaultdict(dict)   # scope -> normalized name -> owner ID
    bank_rows = read_dicts(bank_path)
    for q in bank_rows:
        for n_ in [q.get('Term', '')] + aliases(q.get('Also Known As')):
            names[scope(q)].setdefault(norm(n_), q.get('ID', ''))
    for (bp, sc, name), owner in _running_names.items():
        if bp == bank_path:
            names[sc].setdefault(name, owner)
    known_terms = {norm(q.get('Term', '')) for q in bank_rows}

    topics = allowed_topics(deck, kind) if deck != 'SEC' else None
    states = allowed_states(deck) if kind == 'state' else None
    lines = banks.CARD_DECKS[deck].get('lines', {})
    seen = set()
    file_rows = []
    for i, r in enumerate(rows, start=2):
        tag = f'row {i}'
        if len(r) != len(header):
            err(path, f'{tag}: must have exactly {len(header)} columns')
            continue
        q = dict(zip(header, (c.strip() for c in r)))
        file_rows.append(q)
        for col in header:
            if not is_ascii(q[col]):
                err(path, f'{tag}: "{col}" has non-ASCII characters')
                break
        qid = q['ID']
        m = rx.match(qid)
        if not m:
            example = id_fmt(deck, kind, 'CA' if kind == 'state' else
                             ('SEC' if deck == 'SEC' else next(iter(lines.values()))), 1)
            err(path, f'{tag}: bad ID "{qid}" (want like {example})')
            continue
        key, n = m.group(1), int(m.group(2))
        if qid in seen or qid in taken:
            err(path, f'{tag}: duplicate ID {qid}')
        seen.add(qid)
        want = nxt.get(key, 0) + 1
        if n != want:
            err(path, f'{tag}: {qid} breaks sequence (next should be {id_fmt(deck, kind, key, want)})')
        else:
            nxt[key] = n

        # Deck-specific columns
        if kind == 'state':
            st = q['State']
            if st != key:
                err(path, f'{tag}: State "{st}" does not match ID {qid}')
            if file_states and st not in file_states:
                err(path, f'{tag}: State {st} is not in the file name ({"-".join(file_states)})')
            if states and st not in states:
                err(path, f'{tag}: State "{st}" has no {banks.CARD_DECKS[deck]["name"]} state questions yet')
            if q['Topic'] not in topics['*']:
                err(path, f'{tag}: Topic "{q["Topic"]}" is not a state topic in the question bank')
        elif deck == 'SEC':
            tags = parse_exams(q['Exams'])
            if not tags:
                err(path, f'{tag}: Exams is empty (want like "S6=F3; SIE=2")')
            for t, sec in tags:
                if t not in banks.SEC_CARD_EXAMS:
                    err(path, f'{tag}: unknown exam "{t}" in Exams ({", ".join(banks.SEC_CARD_EXAMS)})')
                elif not sec:
                    err(path, f'{tag}: exam {t} needs its outline section, like {t}=F1')
                elif not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*', sec):
                    err(path, f'{tag}: malformed outline section for {t}')
                else:
                    secs = banks.card_sections(t)
                    if secs and sec not in secs:
                        err(path, f'{tag}: {t} section must be one of {", ".join(secs)}')
            if len({t for t, _ in tags}) != len(tags):
                err(path, f'{tag}: an exam is listed twice in Exams')
        else:
            line = q['Line']
            if line not in lines:
                err(path, f'{tag}: Line "{line}" is not a {banks.CARD_DECKS[deck]["name"]} line ({", ".join(lines)})')
            else:
                if lines[line] != key:
                    err(path, f'{tag}: {qid} should start with FC-{lines[line]}- for Line {line}')
                if q['Topic'] not in topics.get(line, set()):
                    err(path, f'{tag}: Topic "{q["Topic"]}" is not a {line} topic in the question bank '
                              f'({", ".join(sorted(topics.get(line, [])))})')

        # Term and definition
        term, defn = q['Term'], q['Definition']
        if not norm(term):
            err(path, f'{tag}: Term is empty')
        elif len(term) > TERM_MAX:
            err(path, f'{tag}: Term is longer than {TERM_MAX} characters')
        if not defn:
            err(path, f'{tag}: Definition is empty')
        else:
            if len(defn) > DEF_MAX:
                err(path, f'{tag}: Definition is {len(defn)} characters; maximum is {DEF_MAX}')
            elif len(defn) > DEF_TARGET:
                warn(path, f'{tag}: Definition is {len(defn)} characters; target is under {DEF_TARGET}')
            if sentence_count(defn) > 2:
                warn(path, f'{tag}: Definition looks longer than two sentences')
            if term and (norm(defn) + ' ').startswith(norm(term) + ' '):
                err(path, f'{tag}: Definition must not start by repeating the term')
        own = names[scope(q)]
        for n_ in [term] + aliases(q['Also Known As']):
            k = norm(n_)
            if not k:
                continue
            if k in own and own[k] != qid:
                err(path, f'{tag}: "{n_}" is already used by {own[k]} in this deck')
            own.setdefault(k, qid)
        if norm(term) in {norm(a) for a in aliases(q['Also Known As'])}:
            err(path, f'{tag}: Also Known As repeats the term')
        if kind != 'state':
            known_terms.add(norm(term))

        check_source(path, tag, q, required=(kind == 'state' or deck == 'SEC'))
        if 'Image' in header:
            check_image(path, tag, q)

    # Related must point at terms in this deck (bank or this file). Unknown
    # terms are warnings: the target may land in a later batch, and the site
    # drops links it cannot resolve.
    if 'Related' in header:
        for i, q in enumerate(file_rows, start=2):
            for rel in aliases(q.get('Related')):
                if norm(rel) not in known_terms:
                    warn(path, f'row {i}: Related "{rel}" is not a term in this deck yet')

    for sc, entries in names.items():
        for name, owner in entries.items():
            _running_names[(bank_path, sc, name)] = owner
    for (k, n) in nxt.items():
        _running_max[(bank_path, k)] = max(_running_max.get((bank_path, k), 0), n)
    if used_ids is not None:
        used_ids |= seen


def duplicate_scan():
    """Exact (error) and near (warning) duplicate terms and definitions across
    card banks and incoming card files. Returns (errors, warnings) lists."""
    errs, warns = [], []
    groups = defaultdict(list)   # group -> [(id, term, definition)]
    general_terms = defaultdict(dict)   # deck -> normalized term -> id
    sources = [(d, k, p) for d, k, p in banks.all_card_banks()]
    for p in incoming_card_files():
        parsed = parse_name(p)
        if parsed:
            sources.append((parsed[0], parsed[1], p))
    for deck, kind, path in sources:
        for q in read_dicts(path):
            g = f'{deck} {q.get("State", "") if kind == "state" else "GENERAL"}'
            groups[g].append((q.get('ID', ''), norm(q.get('Term')), norm(q.get('Definition'))))
            if kind == 'general':
                general_terms[deck].setdefault(norm(q.get('Term')), q.get('ID', ''))
    for g, items in groups.items():
        first = {}
        for qid, t, d in items:
            if t in first and first[t] != qid:
                errs.append(f'{g}: {qid} repeats the term of {first[t]}')
            first.setdefault(t, qid)
        for a in range(len(items)):
            for b in range(a + 1, len(items)):
                (ia, ta, da), (ib, tb, db) = items[a], items[b]
                if ta != tb and difflib.SequenceMatcher(None, ta, tb).ratio() >= NEAR_TERM:
                    warns.append(f'{g}: {ia} and {ib} have near-duplicate terms')
                sm = difflib.SequenceMatcher(None, da, db)
                if da and db and sm.real_quick_ratio() >= NEAR_DEF and sm.quick_ratio() >= NEAR_DEF \
                        and sm.ratio() >= NEAR_DEF:
                    warns.append(f'{g}: {ia} and {ib} have {sm.ratio():.0%} similar definitions')
        deck, _, st = g.partition(' ')
        if st != 'GENERAL':
            for qid, t, _ in items:
                if t in general_terms.get(deck, {}):
                    warns.append(f'{g}: {qid} reuses general term {general_terms[deck][t]}; '
                                 'state cards should be state-specific')
    return errs, warns


def append_rows(bank_path, header, rows):
    old_header, existing = read_csv(bank_path)
    out_header = old_header or header
    # A card file may leave off optional bank columns (Image, Image Alt, #1226); those cells stay blank.
    idx = [header.index(c) if c in header else None for c in out_header]
    os.makedirs(os.path.dirname(bank_path), exist_ok=True)
    with open(bank_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(out_header)
        w.writerows(existing)
        w.writerows([[r[i] if i is not None and i < len(r) else '' for i in idx] for r in rows])


def merge_one(path):
    """Validate and merge one card file into both bank copies, then archive it.
    Returns (ok, [messages])."""
    global errors, warnings
    reset_validation()
    validate(path)
    if errors:
        return False, list(errors)
    deck, kind, _, _ = parse_name(path)
    header, rows = read_csv(path)
    for p in banks.card_bank_paths(deck, kind):
        append_rows(p, header, rows)
    os.makedirs(ARCHIVE, exist_ok=True)
    shutil.move(path, os.path.join(ARCHIVE, os.path.basename(path)))
    where = os.path.basename(banks.card_bank_paths(deck, kind)[0])
    if kind == 'state':
        what = 'states: ' + ', '.join(sorted({r[header.index('State')] for r in rows}))
    else:
        what = 'general deck'
    return True, [f'{len(rows)} cards -> {where}, {what}']


def main():
    reset_validation()
    files = incoming_card_files()
    if not files:
        print('No card files in incoming/.')
        return 0
    used = set()
    for p in files:
        validate(p, used_ids=used)
    d_err, d_warn = duplicate_scan()
    for w in warnings + ['duplicates: ' + w for w in d_warn]:
        print('WARNING', w)
    problems = errors + d_err
    if problems:
        print(f'{len(problems)} problem(s) found:')
        for e in problems:
            print('  -', e)
        return 1
    print(f'All {len(files)} card file(s) valid.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
