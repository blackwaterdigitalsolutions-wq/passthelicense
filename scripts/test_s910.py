"""Series 9 and 10 setup gates (issue #1683, master plan #1682); synthetic questions never enter production banks."""
import csv
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import banks
import cards
import merge_wave
import validate_wave as validator
from test_securities import ROOT, rows, write_csv, disable_cheat_sheets
sys.path.insert(0, str(ROOT / 'site'))
import securities

# FINRA Series 9/10 content outline ((c) 2020): scored items by function, plus unscored pretest items.
OUTLINE = 'https://www.finra.org/sites/default/files/Series_9-10_Outline.pdf'
EXAMS = {
    'S9': {'line': 'Series 9', 'slug': 'series-9', 'facts': (55, 5, 90, 70),
           'sections': [('F1', 18), ('F2', 19), ('F3', 5), ('F4', 13)]},
    'S10': {'line': 'Series 10', 'slug': 'series-10', 'facts': (145, 10, 240, 70),
            'sections': [('F1', 28), ('F2', 49), ('F3', 52), ('F4', 16)]},
}


def definition(prefix, data=None):
    data = data or json.loads((ROOT / 'site/content/exams.json').read_text())
    return next(d for d in data['securities_defs'] if d['prefix'] == prefix)


class Series910(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def sample(self, prefix):
        x = EXAMS[prefix]
        return rows(prefix, x['line'], x['sections'])

    def batches(self, prefix):
        """The sample split the way real batches are numbered: batch N holds IDs (N-1)01 to N00 (ID blocks)."""
        out = {}
        for i, r in enumerate(self.sample(prefix)):
            n = i // 100 + 1
            out.setdefault(n, []).append(dict(r, Batch=str(n)))
        return out

    def validate(self, prefix, sample, n=1):
        path = Path(f'incoming/{prefix}_Batch_{n}.csv')
        write_csv(path, sample, reviewed=True)
        validator.errors = []
        validator.validate(str(path))
        return validator.errors

    def test_exam_definitions_match_outline(self):
        outlines = json.loads((ROOT / 'site/content/exams.json').read_text())['securities_outlines']
        for prefix, x in EXAMS.items():
            with self.subTest(prefix=prefix):
                d = definition(prefix)
                self.assertEqual((d['questions'], d['unscored'], d['minutes'], d['passing_score']), x['facts'])
                self.assertEqual({k: f['count'] for k, f in d['functions'].items()}, dict(x['sections']))
                self.assertEqual(sum(f['count'] for f in d['functions'].values()), d['questions'])
                self.assertEqual(d['outline_url'], OUTLINE)
                self.assertEqual(banks.EXAMS[prefix]['sections'], tuple(k for k, _ in x['sections']))
                self.assertIn(prefix, banks.SEC_CARD_EXAMS)
                self.assertEqual(set(outlines[prefix]['sections']), set(d['functions']))
                # Setup ships hidden; launch #1698 turns both flags on together for both exams.
                self.assertTrue(d['live'])  # launched #1698
                self.assertTrue(d['flashcards_live'])

    def test_file_prefixes_do_not_collide(self):
        self.assertEqual(banks.exam_for_file('S9_Batch_3.csv'), 'S9')
        self.assertEqual(banks.exam_for_file('S10_Batch_3.csv'), 'S10')
        self.assertIsNone(banks.EXAMS['S10']['general_id'].match('S1-001'))
        self.assertIsNone(banks.EXAMS['S9']['general_id'].match('S10-001'))
        with self.assertRaises(ValueError):
            banks.exam_for_file('S910_Batch_1.csv')

    def test_pipeline_and_sources(self):
        for prefix in EXAMS:
            with self.subTest(prefix=prefix):
                merged = []
                for n, items in self.batches(prefix).items():
                    self.assertEqual(self.validate(prefix, items, n), [])
                    ok, info = merge_wave.merge_one(f'incoming/{prefix}_Batch_{n}.csv')
                    self.assertTrue(ok, info)
                    self.assertTrue(Path(f'question-bank/waves-archive/{prefix}_Batch_{n}.csv').exists())
                    merged += items
                bank = f'{prefix}_Bank.csv'
                self.assertEqual(Path('question-bank', bank).read_bytes(), Path('site/data', bank).read_bytes())
                with Path('question-bank', bank).open() as fh:
                    self.assertEqual(list(csv.DictReader(fh)), merged)
                n = EXAMS[prefix]['facts'][0]
                self.assertEqual(validator.load_bank(prefix, 'general')[1], {prefix: n})
                self.assertTrue(self.validate(prefix, self.batches(prefix)[1]))  # the same IDs again are duplicates

    def test_id_blocks_make_batches_independent(self):
        # Batch N owns IDs (N-1)01 to N00, whatever the bank or other open batches hold (#1684-#1692).
        for prefix in EXAMS:
            pool = self.sample('S10')  # 145 distinct rows, enough to overfill a block for either exam

            def block(n, start, count):
                return [dict(r, ID=f'{prefix}-{start + i:03d}', Batch=str(n), Line=EXAMS[prefix]['line'])
                        for i, r in enumerate(pool[:count])]

            with self.subTest(prefix=prefix):
                self.assertEqual(self.validate(prefix, block(3, 201, 5), 3), [])  # batch 3 alone, off an empty bank
                self.assertTrue(self.validate(prefix, block(3, 1, 5), 3))  # wrong block
                self.assertTrue(self.validate(prefix, block(3, 202, 5), 3))  # must start at the block's first ID
                self.assertEqual(self.validate(prefix, block(3, 201, 100), 3), [])  # a full block
                errs = self.validate(prefix, block(3, 201, 101), 3)
                self.assertTrue(any('ID block' in e for e in errs), errs)
                self.assertEqual(self.validate(prefix, block(9, 801, 5), 9), [])  # the last planned batch fits
                for f in Path('incoming').glob('*.csv'):
                    f.unlink()
                # Batches built in parallel validate together in any order, and merging one does not shift the rest.
                for n in (6, 2, 4):
                    write_csv(Path(f'incoming/{prefix}_Batch_{n}.csv'), block(n, (n - 1) * 100 + 1, 3), reviewed=True)
                validator.errors = []
                self.assertEqual(validator.main(), 0, validator.errors)
                ok, info = merge_wave.merge_one(f'incoming/{prefix}_Batch_4.csv')
                self.assertTrue(ok, info)
                validator.errors = []
                self.assertEqual(validator.main(), 0, validator.errors)
                for f in Path('incoming').glob('*.csv'):
                    f.unlink()

    def test_invalid_fields_fail_closed(self):
        bad = {'S9': [('ID', 'S10-001'), ('Line', 'Series 10')], 'S10': [('ID', 'S9-001'), ('Line', 'Series 9')]}
        for prefix in EXAMS:
            for col, value in [('Section', '1'), ('Section', 'F5'), ('ID', prefix + '-1'), ('ID', 'S24-001'),
                               ('Line', 'Series 24'), ('Batch', '2'), ('Source', ''),
                               ('Source URL', 'http://bad'), ('Reviewed', 'yes')] + bad[prefix]:
                with self.subTest(prefix=prefix, col=col, value=value):
                    sample = self.batches(prefix)[1]; sample[0][col] = value
                    self.assertTrue(self.validate(prefix, sample))

    def test_card_sections(self):
        sample = {'ID': 'FC-SEC-001', 'Exams': '', 'Term': 'Different fixture',
                  'Definition': 'A temporary definition.', 'Also Known As': '', 'Related': '',
                  'Source': 'Official fixture', 'Source URL': 'https://www.finra.org', 'Source Type': 'Official guidance'}
        for p in banks.card_bank_paths('SEC', 'general'):
            path = Path(p); path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('w', newline='') as f:
                csv.DictWriter(f, fieldnames=banks.CARD_SEC_HEADERS).writeheader()
        path = Path('incoming/FC_SEC_28.csv'); path.parent.mkdir(parents=True, exist_ok=True)
        for prefix in EXAMS:
            for section in ['1', 'F5', 'F1', 'F4']:
                with self.subTest(prefix=prefix, section=section):
                    sample.update(Exams=f'{prefix}={section}')
                    with path.open('w', newline='') as fh:
                        w = csv.DictWriter(fh, fieldnames=banks.CARD_SEC_HEADERS); w.writeheader(); w.writerow(sample)
                    cards.reset_validation(); cards.validate(str(path))
                    self.assertEqual(not cards.errors, section in ('F1', 'F4'), cards.errors)

    def test_production_banks_empty_or_valid(self):
        for prefix, x in EXAMS.items():
            with self.subTest(prefix=prefix):
                qb, data = ROOT / f'question-bank/{prefix}_Bank.csv', ROOT / f'site/data/{prefix}_Bank.csv'
                self.assertEqual(qb.read_bytes(), data.read_bytes())
                with qb.open() as fh:
                    reader = csv.DictReader(fh)
                    self.assertEqual(reader.fieldnames, banks.SECURITIES_HEADERS)
                    ids = [r['ID'] for r in reader if not r['Source Type'].startswith('Secondary')]
                self.assertEqual([q['id'] for q in securities.load_bank(ROOT / 'site/data', definition(prefix))], ids)
        with (ROOT / 'question-bank/SEC_Cards.csv').open() as fh:
            for row in csv.DictReader(fh):
                for exam, section in cards.parse_exams(row['Exams']):
                    if exam in EXAMS:
                        self.assertIn(section, dict(EXAMS[exam]['sections']), row['ID'])

    def test_hidden_until_both_flags(self):
        target = Path('fixture')
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        disable_cheat_sheets(target)
        config = target / 'site/content/exams.json'
        data = json.loads(config.read_text())
        defs = {p: definition(p, data) for p in EXAMS}
        with (target / 'site/data/SEC_Cards.csv').open('a', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=banks.CARD_SEC_HEADERS)
            for prefix in EXAMS:
                write_csv(target / f'site/data/{prefix}_Bank.csv', self.sample(prefix))
                w.writerow({'ID': f'FC-SEC-9999{len(prefix)}', 'Exams': f'{prefix}=F1', 'Term': f'Zz fixture {prefix} supervisor term',
                            'Definition': 'A temporary definition.', 'Also Known As': '', 'Related': '',
                            'Source': 'Official fixture', 'Source URL': 'https://www.finra.org', 'Source Type': 'Official guidance'})
        dist = target / 'site/dist'
        for practice, flashcards in [(False, False), (False, True), (True, False), (True, True)]:
            for d in defs.values():
                d['live'], d['flashcards_live'] = practice, flashcards
            config.write_text(json.dumps(data))
            subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
            shown = practice and flashcards
            for prefix, x in EXAMS.items():
                slug = x['slug']
                with self.subTest(prefix=prefix, practice=practice, flashcards=flashcards):
                    self.assertEqual((dist / f'{slug}-practice-test.html').exists(), shown)
                    self.assertEqual((dist / f'flashcards/{slug}.html').exists(), shown)
                    self.assertEqual(bool(list((dist / 'topics').glob(f'{slug}-*'))), shown)
                    sitemap = (dist / 'sitemap-all.xml').read_text()
                    for route in [f'{slug}-practice-test', f'flashcards/{slug}', f'topics/{slug}-']:
                        self.assertEqual(route in sitemap, shown and not route.startswith('flashcards/'), route)  # decks are noindex (#1760)
                    link = re.compile(r'["/]' + slug + r'(-practice-test)?["#?/]')  # never matches series-24-vs-series-9-and-10
                    for filename in ['index.html', 'exams.html', 'topics.html', 'flashcards/index.html']:
                        self.assertEqual(bool(link.search((dist / filename).read_text())), shown, filename)
                    self.assertEqual(f'Zz fixture {prefix} supervisor term' in (dist / 'glossary/securities.html').read_text(), shown)
            for slug in ['sie', 'series-6', 'series-7', 'series-24', 'series-57']:
                self.assertTrue((dist / (slug + '-practice-test.html')).exists())
        # Both live: each page points to the other half of the registration.
        self.assertIn('href="/series-10-practice-test"', (dist / 'series-9-practice-test.html').read_text())
        self.assertIn('href="/series-9-practice-test"', (dist / 'series-10-practice-test.html').read_text())


if __name__ == '__main__':
    unittest.main()
