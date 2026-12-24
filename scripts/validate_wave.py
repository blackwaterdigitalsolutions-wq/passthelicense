#!/usr/bin/env python3
"""Validate question files in incoming/ (run by GitHub Actions on pull requests).

Handles every exam in scripts/banks.py. The file name picks the exam
(PC_... = Property and Casualty, anything else = Life and Health) and the
header row picks the kind of file:

State wave (e.g. Wave_16_VT-WY-DC.csv, PC_Wave_1_CA-TX-FL.csv):
  ID, State, Topic, Question, Choice A-D, Answer, Explanation, Source,
  Source URL, Source Type, Reviewed
General-bank batch (e.g. PC_General_1.csv):
  ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation, Reviewed

Checks:
  1. Exact headers, in order
  2. ASCII-only content (no smart quotes, em dashes, etc.)
  3. ID format and per-state (or per-Line) continuity against the bank
  4. Answer is one of A/B/C/D
  5. No duplicate IDs (within the file or against the bank)
  6. State waves: Source and Source URL present on every row
     General batches: Line belongs to the exam, ID letter matches the Line,
     Batch is a whole number (and matches N in a _General_N file name)
  7. Reviewed column left empty
  8. Correct choice is the single longest option in at most 35% of rows
     (warn above 30%)
  9. When one choice stands out (over 25 characters and at least 40% longer than every
     other), it is the correct one in at most 40% of those rows (#1796). Fails from 5
     correct standouts up, warns from 2, so a short file is not failed by chance.

Flashcard files (FC_...) are checked by scripts/cards.py, same run.
NCLEX batches (incoming/NCLEX_*.json) are checked by scripts/nclex.py, same run.

Exit 0 = all files valid. Exit 1 = problems, details on stdout.
"""
import csv
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banks  # noqa: E402
import cards  # noqa: E402
import nclex  # noqa: E402

STATE_WAVE_HEADERS = banks.STATE_HEADERS + ['Reviewed']
GENERAL_WAVE_HEADERS = banks.GENERAL_HEADERS + ['Reviewed']
SECURITIES_WAVE_HEADERS = banks.SECURITIES_HEADERS + ['Reviewed']
NASAA_WAVE_HEADERS = banks.NASAA_HEADERS + ['Reviewed']
RE_GENERAL_WAVE_HEADERS = banks.RE_GENERAL_HEADERS + ['Reviewed']
RE_STATE_WAVE_HEADERS = banks.RE_STATE_HEADERS + ['Reviewed']
DP_GENERAL_WAVE_HEADERS = banks.DP_GENERAL_HEADERS + ['Reviewed']
DP_STATE_WAVE_HEADERS = banks.DP_STATE_HEADERS + ['Reviewed']
MLO_GENERAL_WAVE_HEADERS = banks.MLO_GENERAL_HEADERS + ['Reviewed']  # NMLS (#1461): Section plus outline Topic
PTCB_GENERAL_WAVE_HEADERS = banks.PTCB_GENERAL_HEADERS + ['Reviewed']  # PTCB (#1518): same shape as NMLS
IMAGE_NAME = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*\.(?:svg|png|webp)$')
IMAGE_DIR = 'site/src/q-img'  # relative to the repo root, like the bank paths; served from /assets/q-img/ (#1164)
IMAGE_MAX_BYTES = 100 * 1024  # same cap as site/fields.py
# Kept for older callers: the Life and Health state wave header.
EXPECTED_HEADERS = STATE_WAVE_HEADERS
errors = []


def longest_correct(q):
    """Whether the correct option is strictly longer than all three alternatives."""
    answer = q.get('Answer', '').strip()
    if answer not in ('A', 'B', 'C', 'D'):
        return False
    lengths = {letter: len(q.get('Choice ' + letter, '').strip())
               for letter in ('A', 'B', 'C', 'D')}
    return all(lengths[answer] > length for letter, length in lengths.items()
               if letter != answer)


