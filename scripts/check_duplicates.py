#!/usr/bin/env python3
"""Scan for duplicate and near-duplicate questions.

Looks at every bank in scripts/banks.py (Life and Health, Property and
Casualty, ...) plus any files in incoming/. State questions are compared
within the same exam and state (LH California and PC California are
separate groups); general questions within the same exam's general bank.

  - Exact duplicates (same question text after normalizing case,
    punctuation and spacing) are errors: exit 1.
  - Near duplicates (90%+ similar wording) are warnings only, for a human
    to look at. They don't fail the check.

Flashcard terms and definitions are scanned the same way (scripts/cards.py),
and NCLEX items by stem plus choices (scripts/nclex.py).

Run from the repo root: python3 scripts/check_duplicates.py
"""
import csv
import difflib
import glob
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banks  # noqa: E402
import validate_wave  # noqa: E402
import cards  # noqa: E402
import nclex  # noqa: E402

NEAR = 0.90


def norm(text):
    text = re.sub(r'[^a-z0-9 ]', ' ', text.lower())
    return re.sub(r'\s+', ' ', text).strip()


def load_rows():
    """Return list of (group, id, question, where)."""
    out = []
    for prefix, kind, path in banks.all_banks():
        if not os.path.exists(path):
            continue
        with open(path, newline='', encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                group = f"{prefix} {r.get('State', '') if kind == 'state' else 'GENERAL'}"
                out.append((group, r.get('ID', ''), r.get('Question', ''), path))
    for path in sorted(glob.glob('incoming/*.csv') + glob.glob('incoming/*.xlsx')):
        if banks.is_card_file(path):
            continue
        header, rows = validate_wave.read_wave(path)
        if 'Question' not in header or 'ID' not in header:
            continue
        prefix = banks.exam_for_file(path)
        qi, ii = header.index('Question'), header.index('ID')
        si = header.index('State') if 'State' in header else None
        for r in rows:
            if len(r) > max(qi, ii, si or 0):
                group = f"{prefix} {r[si] if si is not None else 'GENERAL'}"
                out.append((group, r[ii], r[qi], path))
    return out


def main():
    groups = defaultdict(list)
    for g, qid, q, where in load_rows():
        groups[g].append((qid, norm(q), where))

    errors, warnings = [], []
    for g, items in groups.items():
        seen = {}
        for qid, nq, where in items:
            if nq in seen:
                errors.append(f'{g}: {qid} is an exact duplicate of {seen[nq]}')
            else:
                seen[nq] = qid
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                a, b = items[i], items[j]
                if a[1] == b[1]:
                    continue
                sm = difflib.SequenceMatcher(None, a[1], b[1])
                if sm.real_quick_ratio() < NEAR or sm.quick_ratio() < NEAR:
                    continue
                ratio = sm.ratio()
                if ratio >= NEAR:
                    warnings.append(f'{g}: {a[0]} and {b[0]} are {ratio:.0%} similar')

    c_err, c_warn = cards.duplicate_scan()  # flashcard banks and FC_ files
    errors += ['cards ' + e for e in c_err]
    warnings += ['cards ' + w for w in c_warn]
    n_err, n_warn = nclex.duplicate_scan()  # NCLEX JSON banks and batches (#1563)
    errors += n_err
    warnings += n_warn
    for w in warnings:
        print('WARNING', w)
    for e in errors:
        print('ERROR  ', e)
    print(f'{len(errors)} exact duplicate(s), {len(warnings)} near-duplicate warning(s).')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
