#!/usr/bin/env python3
"""Validate question wave files in incoming/ (run by GitHub Actions on push).

Checks every .xlsx/.csv under incoming/:
  1. Exact headers, in order
  2. ASCII-only content (no smart quotes, em dashes, etc.)
  3. ID format ST-000 and per-state continuity against the question bank
  4. Answer is one of A/B/C/D
  5. No duplicate IDs (within the file or against the bank)
  6. Source and Source URL present on every row
  7. Reviewed column left empty

Exit 0 = all waves valid. Exit 1 = problems, details on stdout.
"""
import csv
import glob
import os
import re
import sys

EXPECTED_HEADERS = ['ID', 'State', 'Topic', 'Question', 'Choice A', 'Choice B',
                    'Choice C', 'Choice D', 'Answer', 'Explanation', 'Source',
                    'Source URL', 'Source Type', 'Reviewed']
ID_RE = re.compile(r'^([A-Z]{2})-(\d{3})$')
BANK = 'question-bank/LH_State_Questions.csv'
errors = []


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


def load_bank():
    """Return (set_of_ids, dict state -> max_number)."""
    ids, maxn = set(), {}
    if not os.path.exists(BANK):
        return ids, maxn
    with open(BANK, newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            qid = (row.get('ID') or '').strip()
            ids.add(qid)
            m = ID_RE.match(qid)
            if m:
                st, n = m.group(1), int(m.group(2))
                maxn[st] = max(maxn.get(st, 0), n)
    return ids, maxn


def validate(path, bank_ids, bank_max):
    header, rows = read_wave(path)
    if header != EXPECTED_HEADERS:
        err(path, f'headers must be exactly: {", ".join(EXPECTED_HEADERS)}')
        return
    if not rows:
        err(path, 'no question rows found')
        return
    seen = set()
    # expected next number per state, seeded from the bank
    nxt = dict(bank_max)
    for i, r in enumerate(rows, start=2):
        tag = f'row {i}'
        if len(r) < len(EXPECTED_HEADERS):
            err(path, f'{tag}: only {len(r)} columns, need {len(EXPECTED_HEADERS)}')
            continue
        q = dict(zip(EXPECTED_HEADERS, r))
        qid = q['ID'].strip()
        m = ID_RE.match(qid)
        if not m:
            err(path, f'{tag}: bad ID "{qid}" (want like WA-020)')
            continue
        st, n = m.group(1), int(m.group(2))
        if qid in seen or qid in bank_ids:
            err(path, f'{tag}: duplicate ID {qid}')
        seen.add(qid)
        want = nxt.get(st, 0) + 1
        if n != want:
            err(path, f'{tag}: {qid} breaks sequence for {st} (next should be {st}-{want:03d})')
        else:
            nxt[st] = n
        if q['State'].strip() != st:
            err(path, f'{tag}: State "{q["State"].strip()}" does not match ID prefix {st}')
        if q['Answer'].strip() not in ('A', 'B', 'C', 'D'):
            err(path, f'{tag}: Answer must be A, B, C, or D')
        for col in ('Question', 'Choice A', 'Choice B', 'Choice C', 'Choice D',
                    'Explanation', 'Source', 'Source URL'):
            if not q[col].strip():
                err(path, f'{tag}: "{col}" is empty')
        for col in ('ID', 'State', 'Topic', 'Question', 'Choice A', 'Choice B',
                    'Choice C', 'Choice D', 'Answer', 'Explanation', 'Source',
                    'Source URL', 'Source Type'):
            if not is_ascii(q[col]):
                err(path, f'{tag}: "{col}" has non-ASCII characters')
                break
        if q['Reviewed'].strip():
            err(path, f'{tag}: Reviewed column must be left empty')


def main():
    waves = sorted(glob.glob('incoming/*.xlsx') + glob.glob('incoming/*.csv'))
    if not waves:
        print('No wave files in incoming/ — nothing to validate.')
        return 0
    bank_ids, bank_max = load_bank()
    for w in waves:
        validate(w, bank_ids, bank_max)
    if errors:
        print(f'{len(errors)} problem(s) found:')
        for e in errors:
            print('  -', e)
        return 1
    print(f'All {len(waves)} wave file(s) valid.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
