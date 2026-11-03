#!/usr/bin/env python3
"""Plan an existing securities card tag change; --write updates both mirrors for a reviewed PR.

Never import these existing IDs through append-only incoming card batches.
"""
import argparse
import csv
import io
from pathlib import Path
import re
import banks
import cards


def retag(ids, exam, section, write=False):
    if exam not in banks.SEC_CARD_EXAMS or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*', section):
        raise ValueError('Invalid exam or section')
    allowed = banks.EXAMS.get(exam, {}).get('sections')
    if allowed and section not in allowed:
        raise ValueError('Section must be one of ' + ', '.join(allowed))
    paths = [Path(p) for p in banks.card_bank_paths('SEC', 'general')]
    original = paths[0].read_bytes()
    if paths[1].read_bytes() != original:
        raise ValueError('Card bank mirrors differ; reconcile them before retagging')
    reader = csv.DictReader(io.StringIO(original.decode('utf-8-sig')))
    if reader.fieldnames != banks.CARD_SEC_HEADERS:
        raise ValueError('Unexpected securities card headers')
    rows = list(reader)
    if len({r['ID'] for r in rows}) != len(rows):
        raise ValueError('Duplicate card IDs')
    wanted = set(ids)
    if not wanted or not wanted <= {r['ID'] for r in rows}:
        raise ValueError('Every requested ID must already exist')
    changes = []
    for row in rows:
        if row['ID'] not in wanted:
            continue
        tags = cards.parse_exams(row['Exams'])
        if not tags or len(dict(tags)) != len(tags) or any(t not in banks.SEC_CARD_EXAMS or not sec for t, sec in tags):
            raise ValueError('Invalid existing tags for ' + row['ID'])
        before = row['Exams']
        after = [(t, section if t == exam else sec) for t, sec in tags]
        if exam not in dict(tags):
            after.append((exam, section))
        if after != tags:
            row['Exams'] = '; '.join(t + '=' + sec for t, sec in after)
            changes.append((row['ID'], before, row['Exams']))
    if write and changes:
        out = io.StringIO(newline='')
        # Keep the bank's existing line endings so the diff shows only the changed rows.
        eol = '\r\n' if b'\r\n' in original else '\n'
        writer = csv.DictWriter(out, fieldnames=banks.CARD_SEC_HEADERS, lineterminator=eol)
        writer.writeheader()
        writer.writerows(rows)
        payload = out.getvalue().encode('utf-8')
        # Stage both files before replacing either. Commit both together after checks/review.
        temps = [p.with_suffix('.csv.tmp') for p in paths]
        try:
            for p in temps:
                p.write_bytes(payload)
            for temp, path in zip(temps, paths):
                temp.replace(path)
        finally:
            for p in temps:
                p.unlink(missing_ok=True)
    return changes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', action='append', required=True, dest='ids')
    parser.add_argument('--exam', required=True)
    parser.add_argument('--section', required=True)
    parser.add_argument('--write', action='store_true', help='Write both local mirrors; no commit, upload or publication')
    args = parser.parse_args()
    try:
        for qid, old, new in retag(args.ids, args.exam, args.section, args.write):
            print(f'{qid}: {old} -> {new}')
        print('Updated local mirrors.' if args.write else 'Dry run; no files changed. Add --write only for a reviewed PR.')
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc) + '\n')
