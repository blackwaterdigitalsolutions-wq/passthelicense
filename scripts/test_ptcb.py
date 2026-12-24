"""PTCB PTCE pipeline regressions (setup #1518, master #1516). Fixtures stay in temporary directories.

Covers the bank registry, the validator (Section, Topic, the terms the 2026 outline removed and the per-batch
ID blocks that let batches merge in any order) and merger for
PTCB_Batch_N files, card names, the hidden exam drawing 80 questions by the PTCE outline weights, and a hidden
fixture build."""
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

URL = 'https://www.ecfr.gov/current/title-21/chapter-II/part-1306'
CRED = {'insurance', 'securities'}
WEIGHTS = {'Medications': 28, 'Federal Requirements': 15, 'Patient Safety and Quality Assurance': 19,
           'Order Entry and Processing': 18}  # 35/18.75/23.75/22.5 percent of 80 (outline v1.4, 2026)


def rows(n=3, start=1, section='Medications', topic=None, batch='1'):
    topic = topic or banks.PTCB_TOPICS[section][0]
    out = []
    for i in range(start, start + n):
        out.append(dict(zip(banks.PTCB_GENERAL_HEADERS, [
            f'PTCB-{i:03d}', batch, 'PTCB', section, f'Fixture PTCB question {i}?',
            'One', 'Two', 'Six', 'Ten', 'C', 'Temporary fixture explanation.',
            '21 CFR 1306.12', URL, 'Regulation', topic])))
    return out


def card_rows(topics):
    return [dict(zip(banks.CARD_GENERAL_HEADERS, [f'FC-PTCB-{i:03d}', 'PTCB', t, f'Fixture term {i}',
                                                  f'Fixture definition {i}.', '', '', '21 CFR 1306.12', URL,
                                                  'Regulation'])) for i, t in enumerate(topics, 1)]


def write(path, items, headers, reviewed=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=headers + (['Reviewed'] if reviewed else []))
        w.writeheader()
        w.writerows(items)


def set_ptcb_live(target, live):
    """Set the PTCE exam live or hidden in a copied site (launched #1535; fixtures still cover the preview)."""
    p = Path(target) / 'site/content/fields.json'
    reg = json.loads(p.read_text())
    for x in reg['exams']:
        if x['slug'] == 'ptcb-ptce':
            x['live'] = live
    p.write_text(json.dumps(reg))


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