def longest_correct_count(rows):
    """Return (single-longest correct, eligible rows) for parsed question dicts."""
    valid = [q for q in rows if q.get('Answer', '').strip() in ('A', 'B', 'C', 'D')
             and all(q.get('Choice ' + letter, '').strip() for letter in ('A', 'B', 'C', 'D'))]
    return sum(longest_correct(q) for q in valid), len(valid)


def standout(q):
    """The letter of a choice that clearly stands out (over 25 characters and at least 40% longer than every
    other), or None. Test-wise readers pick it without knowing the answer (#1796)."""
    (top, letter), (second, _) = sorted(((len(q.get('Choice ' + k, '').strip()), k) for k in 'ABCD'), reverse=True)[:2]
    return letter if top > 25 and top * 10 >= second * 14 else None


def standout_count(rows):
    """Return (standouts that are correct, rows with a standout) for parsed question dicts."""
    found = [(standout(q), q['Answer'].strip()) for q in rows if q.get('Answer', '').strip() in ('A', 'B', 'C', 'D')
             and all(q.get('Choice ' + letter, '').strip() for letter in ('A', 'B', 'C', 'D')) and standout(q)]
    return sum(letter == answer for letter, answer in found), len(found)


def check_answer_lengths(path, rows):
    right, stand = standout_count(rows)
    if right * 100 > 40 * stand and right >= 2:
        msg = (f'a choice much longer than the others is the correct one in {right} of {stand} rows that have one '
               f'({100 * right / stand:.0f}%)')
        if right >= 5:
            err(path, msg + '; maximum is 40%')
        else:
            print(f'WARNING {path}: {msg}; target is at most 40%')
    longest, total = longest_correct_count(rows)
    if not total:
        return
    share = 100 * longest / total
    msg = f'correct choice is the single longest in {longest}/{total} rows ({share:.1f}%)'
    if longest * 100 > 35 * total:
        err(path, msg + '; maximum is 35%')
    elif longest * 100 > 30 * total:
        print(f'WARNING {path}: {msg}; target is at most 30%')


def err(path, msg):
    errors.append(f'{path}: {msg}')


def is_ascii(s):
    try:
        s.encode('ascii')
        return True
    except (UnicodeEncodeError, AttributeError):
        return False


def read_wave(path):
    """Return (header, rows) as lists of strings."""
    if path.endswith('.xlsx'):
        from openpyxl import load_workbook
        wb = load_workbook(path, read_only=True, data_only=True)
        ws = wb.active
        raw = list(ws.iter_rows(values_only=True))
        if not raw:
            return [], []
        header = [str(c).strip() if c is not None else '' for c in raw[0]]
        rows = []
        for r in raw[1:]:
            cells = [str(c).strip() if c is not None else '' for c in r]
            if any(cells):
                rows.append(cells)
        return header, rows
    with open(path, newline='', encoding='utf-8-sig') as f:
        raw = list(csv.reader(f))
    if not raw:
        return [], []
    header = [c.strip() for c in raw[0]]
    rows = [r for r in raw[1:] if any(c.strip() for c in r)]
    return header, rows


def kind_of(header):
    """'state', 'general', or None from a file's header row."""
    if header in (STATE_WAVE_HEADERS, RE_STATE_WAVE_HEADERS, DP_STATE_WAVE_HEADERS):
        return 'state'
    if header in (GENERAL_WAVE_HEADERS, SECURITIES_WAVE_HEADERS, NASAA_WAVE_HEADERS, RE_GENERAL_WAVE_HEADERS,
                  DP_GENERAL_WAVE_HEADERS, MLO_GENERAL_WAVE_HEADERS, PTCB_GENERAL_WAVE_HEADERS):
        return 'general'
    return None


