"""NASAA setup contracts; all authored rows below are temporary test fixtures."""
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
from test_securities import ROOT
import securities


def definitions():
    return [d for d in json.loads((ROOT / 'site/content/exams.json').read_text())['securities_defs']
            if d.get('shared_bank')]


def samples():
    out = []
    def add(tags):
        n = len(out) + 1
        out.append(dict(zip(banks.NASAA_HEADERS, [f'NASAA-{n:03d}', '1', 'NASAA', 'Shared',
            f'Synthetic NASAA fixture {n}?', 'One', 'Two', 'Six', 'Ten', 'A',
            'A temporary test explanation.', 'NASAA synthetic fixture', 'https://www.nasaa.org/exams/',
            'Official guidance', tags])))
    d63, d65, d66 = definitions()
    for section, spec in d63['functions'].items():
        for _ in range(spec['count'] + 2):
            add('S63=' + section)
    for section, spec in d65['functions'].items():
        for _ in range(max(spec['count'], d66['functions'][section]['count']) + 2):
            add(f'S65={section}; S66={section}')
    # One shared ID has different section mappings on the three exams.
    out[0]['Exams'] = 'S63=I; S65=IV; S66=IV'
    return out


def write(path, rows, reviewed=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=banks.NASAA_HEADERS + (['Reviewed'] if reviewed else []))
        w.writeheader()
        w.writerows(rows)


