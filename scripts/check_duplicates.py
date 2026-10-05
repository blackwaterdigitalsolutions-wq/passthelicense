#!/usr/bin/env python3
"""Scan for duplicate and near-duplicate questions.

Looks at the state bank plus any wave files in incoming/, and compares
questions within the same state. Also scans the general bank.

  - Exact duplicates (same question text after normalizing case,
    punctuation and spacing) are errors: exit 1.
  - Near duplicates (90%+ similar wording) are warnings only, for a human
    to look at. They don't fail the check.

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
import validate_wave  # noqa: E402

NEAR = 0.90


def norm(text):
    text = re.sub(r'[^a-z0-9 ]', ' ', text.lower())
    return re.sub(r'\s+', ' ', text).strip()


def load_rows():
    """Return list of (group, id, question, where)."""
    out = []
    for path, group_col in (('question-bank/LH_State_Questions.csv', 'State'),
                            ('question-bank/LH_General_Bank.csv', None)):
        if not os.path.exists(path):
            continue
        with open(path, newline='', encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                group = r.get(group_col, '') if group_col else 'GENERAL'
                out.append((group, r.get('ID', ''), r.get('Question', ''), path))
    for path in sorted(glob.glob('incoming/*.csv') + glob.glob('incoming/*.xlsx')):
        header, rows = validate_wave.read_wave(path)
        if 'Question' not in header:
            continue
        qi, si, ii = header.index('Question'), header.index('State'), header.index('ID')
        for r in rows:
            if len(r) > max(qi, si, ii):
                out.append((r[si], r[ii], r[qi], path))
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

    for w in warnings:
        print('WARNING', w)
    for e in errors:
        print('ERROR  ', e)
    print(f'{len(errors)} exact duplicate(s), {len(warnings)} near-duplicate warning(s).')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