class PTCB(unittest.TestCase):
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
        cfg = banks.EXAMS['PTCB']
        self.assertEqual(banks.exam_for_file('incoming/PTCB_Batch_1.csv'), 'PTCB')
        self.assertIsNone(cfg['state_bank'])
        self.assertEqual(list(banks.PTCB_TOPICS), list(banks.PTCB_SECTIONS))
        self.assertEqual(sum(len(t) for t in banks.PTCB_TOPICS.values()), 24)  # outline areas 1.1-4.4
        for name in (cfg['general_bank'], 'PTCB_Cards.csv'):
            for folder in ('question-bank', 'site/data'):
                self.assertTrue((ROOT / folder / name).exists(), name)
            self.assertEqual((ROOT / 'question-bank' / name).read_bytes(), (ROOT / 'site/data' / name).read_bytes())
        reg = load(ROOT / 'site/content/fields.json')
        x = next(x for x in reg['exams'] if x['prefix'] == 'PTCB')
        self.assertEqual(x['slug'], 'ptcb-ptce')
        self.assertTrue(x['live'])  # launched #1535
        self.assertEqual(list(x['sections']), list(banks.PTCB_SECTIONS))  # validator and site agree
        self.assertEqual({k: v['count'] for k, v in x['sections'].items()}, WEIGHTS)
        self.assertEqual(x['facts']['questions'], sum(WEIGHTS.values()))
        self.assertEqual(x['facts']['minutes'], 110)
        self.assertIsInstance(x['facts']['passing_score'], str)  # scaled 1,400: never shown as a percent
        self.assertIn('1,400', x['facts']['passing_score'])
        field = next(f for f in reg['fields'] if f['slug'] == 'healthcare')
        self.assertIsNone(field['credential'])  # name-only byline (#1123)
        self.assertEqual([f['slug'] for f in reg.get('families', []) if 'ptcb-ptce' in f['exams']], ['pharmacy-technician'])  # state pages #1612

    def registry_variant(self, data_rows):
        shutil.copytree(ROOT / 'site/content', 'content', dirs_exist_ok=True)
        shutil.copytree(ROOT / 'site/data', 'data', dirs_exist_ok=True)
        shutil.copytree(ROOT / 'site/src/q-img', 'src/q-img', dirs_exist_ok=True)
        write('data/PTCB_General_Bank.csv', data_rows, banks.PTCB_GENERAL_HEADERS, reviewed=False)
        return fields.load('content', 'data', CRED)

    def test_sections_load(self):
        data = rows(2) + rows(1, 3, 'Federal Requirements') + rows(1, 4, 'Order Entry and Processing')
        data.append(dict(rows(1, 5, 'Federal Requirements')[0], **{'Source Type': 'Secondary - fixture'}))  # hidden
        _, xs = self.registry_variant(data)
        x = next(x for x in xs if x['slug'] == 'ptcb-ptce')
        self.assertEqual([q['id'] for q in x['qs']], ['PTCB-001', 'PTCB-002', 'PTCB-003', 'PTCB-004'])
        with self.assertRaises(fields.RegistryError):
            self.registry_variant([dict(rows(1)[0], Section='Pharmacology')])

    def test_batch_validate_and_merge(self):
        p = Path('incoming/PTCB_Batch_1.csv')
        write(p, rows(2) + rows(1, 3, 'Order Entry and Processing', '4.1 Calculations and sig codes'),
              banks.PTCB_GENERAL_HEADERS)
        self.assertEqual(self.check(p), [])
        ok, info = merge_wave.merge_one(str(p))
        self.assertTrue(ok, info)
        a, b = (Path(x) for x in banks.bank_paths('PTCB', 'general'))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(validator.load_bank('PTCB', 'general')[1], {'PTCB': 3})
        for col, val in [('Section', 'Pharmacology'), ('Topic', '4.4 Returns'), ('Topic', ''), ('Line', 'NMLS'),
                         ('ID', 'PTCB-1'), ('ID', 'MLO-004'), ('Batch', '2'), ('Source URL', 'http://x'),
                         ('Source Type', 'Guess'),
                         ('Question', 'Which step comes first in nonsterile compounding?'),
                         ('Explanation', 'Solve it with the alligation method.')]:
            bad = rows(1, 101, batch='2')  # batch 2's ID block starts at PTCB-101
            bad[0][col] = val
            if col == 'Batch':
                bad[0]['Batch'] = '9'
            write(Path('incoming/PTCB_Batch_2.csv'), bad, banks.PTCB_GENERAL_HEADERS)
            self.assertTrue(self.check('incoming/PTCB_Batch_2.csv'), (col, val))
        write(Path('incoming/PTCB_General_1.csv'), rows(1, 4), banks.PTCB_GENERAL_HEADERS)
        self.assertTrue(self.check('incoming/PTCB_General_1.csv'))  # name must be PTCB_Batch_N.csv

    def run_all(self):
        """validate_wave.main() over everything in incoming/, the way CI runs it."""
        validator.errors = []
        return validator.main()

    def test_id_blocks_make_batches_independent(self):
        # Batch 3 alone, off an empty bank: it starts at PTCB-201, not PTCB-001.
        write(Path('incoming/PTCB_Batch_3.csv'), rows(3, 201, batch='3'), banks.PTCB_GENERAL_HEADERS)
        self.assertEqual(self.check('incoming/PTCB_Batch_3.csv'), [])
        self.assertTrue(self.check_rows(rows(2, 1, batch='3'), 3))  # wrong block
        self.assertTrue(self.check_rows(rows(2, 202, batch='3'), 3))  # must start at the block's first ID
        self.assertTrue(self.check_rows(rows(2, 201, batch='3')[:1] + rows(1, 203, batch='3'), 3))  # no gaps
        # A full block holds 100 rows; row 101 would run into batch 4's block.
        self.assertEqual(self.check_rows(rows(100, 201, batch='3'), 3), [])
        errs = self.check_rows(rows(101, 201, batch='3'), 3)
        self.assertTrue(any('ID block' in e for e in errs), errs)
        # Batches 1-10 fit (batch 10 stops at PTCB-999); 11 has no block.
        self.assertEqual(self.check_rows(rows(2, 901, batch='10'), 10), [])
        self.assertTrue(self.check_rows(rows(100, 901, batch='10'), 10))
        self.assertTrue(self.check_rows(rows(1, 999, batch='11'), 11))
        # Several batches in one run, in any order and with gaps between them, all pass together.
        for f in Path('incoming').glob('*.csv'):
            f.unlink()
        for n in (5, 2, 9):
            write(Path(f'incoming/PTCB_Batch_{n}.csv'), rows(3, (n - 1) * 100 + 1, batch=str(n)),
                  banks.PTCB_GENERAL_HEADERS)
        self.assertEqual(self.run_all(), 0, validator.errors)
        # Merging one batch does not shift the others: batch 5 merged, batches 2 and 9 still validate.
        ok, info = merge_wave.merge_one('incoming/PTCB_Batch_5.csv')
        self.assertTrue(ok, info)
        self.assertEqual(self.run_all(), 0, validator.errors)
        # A batch reusing an ID that is already in the bank still fails as a duplicate.
        write(Path('incoming/PTCB_Batch_5.csv'), rows(1, 401, batch='5'), banks.PTCB_GENERAL_HEADERS)
        errs = self.check('incoming/PTCB_Batch_5.csv')
        self.assertTrue(any('duplicate ID' in e for e in errs), errs)

    def check_rows(self, items, n):
        p = Path(f'incoming/PTCB_Batch_{n}.csv')
        write(p, items, banks.PTCB_GENERAL_HEADERS)
        errs = self.check(p)
        p.unlink()
        return errs

    def test_card_names(self):
        self.assertTrue(cards.parse_name('incoming/FC_PTCB_1.csv'))
        self.assertIn('PTCB', banks.CARD_DECKS)
        p = Path('incoming/FC_PTCB_1.csv')
        q = Path(banks.bank_paths('PTCB', 'general')[0])
        write(q, rows(1) + rows(1, 2, 'Federal Requirements', '2.6 DSCSA'), banks.PTCB_GENERAL_HEADERS, reviewed=False)
        write(p, card_rows(['Medications', 'Federal Requirements']), banks.CARD_GENERAL_HEADERS, reviewed=False)
        cards.errors = []
        cards.validate(str(p))
        self.assertEqual(cards.errors, [])

    def test_site_section(self):
        # #1534: the exam page calls out the 2026 outline and the results carry the scaled-score note; the pharmacy
        # tech path, its homepage tile and the Healthcare directory card appear only once the PTCE is live, and with
        # six fields the directory splits into even rows.
        target = Path(self.tmp.name) / 'site_copy'
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))

        def build(live):
            p = target / 'site/content/fields.json'
            reg = json.loads(p.read_text())
            for x in reg['exams']:
                if x['slug'] == 'ptcb-ptce':
                    x['live'] = live
            p.write_text(json.dumps(reg))
            shutil.rmtree(target / 'site/dist', ignore_errors=True)
            subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
            return target / 'site/dist'

        dist = build(False)
        page = (dist / 'ptcb-ptce-practice-test.html').read_text()
        self.assertIn('Built to the PTCE content outline v1.4, effective January 6, 2026.', page)
        self.assertIn('PTCE-Content-Outline.pdf', page)
        self.assertIn('scaled score from 1,000 to 1,600', page)  # results note, in the quiz spec
        self.assertIn('Scaled score of 1,400', page)
        self.assertNotIn('1400%', page)
        self.assertIn('noindex', page)
        self.assertFalse((dist / 'paths/pharmacy-technician.html').exists())
        home = (dist / 'index.html').read_text()
        self.assertNotIn('/paths/pharmacy-technician"', home)
        self.assertNotIn('ptcb-ptce-practice-test', home)

        dist = build(True)
        path = (dist / 'paths/pharmacy-technician.html').read_text()
        self.assertIn('href="/ptcb-ptce-practice-test"', path)
        for fact in ('500 hours', 'within 60 days', '$129', 'every 2 years', '20 hours'):
            self.assertIn(fact, path)
        home = (dist / 'index.html').read_text()
        self.assertIn('/paths/pharmacy-technician"', home)
        self.assertIn('class="dir-grid" style="--dir-cols:3"', home)
        for alias in ('pharmacy technician', 'ptce', 'cpht'):
            self.assertIn(alias, home)  # home search aliases

    def test_cheat_sheets(self):
        # #1533: the main sheet and four topic sheets cite only PTCB cards in the bank or waiting in incoming/, each
        # topic sheet has 3 or more figures and 12 or more entries (the print check's minimums), and worked examples
        # cite PTCB questions. They build as noindex previews until launch #1535.
        known = {r['ID'] for r in csv.DictReader(open(ROOT / 'question-bank/PTCB_Cards.csv'))}
        for p in (ROOT / 'incoming').glob('FC_PTCB_*.csv'):
            known |= {r['ID'] for r in csv.DictReader(open(p))}
        qids = {r['ID'] for r in csv.DictReader(open(ROOT / 'question-bank/PTCB_General_Bank.csv'))}
        main = load(ROOT / 'site/content/cheat_sheets.json')['ptcb-ptce']
        topics = {k: v for k, v in load(ROOT / 'site/content/cheat_topics.json').items()
                  if not k.startswith('_') and v['exam'] == 'ptcb-ptce'}
        self.assertGreaterEqual(len(topics), 4)
        cited = {e[0] if isinstance(e, list) else e for _, items in main for e in items}
        self.assertGreaterEqual(len(cited), 20)
        for slug, t in topics.items():
            self.assertTrue(slug.startswith('ptcb-ptce-'), slug)
            self.assertGreaterEqual(len(t['figures']), 3, slug)
            entries = [e for _, items in t['sections'] for e in items]
            self.assertGreaterEqual(len(entries), 12, slug)
            cited |= {e[0] if isinstance(e, list) else e for e in entries}
            for f in t['figures']:
                cited |= set(f['cards'])
                self.assertEqual(sorted(set(f.get('questions', [])) - qids), [], slug)
        self.assertEqual(sorted(i for i in cited if not i.startswith('FC-PTCB-')), [])
        self.assertEqual(sorted(cited - known), [])  # every cited card exists (cards merged in #1556)

    def test_hidden_fixture_build(self):
        target = Path(self.tmp.name) / 'site_copy'
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        qs = []
        for i, sec in enumerate(banks.PTCB_SECTIONS):
            qs += rows(2, 2 * i + 1, sec)
        write(target / 'site/data/PTCB_General_Bank.csv', qs, banks.PTCB_GENERAL_HEADERS, reviewed=False)
        write(target / 'site/data/PTCB_Cards.csv', card_rows(list(banks.PTCB_SECTIONS)), banks.CARD_GENERAL_HEADERS,
              reviewed=False)
        set_ptcb_live(target, False)  # the hidden preview (launched #1535; test_live_build covers the live site)
        subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
        dist = target / 'site/dist'
        self.assertNotIn('ptcb', (dist / 'sitemap-all.xml').read_text())  # hidden exam stays out of the sitemap
        hidden = [p for p in dist.rglob('*.html') if 'ptcb' in p.name]
        self.assertTrue(hidden)
        for p in hidden:
            html = p.read_text()
            self.assertIn('noindex', html, p.name)
        page = (dist / 'ptcb-ptce-practice-test.html').read_text()
        self.assertIn('1,400', page)
        self.assertNotIn('1,400%', page)


    def test_live_build(self):
        # #1535: with the real banks the PTCE, its flashcards and its five cheat sheets are indexed and in the sitemap.
        target = Path(self.tmp.name) / 'site_copy'
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
        dist = target / 'site/dist'
        sm = (dist / 'sitemap-all.xml').read_text()
        pages = ['ptcb-ptce-practice-test', 'cheat-sheets/ptcb-ptce',
                 'cheat-sheets/ptcb-ptce-top-drugs', 'cheat-sheets/ptcb-ptce-controlled-substances',
                 'cheat-sheets/ptcb-ptce-math', 'cheat-sheets/ptcb-ptce-sig-codes']
        fc = [p for p in dist.glob('flashcards/*.html') if 'ptcb' in p.name]
        self.assertTrue(fc)
        for slug in pages:
            self.assertIn('/' + slug + '<', sm, slug)
            self.assertNotIn('name="robots" content="noindex', (dist / f'{slug}.html').read_text(), slug)
        # #1760: thin families are noindex and out of the sitemaps (the deck, the path page, the state pages)
        for thin in ('flashcards/' + fc[0].stem, 'paths/pharmacy-technician'):
            self.assertNotIn('/' + thin + '<', sm)
            self.assertIn('name="robots" content="noindex', (dist / f'{thin}.html').read_text())
        hub = (dist / 'cheat-sheets/index.html').read_text()
        self.assertIn('cheat-sheets/ptcb-ptce-math', hub)
        self.assertIn('Healthcare', (dist / 'index.html').read_text())


    def test_state_pages(self):
        # #1612: one requirements page per state plus DC from ptcb_exams.json under the pharmacy-technician family.
        # Facts not confirmed on an official page stay null and the page says so; there is no federal block, so the
        # page must not point to "federal rules below".
        data = load(ROOT / 'site/content/ptcb_exams.json')
        states = data['states']
        self.assertEqual(len(states), 51)
        for code, d in states.items():
            self.assertTrue(d['official_page'].startswith('https://'), code)
            self.assertTrue(d['sources'] and all(u.startswith('https://') for u in d['sources']), code)
            if d.get('tech_page'):
                self.assertTrue(d['tech_page'].startswith('https://'), code)
            facts = [d.get(k) for k in ('credential', 'national_cert', 'requirements', 'renewal', 'fee')]
            if not all(facts):
                self.assertTrue(d.get('gaps') or d.get('fee') is None, code)  # a missing fact is a listed gap
        reg = load(ROOT / 'site/content/fields.json')
        fam = next(f for f in reg['families'] if f['slug'] == 'pharmacy-technician')
        self.assertEqual(fam['exams'], ['ptcb-ptce'])
        self.assertEqual(fam['state_facts'], 'ptcb_exams.json')
        self.assertTrue(fam['live'])
        target = Path(self.tmp.name) / 'site_copy'
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
        dist = target / 'site/dist'
        sm = (dist / 'sitemap-all.xml').read_text()
        self.assertIn('/pharmacy-technician-practice-tests<', sm)
        pages = sorted((dist / 'states').glob('*-pharmacy-technician-requirements.html'))
        self.assertEqual(len(pages), 51)
        for p in pages:
            html = p.read_text()
            self.assertNotIn('/states/' + p.stem + '<', sm, p.name)  # #1760: noindex, out of the sitemaps
            self.assertIn('name="robots" content="noindex', html, p.name)
            self.assertNotIn('federal rules below', html, p.name)
            self.assertIn('href="/ptcb-ptce-practice-test"', html, p.name)
        tx = (dist / 'states/texas-pharmacy-technician-requirements.html').read_text()
        self.assertIn('National certification (PTCB)', tx)
        self.assertIn('pharmacy.texas.gov', tx)
        missing = [c for c, d in states.items() if not d.get('credential')]
        for c in missing:
            name = states[c]['name'].lower().replace(' ', '-')
            self.assertIn('not yet confirmed', (dist / f'states/{name}-pharmacy-technician-requirements.html').read_text())


if __name__ == '__main__':
    unittest.main()
