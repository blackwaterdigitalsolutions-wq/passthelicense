"""NMLS SAFE MLO pipeline regressions (setup #1461, master #1458). Fixtures stay in temporary directories.

Covers the bank registry, the validator (Section and Topic) and merger for MLO_Batch_N files, card names,
the hidden exam drawing 115 questions by the NMLS outline weights, the family state facts file
(mlo_exams.json) and a hidden fixture build."""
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
import validate_wave as validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site'))
import fields  # noqa: E402

URL = 'https://www.ecfr.gov/current/title-12/chapter-X/part-1024'
CRED = {'insurance', 'securities'}
WEIGHTS = {'Federal Mortgage Related Laws': 28, 'Uniform State Content': 13, 'General Mortgage Knowledge': 23,
           'Mortgage Loan Origination Activities': 31, 'Ethics': 20}  # 24/11/20/27/18 percent of 115


def rows(n=3, start=1, section='Federal Mortgage Related Laws', topic=None, batch='1'):
    topic = topic or banks.MLO_TOPICS[section][0]
    out = []
    for i in range(start, start + n):
        out.append(dict(zip(banks.MLO_GENERAL_HEADERS, [
            f'MLO-{i:03d}', batch, 'NMLS', section, f'Fixture MLO question {i}?',
            'One', 'Two', 'Six', 'Ten', 'C', 'Temporary fixture explanation.',
            '12 CFR 1024.14', URL, 'Regulation', topic])))
    return out


def card_rows(topics):
    return [dict(zip(banks.CARD_GENERAL_HEADERS, [f'FC-MLO-{i:03d}', 'NMLS', t, f'Fixture term {i}',
                                                  f'Fixture definition {i}.', '', '', '12 CFR 1024.14', URL,
                                                  'Regulation'])) for i, t in enumerate(topics, 1)]


def write(path, items, headers, reviewed=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=headers + (['Reviewed'] if reviewed else []))
        w.writeheader()
        w.writerows(items)


def set_nmls_live(target, live):
    """Set the NMLS exam and family live or hidden in a copied site (launched #1481; fixtures still cover the preview)."""
    p = Path(target) / 'site/content/fields.json'
    reg = json.loads(p.read_text())
    for x in reg['exams'] + reg['families']:
        if x['slug'] in ('nmls-safe-mlo', 'nmls'):
            x['live'] = live
    p.write_text(json.dumps(reg))


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


