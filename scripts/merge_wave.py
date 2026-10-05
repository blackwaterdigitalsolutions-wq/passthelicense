#!/usr/bin/env python3
"""Merge validated wave files from incoming/ into the question banks.

For each .xlsx/.csv in incoming/ (sorted):
  1. Validate with the validate_wave rules (headers, ASCII-only, ID format and
     per-state continuity, answer letters, no duplicates, sources present,
     Reviewed empty).
  2. Append rows to question-bank/LH_State_Questions.csv and to
     site/data/LH_State_Questions.csv (the two are kept identical).
  3. Move the wave file to question-bank/waves-archive/.

A wave that fails validation is left in incoming/ untouched and reported.
Prints a per-file summary. Exit 0 if every wave merged, 1 otherwise.
"""
import csv
import glob
import os
import shutil
import sys

import validate_wave

BANK_QB = 'question-bank/LH_State_Questions.csv'
BANK_DATA = 'site/data/LH_State_Questions.csv'
ARCHIVE = 'question-bank/waves-archive'


def append_rows(bank_path, wave_header, rows):
    """Append wave rows to a bank CSV. The bank has no Reviewed column, so map
    wave rows onto the bank's own headers by name."""
    with open(bank_path, newline='', encoding='utf-8-sig') as f:
        rdr = csv.reader(f)
        bank_header = next(rdr, None)
        existing = list(rdr)
    idx = [wave_header.index(c) for c in bank_header]
    mapped = [[r[i] if i < len(r) else '' for i in idx] for r in rows]
    with open(bank_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(bank_header)
        w.writerows(existing)
        w.writerows(mapped)


def merge_one(path):
    validate_wave.errors = []
    bank_ids, bank_max = validate_wave.load_bank()
    validate_wave.validate(path, bank_ids, bank_max)
    if validate_wave.errors:
        return False, validate_wave.errors
    header, rows = validate_wave.read_wave(path)
    append_rows(BANK_QB, header, rows)
    append_rows(BANK_DATA, header, rows)
    os.makedirs(ARCHIVE, exist_ok=True)
    shutil.move(path, os.path.join(ARCHIVE, os.path.basename(path)))
    states = sorted({r[1] for r in rows})
    return True, [f'{len(rows)} questions, states: {", ".join(states)}']


def main():
    waves = sorted(glob.glob('incoming/*.xlsx') + glob.glob('incoming/*.csv'))
    if not waves:
        print('No wave files in incoming/.')
        return 0
    failed = 0
    for w in waves:
        ok, info = merge_one(w)
        if ok:
            print(f'MERGED {w}: {info[0]}')
        else:
            failed += 1
            print(f'FAILED {w}:')
            for e in info:
                print(f'  - {e}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
