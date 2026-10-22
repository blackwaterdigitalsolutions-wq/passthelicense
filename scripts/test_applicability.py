"""Validate sidecar evidence and detect stale classifications before deployment."""
import copy
import csv
import glob
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site'))
from state_applicability import fingerprint, validate, coverage

FAMILIES = {'LH': ['Life', 'Health'], 'PC': ['Property', 'Casualty']}


class Applicability(unittest.TestCase):
    def setUp(self):
        self.rows = {}
        for name in glob.glob(str(ROOT / 'site/data/*_State_Questions.csv')):
            with open(name, encoding='utf-8-sig') as f:
                self.rows.update({r['ID']: r for r in csv.DictReader(f)})
        self.entries = json.loads((ROOT / 'site/data/state_applicability.json').read_text())

    def test_live_metadata(self):
        validate(self.entries, self.rows, FAMILIES)
        self.assertEqual(self.entries['CA-025']['lines'], ['Health'])
        self.assertEqual(self.entries['CA-003']['lines'], ['Life', 'Health'])

    def test_changes_need_review(self):
        rows = copy.deepcopy(self.rows)
        rows['CA-025']['Explanation'] += ' changed'
        with self.assertRaisesRegex(ValueError, 'Re-review'):
            validate(self.entries, rows, FAMILIES)
        rows = copy.deepcopy(self.rows)
        rows['CA-025']['Reviewed'] = 'yes'
        self.assertEqual(fingerprint(rows['CA-025']), fingerprint(self.rows['CA-025']))

    def test_bad_metadata(self):
        for key, value in [('lines', ['Property']), ('url', 'https://example.com'), ('reviewed', '')]:
            entries = copy.deepcopy(self.entries)
            entries['CA-025'][key] = value
            with self.assertRaises(ValueError):
                validate(entries, self.rows, FAMILIES)
        with self.assertRaisesRegex(ValueError, 'not in state banks'):
            validate({'MISSING': {}}, self.rows, FAMILIES)

    def test_coverage_counts_shared_unknown_and_hidden(self):
        rows = {k: copy.deepcopy(self.rows[k]) for k in ('TX-001', 'TX-005', 'TX-016', 'TX-003', 'PC-TX-001')}
        entries = {k: self.entries[k] for k in rows if k in self.entries}
        groups = coverage(entries, rows, FAMILIES)
        lh = next(g for g in groups if g['family'] == 'LH')
        self.assertEqual((lh['reviewed'], lh['total']), (3, 4))
        self.assertEqual(lh['lines'], {'Life': 2, 'Health': 2})
        self.assertEqual(lh['unclassified'], ['TX-003'])
        self.assertEqual(next(g for g in groups if g['family'] == 'PC')['lines'], {'Property': 1, 'Casualty': 1})
        # A hidden row must not increase eligible or backlog counts.
        rows['TX-003']['Source Type'] = 'Secondary - pending review'
        lh = next(g for g in coverage(entries, rows, FAMILIES) if g['family'] == 'LH')
        self.assertEqual((lh['reviewed'], lh['total'], lh['unclassified']), (3, 3, []))

    def test_new_wave_backlog_and_stale_evidence(self):
        before = coverage(self.entries, self.rows, FAMILIES)
        rows = copy.deepcopy(self.rows)
        rows['TX-999'] = dict(rows['TX-003'], ID='TX-999')
        after = coverage(self.entries, rows, FAMILIES)
        a = next(g for g in before if g['family'] == 'LH' and g['state'] == 'TX')
        b = next(g for g in after if g['family'] == 'LH' and g['state'] == 'TX')
        self.assertEqual(b['total'], a['total'] + 1)
        self.assertEqual(b['reviewed'], a['reviewed'])
        self.assertIn('TX-999', b['unclassified'])
        rows['TX-001']['Question'] += ' edited'
        with self.assertRaisesRegex(ValueError, 'Re-review'):
            coverage(self.entries, rows, FAMILIES)


if __name__ == '__main__':
    unittest.main()

