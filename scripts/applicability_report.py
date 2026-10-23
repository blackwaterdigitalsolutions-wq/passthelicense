#!/usr/bin/env python3
"""Show the reviewed single-line coverage and remaining live backlog.

Run before/after a wave: python3 scripts/applicability_report.py
Use --state TX, --exam LH, --unclassified or --json to plan a review batch.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site'))
from state_applicability import coverage
from banks import EXAMS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=str.upper)
    parser.add_argument('--exam', choices=EXAMS)
    parser.add_argument('--unclassified', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    rows = {}
    for exam in EXAMS.values():
        if not exam['state_bank']:
            continue  # sourced securities exams (e.g. Series 6) have no state bank
        with (ROOT / 'site/data' / exam['state_bank']).open(encoding='utf-8-sig', newline='') as f:
            rows.update((r['ID'], r) for r in csv.DictReader(f))
    entries = json.loads((ROOT / 'site/data/state_applicability.json').read_text())
    groups = coverage(entries, rows, {key: list(exam['lines']) for key, exam in EXAMS.items()
                                     if exam['state_bank']})
    groups = [g for g in groups if (not args.state or g['state'] == args.state)
              and (not args.exam or g['family'] == args.exam)]
    if args.json:
        print(json.dumps(groups, indent=2))
        return
    for g in groups:
        lines = ', '.join(f'{line}={n}' for line, n in g['lines'].items())
        print(f"{g['family']} {g['state']}: {g['reviewed']}/{g['total']} reviewed; "
              f"{len(g['unclassified'])} unclassified; {lines}")
        if args.unclassified and g['unclassified']:
            print('  ' + ', '.join(g['unclassified']))
    print(f"TOTAL: {sum(g['reviewed'] for g in groups)}/{sum(g['total'] for g in groups)} reviewed; "
          f"{sum(len(g['unclassified']) for g in groups)} unclassified (combined-exam only)")


if __name__ == '__main__':
    main()
