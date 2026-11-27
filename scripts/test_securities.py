"""Series 6 pipeline regressions. All sample questions stay in temporary directories."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import banks
import merge_wave
import validate_wave as validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site'))
import securities


def rows(prefix='S6', line='Series 6', sections=None):
    out = []
    for section, count in (sections or [('F1', 12), ('F2', 8), ('F3', 25), ('F4', 5)]):
        for _ in range(count):
            n = len(out) + 1
            out.append(dict(zip(banks.SECURITIES_HEADERS, [
                f'{prefix}-{n:03d}', '1', line, section, f'Test fixture {n}?',
                'One', 'Two', 'Six', 'Ten', 'A', 'Temporary test explanation.',
                'FINRA fixture citation', 'https://www.finra.org/rules-guidance/rulebooks/finra-rules/2210',
                'Regulation'])))
    return out


def write_csv(path, items, reviewed=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=banks.SECURITIES_HEADERS + (['Reviewed'] if reviewed else []))
        writer.writeheader()
        writer.writerows(items)


def disable_cheat_sheets(target):
    """Keep production card IDs out of fixtures that use synthetic cards."""
    (Path(target) / 'site/content/cheat_sheets.json').write_text('{}\n')


def browser_fixture(target):
    """Build a complete site with clearly synthetic rows, outside the working repo."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    disable_cheat_sheets(target)
    config = target / 'site/content/exams.json'
    data = json.loads(config.read_text())
    for definition in data['securities_defs']:
        definition['live'] = True
        definition['flashcards_live'] = True
    config.write_text(json.dumps(data))
    write_csv(target / 'site/data/S6_Bank.csv', rows())
    sie_rows = rows('SIE', 'SIE', [('1', 12), ('2', 33), ('3', 23), ('4', 7)])
    for row in sie_rows:
        row['Explanation'] = f'Fixture section {row["Section"]} term is used in this synthetic explanation.'
    write_csv(target / 'site/data/SIE_Bank.csv', sie_rows)
    s7_rows = rows('S7', 'Series 7', [('F1', 9), ('F2', 11), ('F3', 91), ('F4', 14)])
    for row in s7_rows:
        row['Explanation'] = f'Fixture section {row["Section"][1:]} term is used in this synthetic explanation.'
    write_csv(target / 'site/data/S7_Bank.csv', s7_rows)
    with (target / 'site/data/SEC_Cards.csv').open('w', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=banks.CARD_SEC_HEADERS)
        writer.writeheader()
        for n in range(1, 5):
            writer.writerow({'ID': f'FC-SEC-{n:03d}', 'Exams': f'SIE={n}; S6=F{n}; S7=F{n}',
                             'Term': f'Fixture section {n} term', 'Definition': f'Synthetic section {n} definition.',
                             'Also Known As': f'Fixture alias {n}', 'Related': '', 'Source': 'FINRA fixture',
                             'Source URL': 'https://www.finra.org', 'Source Type': 'Official guidance'})
    subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
    return target / 'site/dist'


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.path = Path('incoming/S6_Batch_1.csv')

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def validate(self, items):
        write_csv(self.path, items, reviewed=True)
        validator.errors = []
        validator.validate(str(self.path))
        return validator.errors

    def test_merge_preserves_sources_and_sequence(self):
        self.assertEqual(self.validate(rows()), [])
        ok, info = merge_wave.merge_one(str(self.path))
        self.assertTrue(ok, info)
        qb = Path('question-bank/S6_Bank.csv')
        self.assertEqual(qb.read_bytes(), Path('site/data/S6_Bank.csv').read_bytes())
        with qb.open() as fh:
            merged = list(csv.DictReader(fh))
        self.assertEqual(merged, rows())
        self.assertEqual(validator.load_bank('S6', 'general')[1], {'S6': 50})
        self.assertTrue(Path('question-bank/waves-archive/S6_Batch_1.csv').exists())
        self.assertTrue(any('duplicate ID' in e for e in self.validate(rows())))

    def test_rejects_bad_function_source_id_batch_and_review(self):
        for column, value in [('Section', 'F5'), ('Source', ''), ('Source URL', 'javascript:alert(1)'),
                              ('Source Type', ''), ('ID', 'L-001'), ('ID', 'S6-002'),
                              ('Batch', '2'), ('Reviewed', 'yes')]:
            with self.subTest(column=column, value=value):
                sample = rows()
                sample[0][column] = value
                self.assertTrue(self.validate(sample))

    def test_secondary_hidden_and_no_insurance_bank(self):
        sample = rows()
        sample[0]['Source Type'] = 'Secondary - needs verification'
        self.assertEqual(self.validate(sample), [])
        definition = json.loads((ROOT / 'site/content/exams.json').read_text())['securities_defs'][0]
        write_csv(Path('S6_Bank.csv'), sample)
        live = securities.load_bank('.', definition)
        self.assertEqual(len(live), 49)
        self.assertNotIn('S6-001', [q['id'] for q in live])
        self.assertEqual([(k, p) for p, k, _ in banks.all_banks() if p == 'S6'], [('general', 'S6')])

    def test_wrong_headers_and_filename(self):
        self.validate(rows())
        other = Path('incoming/S6_General_1.csv')
        self.path.rename(other)
        validator.errors = []
        validator.validate(str(other))
        self.assertTrue(validator.errors)
        write_csv(self.path, rows())  # canonical headers omit Reviewed; invalid incoming
        validator.errors = []
        validator.validate(str(self.path))
        self.assertTrue(validator.errors)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--browser-fixture':
        print(browser_fixture(sys.argv[2]))
    else:
        unittest.main()