def load_bank(prefix='LH', kind='state'):
    """Return (set_of_ids, dict key -> max_number) for one bank.
    The key is the state code for state banks and the ID letter for general banks."""
    ids, maxn = set(), {}
    path = banks.bank_paths(prefix, kind)[0]
    rx = banks.EXAMS[prefix]['state_id'] if kind == 'state' else banks.EXAMS[prefix].get('general_id', banks.GENERAL_ID)
    if not os.path.exists(path):
        return ids, maxn
    with open(path, newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            qid = (row.get('ID') or '').strip()
            ids.add(qid)
            m = rx.match(qid)
            if m:
                k, n = m.group(1), int(m.group(2))
                maxn[k] = max(maxn.get(k, 0), n)
    return ids, maxn


def all_ids():
    """Every ID in every bank, so no ID is ever reused across exams."""
    out = set()
    for prefix, kind, _ in banks.all_banks():
        out |= load_bank(prefix, kind)[0]
    return out


def check_common(path, tag, q, cols):
    if q['Answer'].strip() not in ('A', 'B', 'C', 'D'):
        err(path, f'{tag}: Answer must be A, B, C, or D')
    for col in ('Question', 'Choice A', 'Choice B', 'Choice C', 'Choice D', 'Explanation'):
        if not q[col].strip():
            err(path, f'{tag}: "{col}" is empty')
    for col in cols:
        if not is_ascii(q[col]):
            err(path, f'{tag}: "{col}" has non-ASCII characters')
            break
    if q['Reviewed'].strip():
        err(path, f'{tag}: Reviewed column must be left empty')


def check_image(path, tag, q):
    """Optional question image (#1163, #1164): a plain file name, and alt text whenever an image is set."""
    img, alt = q.get('Image', '').strip(), q.get('Image Alt', '').strip()
    if img and not IMAGE_NAME.match(img):
        err(path, f'{tag}: Image must be a lower-case file name like stop-sign.svg (svg, png or webp)')
    if img and not alt:
        err(path, f'{tag}: a row with an Image needs Image Alt text')
    if alt and not img:
        err(path, f'{tag}: Image Alt is set but Image is blank')
    if img and IMAGE_NAME.match(img):
        f = os.path.join(IMAGE_DIR, img)
        if not os.path.isfile(f):
            err(path, f'{tag}: image file {IMAGE_DIR}/{img} is missing (add it in the same PR)')
        elif os.path.getsize(f) > IMAGE_MAX_BYTES:
            err(path, f'{tag}: {IMAGE_DIR}/{img} is over {IMAGE_MAX_BYTES // 1024} KB')
    if alt and not alt.isascii():
        err(path, f'{tag}: Image Alt must be plain ASCII')


# Highest ID number per (bank prefix, kind, key) seen in earlier files of this run.
RUN_MAX = {}


def validate(path, bank_ids=None, bank_max=None, used_ids=None):
    """Validate one incoming file. bank_ids/bank_max are optional overrides
    (older callers passed the Life and Health state bank); by default the
    right bank is loaded from the file name and header. used_ids collects IDs
    already claimed by earlier files in the same run."""
    header, rows = read_wave(path)
    kind = kind_of(header)
    if kind is None:
        err(path, 'headers must be exactly: ' + ', '.join(STATE_WAVE_HEADERS)
            + '  (state wave)  OR  ' + ', '.join(GENERAL_WAVE_HEADERS) + '  (general-bank batch)')
        return
    if not rows:
        err(path, 'no question rows found')
        return
    try:
        prefix = banks.exam_for_file(path)
    except ValueError as exc:
        err(path, str(exc))
        return
    exam = banks.EXAMS[prefix]
    name = os.path.basename(path)
    custom = exam.get('headers') if kind == 'general' else exam.get('state_headers')
    sourced = bool(custom)
    expected = custom + ['Reviewed'] if sourced else (STATE_WAVE_HEADERS if kind == 'state' else GENERAL_WAVE_HEADERS)
    if header != expected:
        err(path, 'headers for this exam must be exactly: ' + ', '.join(expected))
        return
    name_rx = exam.get('state_file' if kind == 'state' else 'general_file', prefix + r'_Batch_[1-9]\d*\.csv')
    if sourced and not re.fullmatch(name_rx, name):
        err(path, f'{exam["name"]} {kind} files must match {name_rx}' if 'general_file' in exam
            else f'securities batches must be named {prefix}_Batch_N.csv')
    if kind == 'general' and not sourced and '_General_' not in name:
        err(path, f'general-bank batches must be named {prefix}_General_N.csv')
    if kind == 'state' and '_General_' in name:
        err(path, 'a _General_ file must use the general-bank headers')
    if bank_ids is None or bank_max is None:
        bank_ids, bank_max = load_bank(prefix, kind)
    taken = all_ids() | set(bank_ids) | (used_ids if used_ids is not None else set())
    seen = set()
    nxt = dict(bank_max)
    # Continue numbering from earlier incoming files for the same bank in this run,
    # so a batch stacked on an unmerged batch (RE_General_1 then _2) validates.
    for k, v in (RUN_MAX.get((prefix, kind), {}) if used_ids is not None else {}).items():
        nxt[k] = max(nxt.get(k, 0), v)
    width = len(header)
    m_batch = re.search(r'_(?:General|Batch)_(\d+)', name)
    m_wave = re.match(r'^[A-Z]+_Wave_\d+_([A-Z]{2}(?:-[A-Z]{2})*)\.csv$', name) if kind == 'state' and sourced else None
    wave_states = set(m_wave.group(1).split('-')) if m_wave else None
    # Reserved ID blocks (PTCB #1519-#1528): batch N numbers from (N-1)*block + 1 whatever the bank or other
    # incoming files hold, so batches built in parallel off main validate and merge in any order.
    block = exam.get('id_block') if kind == 'general' and m_batch else None
    block_end = None
    if block:
        start = (int(m_batch.group(1)) - 1) * block
        block_end = min(start + block, 999)  # three-digit IDs: the last block stops at 999
        key0 = next(iter(exam['lines'].values()))
        nxt = {key0: start}
        if start >= 999:
            err(path, f'{exam["name"]} batch {m_batch.group(1)} has no ID block (IDs stop at 999, so batches 1-'
                      f'{-(-999 // block)} only)')
    length_rows = []
    for i, r in enumerate(rows, start=2):
        tag = f'row {i}'
        if sourced and len(r) != width:
            err(path, f'{tag}: must have exactly {width} columns')
            continue
        if len(r) < width:
            err(path, f'{tag}: only {len(r)} columns, need {width}')
            continue
        q = dict(zip(header, r))
        length_rows.append(q)
        qid = q['ID'].strip()
        if kind == 'state':
            m = exam['state_id'].match(qid)
            if not m:
                err(path, f'{tag}: bad ID "{qid}" (want like {exam["state_id_example"]})')
                continue
            key, n = m.group(1), int(m.group(2))
            if q['State'].strip() != key:
                err(path, f'{tag}: State "{q["State"].strip()}" does not match ID {qid}')
            if wave_states is not None and key not in wave_states:
                err(path, f'{tag}: state {key} is not in the file name ({"-".join(sorted(wave_states))})')
            for col in ('Source', 'Source URL'):
                if not q[col].strip():
                    err(path, f'{tag}: "{col}" is empty')
            want_fmt = lambda k, w: exam['state_id_fmt'].format(st=k, n=w)
        else:
            m = exam.get('general_id', banks.GENERAL_ID).match(qid)
            if not m:
                err(path, f'{tag}: bad ID "{qid}" (want like {next(iter(exam["lines"].values()))}-001)')
                continue
            key, n = m.group(1), int(m.group(2))
            line = q['Line'].strip()
            if line not in exam['lines']:
                err(path, f'{tag}: Line "{line}" is not a {exam["name"]} line '
                          f'({", ".join(exam["lines"])})')
            elif exam['lines'][line] != key:
                err(path, f'{tag}: {qid} should start with {exam["lines"][line]}- for Line {line}')
            if not q['Section'].strip():
                err(path, f'{tag}: "Section" is empty')
            b = q['Batch'].strip()
            if not b.isdigit() or int(b) < 1:
                err(path, f'{tag}: Batch must be a whole number')
            elif m_batch and int(b) != int(m_batch.group(1)):
                err(path, f'{tag}: Batch {b} does not match the file name ({m_batch.group(0)})')
            want_fmt = lambda k, w: f'{k}-{w:03d}'
        if qid in seen or qid in taken:
            err(path, f'{tag}: duplicate ID {qid}')
        seen.add(qid)
        want = nxt.get(key, 0) + 1
        if block_end is not None and n > block_end:
            err(path, f'{tag}: {qid} is past this batch\'s ID block (last is {want_fmt(key, block_end)}; '
                      f'a batch holds at most {block} rows)')
        elif n != want:
            err(path, f'{tag}: {qid} breaks sequence (next should be {want_fmt(key, want)})')
        else:
            nxt[key] = n
        if sourced:
            if prefix == 'NASAA':
                try:
                    banks.parse_nasaa_exams(q['Exams'].strip())
                except ValueError as exc:
                    err(path, f'{tag}: {exc}')
            if kind == 'general' and exam.get('sections') and q['Section'].strip() not in exam['sections']:
                err(path, f'{tag}: Section must be one of {exam["sections"]}')
            for col, allowed in exam.get('outline', {}).items():
                val = q[col].strip()
                if kind == 'general' and val not in allowed:
                    err(path, f'{tag}: {col} must be one of {", ".join(allowed)}')
                elif kind == 'state' and val:
                    err(path, f'{tag}: {col} must be blank on state rows')
            topics = exam.get('topics_by_section', {}).get(q['Section'].strip()) if kind == 'general' else None
            if topics is not None and q['Topic'].strip() not in topics:
                err(path, f'{tag}: Topic must be one of {", ".join(topics)} for Section {q["Section"].strip()}')
            text = ' '.join(q.get(c, '') for c in ('Question', 'Choice A', 'Choice B', 'Choice C', 'Choice D',
                                                     'Explanation')).lower()
            for term in exam.get('removed_terms', ()):
                if term in text:
                    err(path, f'{tag}: "{term}" is not on the current outline (removed in 2026, #1518)')
            if exam.get('images'):
                check_image(path, tag, q)
            for col in ('Source', 'Source URL', 'Source Type'):
                if not q[col].strip():
                    err(path, f'{tag}: {col} is required')
            if not re.match(r'^https://[^\s]+$', q['Source URL'].strip()):
                err(path, f'{tag}: Source URL must be an HTTPS URL')
            st = q['Source Type'].strip()
            if st not in ('Statute', 'Regulation', 'Official guidance') and not st.startswith('Secondary - '):
                err(path, f'{tag}: invalid Source Type')
        check_common(path, tag, q, [c for c in header if c != 'Reviewed'])
    check_answer_lengths(path, length_rows)
    if used_ids is not None:
        used_ids |= seen
        run = RUN_MAX.setdefault((prefix, kind), {})
        for k, v in nxt.items():
            run[k] = max(run.get(k, 0), v)


def main():
    errors.clear()
    RUN_MAX.clear()
    cards.reset_validation()
    waves = sorted(glob.glob('incoming/*.xlsx') + glob.glob('incoming/*.csv'), key=cards.file_order)
    # NCLEX JSON batches and the NCLEX banks (#1563): rules in scripts/nclex.py and site/ngn_items.py.
    n_err, n_warn, n_files = nclex.validate_all()
    for w in n_warn:
        print('WARNING', w)
    errors.extend(n_err)
    if not waves and not n_files and not n_err:
        print('No wave files in incoming/ -- nothing to validate.')
        return 0
    used = set()
    card_files = [w for w in waves if banks.is_card_file(w)]
    for w in waves:
        if w not in card_files:
            validate(w, used_ids=used)
    for w in card_files:  # flashcard files (FC_...): rules in scripts/cards.py
        cards.validate(w, used_ids=used)
    for w in cards.warnings:
        print('WARNING', w)
    errors.extend(cards.errors)
    if errors:
        print(f'{len(errors)} problem(s) found:')
        for e in errors:
            print('  -', e)
        return 1
    print(f'All {len(waves) + len(n_files)} wave file(s) valid.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
