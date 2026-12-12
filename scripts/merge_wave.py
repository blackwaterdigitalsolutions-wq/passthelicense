#!/usr/bin/env python3
"""Merge validated files from incoming/ into the question banks.

For each .xlsx/.csv in incoming/ (sorted):
  1. Validate with the validate_wave rules. The file name picks the exam
     (PC_... = Property and Casualty, anything else = Life and Health) and
     the header picks state wave vs general-bank batch.
  2. Append the rows to that exam's bank in question-bank/ and in site/data/
     (the two copies are kept identical):
       Life and Health state wave   -> LH_State_Questions.csv
       Life and Health general      -> LH_General_Bank.csv
       P&C state wave (PC_Wave_...) -> PC_State_Questions.csv
       P&C general (PC_General_...) -> PC_General_Bank.csv
       Real estate national (RE_General_N) -> RE_General_Bank.csv
       Real estate state wave (RE_Wave_N_<ST>) -> RE_State_Questions.csv
       Driver permit national (DP_General_N) -> DP_General_Bank.csv
       Driver permit state wave (DP_Wave_N_<ST>) -> DP_State_Questions.csv
       CDL batch (CDL_General_N) -> CDL_General_Bank.csv
       NMLS batch (MLO_Batch_N) -> MLO_General_Bank.csv
       PTCB batch (PTCB_Batch_N) -> PTCB_General_Bank.csv
  3. Move the file to question-bank/waves-archive/.

Flashcard files (FC_...) merge into the card banks the same way, via
scripts/cards.py. NCLEX batches (incoming/NCLEX_*.json) merge into
NCLEX_Items.json and NCLEX_Cases.json via scripts/nclex.py.

A file that fails validation is left in incoming/ untouched and reported.
Prints a per-file summary. Exit 0 if every file merged, 1 otherwise.
"""
import csv
import glob
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banks  # noqa: E402
import validate_wave  # noqa: E402
import cards  # noqa: E402
import nclex  # noqa: E402

ARCHIVE = 'question-bank/waves-archive'


def append_rows(bank_path, wave_header, rows, kind='state', prefix='LH'):
    """Append wave rows to a bank CSV. The bank has no Reviewed column, so map
    wave rows onto the bank's own headers by name. A missing bank is created
    with the standard headers."""
    if os.path.exists(bank_path):
        with open(bank_path, newline='', encoding='utf-8-sig') as f:
            rdr = csv.reader(f)
            bank_header = next(rdr, None)
            existing = list(rdr)
    else:
        bank_header, existing = None, []
    if not bank_header:
        bank_header = (banks.EXAMS[prefix].get('state_headers', banks.STATE_HEADERS) if kind == 'state'
                       else banks.EXAMS[prefix].get('headers', banks.GENERAL_HEADERS))
    idx = [wave_header.index(c) for c in bank_header]
    mapped = [[r[i] if i < len(r) else '' for i in idx] for r in rows]
    os.makedirs(os.path.dirname(bank_path), exist_ok=True)
    with open(bank_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(bank_header)
        w.writerows(existing)
        w.writerows(mapped)


def merge_one(path):
    if banks.is_card_file(path):
        return cards.merge_one(path)
    validate_wave.errors = []
    validate_wave.validate(path)
    if validate_wave.errors:
        return False, validate_wave.errors
    header, rows = validate_wave.read_wave(path)
    kind = validate_wave.kind_of(header)
    prefix = banks.exam_for_file(path)
    qb, data = banks.bank_paths(prefix, kind)
    append_rows(qb, header, rows, kind, prefix)
    append_rows(data, header, rows, kind, prefix)
    os.makedirs(ARCHIVE, exist_ok=True)
    shutil.move(path, os.path.join(ARCHIVE, os.path.basename(path)))
    if kind == 'state':
        groups = sorted({r[header.index('State')] for r in rows})
        what = f'states: {", ".join(groups)}'
    else:
        groups = sorted({r[header.index('Line')] for r in rows})
        what = f'general, lines: {", ".join(groups)}'
    return True, [f'{len(rows)} questions -> {os.path.basename(qb)}, {what}']


def main():
    waves = sorted(glob.glob('incoming/*.xlsx') + glob.glob('incoming/*.csv'), key=cards.file_order)
    waves += nclex.incoming_files()  # NCLEX JSON batches (#1563)
    if not waves:
        print('No wave files in incoming/.')
        return 0
    failed = 0
    for w in waves:
        ok, info = (nclex.merge_one(w) if nclex.is_nclex_file(w) else
                    cards.merge_one(w) if banks.is_card_file(w) else merge_one(w))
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