def fixture(target):
    """A temporary live site; production flags and banks are never modified."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    config = target / 'site/content/exams.json'
    data = json.loads(config.read_text())
    for d in data['securities_defs']:
        if d.get('shared_bank'):
            d['live'] = d['flashcards_live'] = True
    config.write_text(json.dumps(data))
    write(target / 'site/data/NASAA_Bank.csv', samples())
    with (target / 'site/data/SEC_Cards.csv').open('a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=banks.CARD_SEC_HEADERS)
        for n, section in enumerate(banks.NASAA_SECTIONS['S63'], 1):
            w.writerow({'ID': f'FC-SEC-{90000+n}', 'Exams': f'S63={section}; S65=IV; S66=IV',
                'Term': f'NASAA fixture term {n}', 'Definition': 'Synthetic test definition.',
                'Also Known As': '', 'Related': '', 'Source': 'NASAA fixture',
                'Source URL': 'https://www.nasaa.org/exams/', 'Source Type': 'Official guidance'})
    subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
    return target / 'site/dist'


class NASAA(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.path = Path('incoming/NASAA_Batch_1.csv')

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def validate(self, rows):
        write(self.path, rows, reviewed=True)
        validator.errors = []
        validator.validate(str(self.path))
        return validator.errors

    def test_one_import_three_independent_slices(self):
        sample = samples()
        self.assertEqual(self.validate(sample), [])
        ok, info = merge_wave.merge_one(str(self.path))
        self.assertTrue(ok, info)
        self.assertEqual(Path('question-bank/NASAA_Bank.csv').read_bytes(), Path('site/data/NASAA_Bank.csv').read_bytes())
        self.assertTrue(Path('question-bank/waves-archive/NASAA_Batch_1.csv').exists())
        with open('question-bank/NASAA_Bank.csv') as f:
            self.assertEqual(len(list(csv.DictReader(f))), len(sample))
        pools = {d['prefix']: securities.load_bank('site/data', d) for d in definitions()}
        for d in definitions():
            pool = pools[d['prefix']]
            self.assertEqual(len(pool), len({q['id'] for q in pool}))
            self.assertEqual({q['line'] for q in pool}, {d['line']})
            self.assertGreaterEqual(len(pool), d['questions'])
            first = next(q for q in pool if q['id'] == 'NASAA-001')
            self.assertEqual(first['sec'], 'I' if d['prefix'] == 'S63' else 'IV')
        self.assertNotIn('NASAA-002', {q['id'] for q in pools['S65']})
        self.assertTrue(self.validate(sample))  # no duplicate import after archive
        self.assertEqual(validator.load_bank('NASAA', 'general')[1], {'NASAA': len(sample)})
        self.assertEqual(len([b for b in banks.all_banks() if b[0] == 'NASAA']), 1)
        self.assertFalse(Path('question-bank/LH_General_Bank.csv').exists())

    def test_invalid_tags_schema_and_prefix_fail_closed(self):
        for col, value in [('Exams', ''), ('Exams', '63;65;66'), ('Exams', 'S63=I;'),
            ('Exams', 'S63=I; S63=II'), ('Exams', 'S63=IX'), ('Exams', 'S65=V'),
            ('Exams', 'S7=F1'), ('Section', 'IV'), ('Line', 'Series 63'), ('Batch', '2'),
            ('ID', 'S63-001'), ('Source', ''), ('Source URL', 'http://bad'), ('Reviewed', 'yes')]:
            with self.subTest(col=col, value=value):
                sample = samples(); sample[0][col] = value
                self.assertTrue(self.validate(sample))
        self.validate(samples())
        bad = Path('incoming/S63_Batch_1.csv'); self.path.rename(bad)
        ok, info = merge_wave.merge_one(str(bad))
        self.assertFalse(ok)
        self.assertIn('Unknown question file prefix', str(info))
        self.assertTrue(bad.exists())
        self.assertFalse(Path('question-bank').exists())
        write(self.path, samples())  # canonical headers invalid for incoming
        validator.errors = []; validator.validate(str(self.path))
        self.assertTrue(validator.errors)
        names = ['NASAA_Batch_10.csv', 'NASAA_Batch_2.csv', 'NASAA_Batch_1.csv']
        self.assertEqual(sorted(names, key=cards.file_order), [names[2], names[1], names[0]])

    def test_secondary_and_malformed_canonical_rows(self):
        sample = samples(); sample[0]['Source Type'] = 'Secondary - test gap'
        write('NASAA_Bank.csv', sample)
        for d in definitions():
            self.assertNotIn('NASAA-001', {q['id'] for q in securities.load_bank('.', d)})
        sample[0]['Exams'] = 'S65=V'
        write('NASAA_Bank.csv', sample)
        for d in definitions():
            with self.assertRaises(ValueError): securities.load_bank('.', d)

    def test_card_reuse_strict_sections_and_existing_bank_audit(self):
        row = {'ID': 'FC-SEC-001', 'Exams': 'S6=F3; SIE=2; S7=F3', 'Term': 'Fixture term',
               'Definition': 'A synthetic definition.', 'Also Known As': 'Alias', 'Related': '',
               'Source': 'Fixture', 'Source URL': 'https://www.nasaa.org', 'Source Type': 'Official guidance'}
        for path in banks.card_bank_paths('SEC', 'general'):
            p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
            with p.open('w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=banks.CARD_SEC_HEADERS); w.writeheader(); w.writerow(row)
        a, b = map(Path, banks.card_bank_paths('SEC', 'general')); original = a.read_bytes()
        retag_cards.retag([row['ID']], 'S63', 'III')
        self.assertEqual(a.read_bytes(), original)
        for exam, sec in [('S63', 'III'), ('S65', 'IV'), ('S66', 'IV')]:
            retag_cards.retag([row['ID']], exam, sec, write=True)
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with a.open() as f:
            changed = next(csv.DictReader(f))
        self.assertEqual(changed.pop('Exams'), row['Exams'] + '; S63=III; S65=IV; S66=IV')
        self.assertEqual(changed, {k:v for k,v in row.items() if k != 'Exams'})
        for exam, sec in [('S63', 'IX'), ('S65', 'V'), ('S66', 'F1')]:
            with self.assertRaises(ValueError): retag_cards.retag([row['ID']], exam, sec, write=True)
        with (ROOT / 'question-bank/SEC_Cards.csv').open() as f:
            for existing in csv.DictReader(f):
                for exam, sec in cards.parse_exams(existing['Exams']):
                    if exam in banks.NASAA_SECTIONS: self.assertIn(sec, banks.NASAA_SECTIONS[exam])

    def test_thin_sections_do_not_publish_routes_or_next_links(self):
        target = Path('fixture')
        dist = fixture(target)
        d = definitions()[0]
        sections = list(d['functions'])
        keep = sections[1]
        rows = samples()
        for row in rows:
            mapping = banks.parse_nasaa_exams(row['Exams'])
            if mapping.get('S63') != keep and 'S63' in mapping:
                row['Source Type'] = 'Secondary - test thin section'
        write(target / 'site/data/NASAA_Bank.csv', rows)
        subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
        topic_paths = list((dist / 'topics').glob(d['slug'] + '-*.html'))
        self.assertEqual(len(topic_paths), 1)
        remaining = topic_paths[0]
        self.assertIn(f'data-sec="{keep}"', remaining.read_text())
        self.assertNotIn('>Next:', remaining.read_text())
        hub = (dist / (d['slug'] + '-practice-test.html')).read_text()
        self.assertIn('Section practice opens at', hub)
        for path in ('assets/q-resume-index.js', 'sitemap-all.xml', 'assets/q-meta.js'):
            self.assertIn(remaining.stem, (dist / path).read_text())

    def test_hidden_and_independent_coupled_flags(self):
        target = Path('fixture'); fixture(target)
        config = target / 'site/content/exams.json'; data = json.loads(config.read_text())
        nasaa = [d for d in data['securities_defs'] if d.get('shared_bank')]
        for practice, card_flag in [(False, False), (True, False), (False, True), (True, True)]:
            for d in nasaa: d['live'] = d['flashcards_live'] = False
            nasaa[0]['live'], nasaa[0]['flashcards_live'] = practice, card_flag
            config.write_text(json.dumps(data))
            subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
            dist = target / 'site/dist'
            for d in nasaa:
                published = d['prefix'] == 'S63' and practice and card_flag
                for route in [d['slug'] + '-practice-test.html', 'assets/q-' + d['slug'] + '.js',
                              'flashcards/' + d['slug'] + '.html', 'assets/q-fc-' + d['slug'] + '.js']:
                    self.assertEqual((dist / route).exists(), published, route)
                for route in ['sitemap-all.xml', 'assets/q-resume-index.js', 'index.html', 'exams.html', 'topics.html']:
                    self.assertEqual(d['slug'] + '-practice-test' in (dist / route).read_text(), published)
                self.assertEqual('&quot;t&quot;:&quot;' + d['prefix'] + '&quot;' in (dist / 'glossary/securities.html').read_text(), published)
            for slug in ['sie', 'series-6', 'series-7']:
                self.assertTrue((dist / (slug + '-practice-test.html')).exists())
        for d in definitions():
            self.assertEqual(d['live'], d['flashcards_live'])
        for path in ['question-bank/NASAA_Bank.csv', 'site/data/NASAA_Bank.csv']:
            with (ROOT / path).open() as f:
                r = csv.DictReader(f); self.assertEqual(r.fieldnames, banks.NASAA_HEADERS)
                for row in r: banks.parse_nasaa_exams(row['Exams'])
        self.assertEqual((ROOT / 'question-bank/NASAA_Bank.csv').read_bytes(), (ROOT / 'site/data/NASAA_Bank.csv').read_bytes())


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--browser-fixture': print(fixture(sys.argv[2]))
    else: unittest.main()