class MLO(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def check(self, path):
        validator.errors = []
        validator.validate(str(path))
        return validator.errors

    def test_registry(self):
        cfg = banks.EXAMS['MLO']
        self.assertEqual(banks.exam_for_file('incoming/MLO_Batch_1.csv'), 'MLO')
        self.assertIsNone(cfg['state_bank'])
        self.assertEqual(set(banks.MLO_TOPICS), set(banks.MLO_SECTIONS))
        for name in (cfg['general_bank'], 'MLO_Cards.csv'):
            for folder in ('question-bank', 'site/data'):
                self.assertTrue((ROOT / folder / name).exists(), name)
            self.assertEqual((ROOT / 'question-bank' / name).read_bytes(), (ROOT / 'site/data' / name).read_bytes())
        reg = load(ROOT / 'site/content/fields.json')
        x = next(x for x in reg['exams'] if x['prefix'] == 'MLO')
        self.assertEqual(x['slug'], 'nmls-safe-mlo')
        self.assertTrue(x['live'])  # launched #1481
        self.assertEqual(list(x['sections']), list(banks.MLO_SECTIONS))  # validator and site agree
        self.assertEqual({k: v['count'] for k, v in x['sections'].items()}, WEIGHTS)
        self.assertEqual(x['facts']['questions'], 115)
        self.assertEqual(x['facts']['minutes'], 190)
        self.assertEqual(x['facts']['passing_score'], 75)
        fam = next(f for f in reg['families'] if f['slug'] == 'nmls')
        self.assertEqual(fam['exams'], ['nmls-safe-mlo'])
        self.assertTrue(fam['live'])
        field = next(f for f in reg['fields'] if f['slug'] == 'mortgage')
        self.assertIsNone(field['credential'])  # name-only byline (#1123)

    def test_family_facts(self):
        fl, xs = fields.load(str(ROOT / 'site/content'), str(ROOT / 'site/data'), CRED)
        fam = next(f for f in fl if f['slug'] == 'mortgage')['families'][0]
        self.assertEqual(len(fam['state_facts']), 51)
        self.assertEqual(next(x for x in xs if x['slug'] == 'nmls-safe-mlo')['family'], 'nmls')
        for code, d in fam['state_facts'].items():
            self.assertGreaterEqual(d['total_pe_hours'], 20, code)  # SAFE Act minimum
            self.assertGreaterEqual(d['total_ce_hours'], 8, code)
            self.assertLessEqual(d['state_pe_hours'], d['total_pe_hours'], code)
        data = load(ROOT / 'site/content/mlo_exams.json')
        del data['states']['WY']
        Path('content').mkdir(exist_ok=True)
        Path('content/mlo_exams.json').write_text(json.dumps(data))
        with self.assertRaises(fields.RegistryError):
            fields.load_family_facts('content', {'slug': 'nmls', 'state_facts': 'mlo_exams.json'})

    def registry_variant(self, data_rows):
        shutil.copytree(ROOT / 'site/content', 'content', dirs_exist_ok=True)
        shutil.copytree(ROOT / 'site/data', 'data', dirs_exist_ok=True)
        shutil.copytree(ROOT / 'site/src/q-img', 'src/q-img', dirs_exist_ok=True)
        write('data/MLO_General_Bank.csv', data_rows, banks.MLO_GENERAL_HEADERS, reviewed=False)
        return fields.load('content', 'data', CRED)

    def test_sections_load(self):
        data = rows(2) + rows(1, 3, 'Ethics') + rows(1, 4, 'Uniform State Content')
        data.append(dict(rows(1, 5, 'Ethics')[0], **{'Source Type': 'Secondary - fixture'}))  # hidden
        _, xs = self.registry_variant(data)
        x = next(x for x in xs if x['slug'] == 'nmls-safe-mlo')
        self.assertEqual([q['id'] for q in x['qs']], ['MLO-001', 'MLO-002', 'MLO-003', 'MLO-004'])
        with self.assertRaises(fields.RegistryError):
            self.registry_variant([dict(rows(1)[0], Section='Math')])

    def test_batch_validate_and_merge(self):
        p = Path('incoming/MLO_Batch_1.csv')
        write(p, rows(2) + rows(1, 3, 'Mortgage Loan Origination Activities', 'Calculations'), banks.MLO_GENERAL_HEADERS)
        self.assertEqual(self.check(p), [])
        ok, info = merge_wave.merge_one(str(p))
        self.assertTrue(ok, info)
        a, b = (Path(x) for x in banks.bank_paths('MLO', 'general'))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(validator.load_bank('MLO', 'general')[1], {'MLO': 3})
        for col, val in [('Section', 'Federal Laws'), ('Topic', 'Calculations'), ('Topic', ''), ('Line', 'CDL'),
                         ('ID', 'MLO-1'), ('Batch', '2'), ('Source URL', 'http://x'), ('Source Type', 'Guess')]:
            bad = rows(1, 4, batch='2')
            bad[0][col] = val
            if col == 'Batch':
                bad[0]['Batch'] = '9'
            write(Path('incoming/MLO_Batch_2.csv'), bad, banks.MLO_GENERAL_HEADERS)
            self.assertTrue(self.check('incoming/MLO_Batch_2.csv'), (col, val))
        write(Path('incoming/MLO_General_1.csv'), rows(1, 4), banks.MLO_GENERAL_HEADERS)
        self.assertTrue(self.check('incoming/MLO_General_1.csv'))  # name must be MLO_Batch_N.csv

    def test_card_names(self):
        self.assertTrue(cards.parse_name('incoming/FC_MLO_1.csv'))
        self.assertIn('MLO', banks.CARD_DECKS)
        p = Path('incoming/FC_MLO_1.csv')
        q = Path(banks.bank_paths('MLO', 'general')[0])
        write(q, rows(1) + rows(1, 2, 'Ethics', 'Ethical issues'), banks.MLO_GENERAL_HEADERS, reviewed=False)
        write(p, card_rows(['Federal Mortgage Related Laws', 'Ethics']), banks.CARD_GENERAL_HEADERS, reviewed=False)
        cards.errors = []
        cards.validate(str(p))
        self.assertEqual(cards.errors, [])

    def test_cheat_sheets(self):
        # #1479: the main sheet and topic sheets cite only NMLS cards that are in the bank or waiting in incoming/,
        # each topic sheet has 3 or more figures and 12 or more entries (the print check's minimums), and no
        # figure types outside cheat_visuals. They build as noindex previews once every cited card has merged.
        known = {r['ID'] for r in csv.DictReader(open(ROOT / 'question-bank/MLO_Cards.csv'))}
        for p in (ROOT / 'incoming').glob('FC_MLO_*.csv'):
            known |= {r['ID'] for r in csv.DictReader(open(p))}
        main = load(ROOT / 'site/content/cheat_sheets.json')['nmls-safe-mlo']
        topics = {k: v for k, v in load(ROOT / 'site/content/cheat_topics.json').items()
                  if not k.startswith('_') and v['exam'] == 'nmls-safe-mlo'}
        self.assertGreaterEqual(len(topics), 4)
        cited = {e[0] if isinstance(e, list) else e for _, items in main for e in items}
        self.assertGreaterEqual(len(cited), 20)
        for slug, t in topics.items():
            self.assertTrue(slug.startswith('nmls-safe-mlo-'), slug)
            self.assertGreaterEqual(len(t['figures']), 3, slug)
            entries = [e for _, items in t['sections'] for e in items]
            self.assertGreaterEqual(len(entries), 12, slug)
            cited |= {e[0] if isinstance(e, list) else e for e in entries}
            for f in t['figures']:
                cited |= set(f['cards'])
        missing = sorted(i for i in cited if not i.startswith('FC-MLO-'))
        self.assertEqual(missing, [])
        # Cards from open card PRs (#1504, #1505, #1507) are not on main yet; once they merge every ID must exist.
        if len(known) >= 209:
            self.assertEqual(sorted(cited - known), [])

    def test_site_section(self):
        # #1480: state and hub pages use the NMLS wording and rows from mlo_exams.json "page", not the CDL defaults;
        # the loan officer path and its homepage card appear only once NMLS is live, and replace the "coming later" line.
        target = Path(self.tmp.name) / 'site_copy'
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        set_nmls_live(target, False)  # the hidden preview first; the live half follows

        def build():
            shutil.rmtree(target / 'site/dist', ignore_errors=True)
            subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
            return target / 'site/dist'

        dist = build()
        wv = (dist / 'states/west-virginia-nmls-requirements.html').read_text()
        for text in ('24 hours of NMLS-approved courses', '4 hours on West Virginia law', '9 hours every year',
                     'Practice for the national SAFE MLO test', '12 CFR Part 1008', 'NMLS education requirements for West Virginia'):
            self.assertIn(text, wv)
        al = (dist / 'states/alabama-nmls-requirements.html').read_text()
        self.assertNotIn('State-specific PE', al)  # 0 hours are left off
        hub = (dist / 'nmls-practice-tests.html').read_text()
        self.assertIn('75 percent to pass', hub)
        for page in (wv, al, hub):
            for cdl in ('learner permit', 'knowledge tests', '80 percent', '49 CFR'):
                self.assertNotIn(cdl, page)
            self.assertIn('noindex', page)
        self.assertFalse((dist / 'paths/mortgage-loan-originator.html').exists())
        self.assertIn('path coming later', (dist / 'index.html').read_text())

        set_nmls_live(target, True)
        # A live exam's cheat sheet must resolve every card (the launch gate); this half checks paths only, so the
        # NMLS sheets are taken out of the copy rather than waiting on every card batch.
        for name in ('cheat_sheets.json', 'cheat_topics.json'):
            cs = json.loads((target / 'site/content' / name).read_text())
            cs = {k: v for k, v in cs.items() if not k.startswith('nmls-safe-mlo')}
            (target / 'site/content' / name).write_text(json.dumps(cs))
        dist = build()
        path = (dist / 'paths/mortgage-loan-originator.html').read_text()
        self.assertIn('href="/nmls-safe-mlo-practice-test"', path)
        self.assertIn('href="/nmls-practice-tests#states"', path)
        home = (dist / 'index.html').read_text()
        self.assertIn('/paths/mortgage-loan-originator"', home)
        self.assertNotIn('Mortgage loan originator (NMLS)</b> - path coming later', home)

    def test_hidden_fixture_build(self):
        target = Path(self.tmp.name) / 'site_copy'
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        set_nmls_live(target, False)  # fixture banks: this checks the hidden preview build
        for name in ('cheat_sheets.json', 'cheat_topics.json'):  # the real sheets cite real cards, not these fixtures
            p = target / 'site/content' / name
            p.write_text(json.dumps({k: v for k, v in json.loads(p.read_text()).items() if not k.startswith('nmls-safe-mlo')}))
        qs = []
        for i, sec in enumerate(banks.MLO_SECTIONS):
            qs += rows(2, 2 * i + 1, sec)
        write(target / 'site/data/MLO_General_Bank.csv', qs, banks.MLO_GENERAL_HEADERS, reviewed=False)
        write(target / 'site/data/MLO_Cards.csv', card_rows(list(banks.MLO_SECTIONS)), banks.CARD_GENERAL_HEADERS,
              reviewed=False)
        subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
        dist = target / 'site/dist'
        sitemap = (dist / 'sitemap-all.xml').read_text()
        self.assertNotIn('nmls', sitemap)  # hidden exam stays out of the sitemap
        hidden = [p for p in dist.rglob('*.html') if 'nmls' in p.name]
        for p in hidden:
            self.assertIn('noindex', p.read_text(), p.name)


if __name__ == '__main__':
    unittest.main()
