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
from state_applicability import fingerprint, validate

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


if __name__ == '__main__':
    unittest.main()
