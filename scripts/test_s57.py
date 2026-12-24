"""Series 57 setup gates (issue #1336, master plan #1335); synthetic questions never enter production banks."""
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
import cards
import merge_wave
import retag_cards
import validate_wave as validator
from test_securities import ROOT, rows, write_csv, disable_cheat_sheets
sys.path.insert(0, str(ROOT / 'site'))
import securities

# FINRA Series 57 content outline ((c) 2024), page 2: 50 scored items by function.
SECTIONS = [('F1', 41), ('F2', 9)]
OUTLINE = 'https://www.finra.org/sites/default/files/Series_57_Outline.pdf'


def definition(data=None):
    data = data or json.loads((ROOT / 'site/content/exams.json').read_text())
    return next(d for d in data['securities_defs'] if d['prefix'] == 'S57')


class Series57(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.path = Path('incoming/S57_Batch_1.csv')

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def sample(self):
        return rows('S57', 'Series 57', SECTIONS)

    def validate(self, sample):
        write_csv(self.path, sample, reviewed=True)
        validator.errors = []
        validator.validate(str(self.path))
        return validator.errors

    def test_exam_definition_matches_outline(self):
        d = definition()
        self.assertEqual((d['questions'], d['unscored'], d['minutes'], d['passing_score']), (50, 5, 105, 70))
        self.assertEqual({k: f['count'] for k, f in d['functions'].items()}, dict(SECTIONS))
        self.assertEqual(sum(f['count'] for f in d['functions'].values()), d['questions'])
        self.assertEqual(d['outline_url'], OUTLINE)
        self.assertEqual(banks.EXAMS['S57']['sections'], tuple(k for k, _ in SECTIONS))
        self.assertIn('S57', banks.SEC_CARD_EXAMS)
        outlines = json.loads((ROOT / 'site/content/exams.json').read_text())['securities_outlines']
        self.assertEqual(set(outlines['S57']['sections']), set(d['functions']))
        # Setup shipped hidden; launch #1346 turned both flags on together.
        self.assertTrue(d['live'])
        self.assertTrue(d['flashcards_live'])

    def test_pipeline_and_sources(self):
        self.assertEqual(self.validate(self.sample()), [])
        ok, info = merge_wave.merge_one(str(self.path))
        self.assertTrue(ok, info)
        self.assertEqual(Path('question-bank/S57_Bank.csv').read_bytes(), Path('site/data/S57_Bank.csv').read_bytes())
        self.assertTrue(Path('question-bank/waves-archive/S57_Batch_1.csv').exists())
        with Path('question-bank/S57_Bank.csv').open() as fh:
            self.assertEqual(list(csv.DictReader(fh)), self.sample())
        self.assertEqual(validator.load_bank('S57', 'general')[1], {'S57': 50})
        self.assertTrue(self.validate(self.sample()))  # the same IDs again are duplicates

    def test_invalid_fields_fail_closed(self):
        for col, value in [('Section', '1'), ('Section', 'F3'), ('ID', 'S7-001'), ('ID', 'S57-1'),
                           ('Line', 'Series 7'), ('Batch', '2'), ('Source', ''),
                           ('Source URL', 'http://bad'), ('Reviewed', 'yes')]:
            with self.subTest(col=col, value=value):
                sample = self.sample(); sample[0][col] = value
                self.assertTrue(self.validate(sample))
        self.assertEqual(banks.exam_for_file('S57_Batch_3.csv'), 'S57')

    def test_numeric_batch_order(self):
        paths = ['incoming/S57_Batch_10.csv', 'incoming/S57_Batch_2.csv', 'incoming/S57_Batch_1.csv']
        self.assertEqual(sorted(paths, key=cards.file_order), [paths[2], paths[1], paths[0]])

    def test_card_tags(self):
        sample = {'ID': 'FC-SEC-001', 'Exams': 'S7=F3', 'Term': 'Fixture term',
                  'Definition': 'A temporary definition.', 'Also Known As': '', 'Related': '',
                  'Source': 'Official fixture', 'Source URL': 'https://www.finra.org', 'Source Type': 'Official guidance'}
        for p in banks.card_bank_paths('SEC', 'general'):
            path = Path(p); path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=banks.CARD_SEC_HEADERS); w.writeheader(); w.writerow(sample)
        retag_cards.retag(['FC-SEC-001'], 'S57', 'F2', write=True)
        qb, data = map(Path, banks.card_bank_paths('SEC', 'general'))
        self.assertEqual(qb.read_bytes(), data.read_bytes())
        with qb.open() as fh:
            self.assertEqual(next(csv.DictReader(fh))['Exams'], 'S7=F3; S57=F2')
        with self.assertRaises(ValueError):
            retag_cards.retag(['FC-SEC-001'], 'S57', 'F3', write=True)
        path = Path('incoming/FC_SEC_26.csv'); path.parent.mkdir(parents=True)
        for section in ['1', 'F3', 'F6', 'F1', 'F2']:
            sample.update(ID='FC-SEC-002', Term='Different fixture', Exams='S57=' + section)
            with path.open('w', newline='') as fh:
                w = csv.DictWriter(fh, fieldnames=banks.CARD_SEC_HEADERS); w.writeheader(); w.writerow(sample)
            cards.reset_validation(); cards.validate(str(path))
            self.assertEqual(not cards.errors, section in dict(SECTIONS), cards.errors)

    def test_production_banks_empty_or_valid(self):
        qb, data = ROOT / 'question-bank/S57_Bank.csv', ROOT / 'site/data/S57_Bank.csv'
        self.assertEqual(qb.read_bytes(), data.read_bytes())
        with qb.open() as fh:
            reader = csv.DictReader(fh)
            self.assertEqual(reader.fieldnames, banks.SECURITIES_HEADERS)
            ids = [r['ID'] for r in reader if not r['Source Type'].startswith('Secondary')]
        self.assertEqual([q['id'] for q in securities.load_bank(ROOT / 'site/data', definition())], ids)
        with (ROOT / 'question-bank/SEC_Cards.csv').open() as fh:
            for row in csv.DictReader(fh):
                for exam, section in cards.parse_exams(row['Exams']):
                    if exam == 'S57':
                        self.assertIn(section, dict(SECTIONS), row['ID'])

    def test_hidden_until_both_flags(self):
        target = Path('fixture')
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        disable_cheat_sheets(target)
        config = target / 'site/content/exams.json'
        data = json.loads(config.read_text())
        d = definition(data)
        write_csv(target / 'site/data/S57_Bank.csv', self.sample())
        with (target / 'site/data/SEC_Cards.csv').open('a', newline='') as fh:
            csv.DictWriter(fh, fieldnames=banks.CARD_SEC_HEADERS).writerow(
                {'ID': 'FC-SEC-99999', 'Exams': 'S57=F2', 'Term': 'Zz fixture trader term',
                 'Definition': 'A temporary definition.', 'Also Known As': '', 'Related': '',
                 'Source': 'Official fixture', 'Source URL': 'https://www.finra.org', 'Source Type': 'Official guidance'})
        dist = target / 'site/dist'
        for practice, flashcards in [(False, False), (False, True), (True, False), (True, True)]:
            d['live'], d['flashcards_live'] = practice, flashcards
            config.write_text(json.dumps(data))
            subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
            shown = practice and flashcards
            self.assertEqual((dist / 'series-57-practice-test.html').exists(), shown)
            self.assertEqual((dist / 'flashcards/series-57.html').exists(), shown)
            self.assertEqual(bool(list((dist / 'topics').glob('series-57-*'))), shown)
            sitemap = (dist / 'sitemap-all.xml').read_text()
            for route in ['series-57-practice-test', 'flashcards/series-57', 'topics/series-57-']:
                self.assertEqual(route in sitemap, shown and not route.startswith('flashcards/'), route)  # decks are noindex (#1760)
            for filename in ['index.html', 'exams.html', 'topics.html', 'flashcards/index.html']:
                self.assertEqual('series-57' in (dist / filename).read_text(), shown, (filename, practice, flashcards))
            self.assertEqual('Zz fixture trader term' in (dist / 'glossary/securities.html').read_text(), shown)
            for slug in ['sie', 'series-6', 'series-7']:
                self.assertTrue((dist / (slug + '-practice-test.html')).exists())


    def test_cheat_sheets_follow_launch(self):
        """Issue #1344: the main sheet and the clocks sheet build from real cards, but only once both flags are on."""
        target = Path('fixture')
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        # Cards still waiting in incoming/ (merged by the watcher) join the deck the way merge_wave.py would add them.
        bank = target / 'site/data/SEC_Cards.csv'
        have = {r['ID'] for r in csv.DictReader(bank.read_text().splitlines())}
        with bank.open('a', newline='') as fh:
            w = csv.writer(fh)
            for f in sorted((ROOT / 'incoming').glob('FC_SEC_*.csv')):
                for r in csv.DictReader(f.read_text().splitlines()):
                    if r['ID'] not in have: w.writerow([r[k] for k in banks.CARD_SEC_HEADERS])
        config = target / 'site/content/exams.json'
        data = json.loads(config.read_text())
        d = definition(data)
        if not (target / 'site/data/S57_Bank.csv').read_text().strip().count('\n'):
            write_csv(target / 'site/data/S57_Bank.csv', self.sample())
        topic = json.loads((ROOT / 'site/content/cheat_topics.json').read_text())['series-57-clocks']
        dist = target / 'site/dist'
        for shown in (False, True):
            d['live'] = d['flashcards_live'] = shown
            config.write_text(json.dumps(data))
            res = subprocess.run([sys.executable, str(target / 'site/build.py')], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr[-2000:])
            self.assertIn('live exams missing a sheet: []', res.stdout)
            for page in ['series-57', 'series-57-clocks']:
                self.assertEqual((dist / f'cheat-sheets/{page}.html').exists(), shown, page)
                self.assertEqual(f'cheat-sheets/{page}' in (dist / 'cheat-sheets/index.html').read_text(), shown, page)
        html = (dist / 'cheat-sheets/series-57-clocks.html').read_text()
        self.assertEqual(html.count('<figure class="cs-fig'), len(topic['figures']))
        self.assertIn('cheat-sheets/series-57-clocks', (dist / 'cheat-sheets/series-57.html').read_text())
        self.assertIn('cheat-sheets/series-57', (dist / 'series-57-practice-test.html').read_text())


if __name__ == '__main__':
    unittest.main()
