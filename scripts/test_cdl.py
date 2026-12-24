"""CDL pipeline regressions (setup #1348, master #1334). Fixtures stay in temporary directories.

Covers the bank registry, the validator and merger for CDL_General_N files, card names, the eight hidden
test entries drawing their own Section from one shared bank (questions and cards), the family state facts
file (cdl_exams.json) and a hidden fixture build."""
import csv
import html
import json
import os
from pathlib import Path
import re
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

URL = 'https://www.ecfr.gov/current/title-49/section-383.111'
CRED = {'insurance', 'securities'}
SLUGS = {'General Knowledge': 'cdl-general-knowledge', 'Air Brakes': 'cdl-air-brakes', 'Combination': 'cdl-combination',
         'Doubles/Triples': 'cdl-doubles-triples', 'Tank': 'cdl-tank', 'HazMat': 'cdl-hazmat',
         'Passenger': 'cdl-passenger', 'School Bus': 'cdl-school-bus'}
COUNTS = {'General Knowledge': 50, 'Air Brakes': 25, 'HazMat': 30}  # the rest are 20


def rows(n=3, start=1, section='General Knowledge'):
    out = []
    for i in range(start, start + n):
        out.append(dict(zip(banks.CDL_GENERAL_HEADERS, [
            f'CDL-{i:03d}', '1', 'CDL', section, f'Fixture CDL question {i}?',
            'One', 'Two', 'Six', 'Ten', 'C', 'Temporary fixture explanation.',
            '49 CFR 383.111', URL, 'Regulation', '', ''])))
    return out


def card_rows(topics):
    hdr = banks.CARD_GENERAL_HEADERS + banks.DP_IMAGE_HEADERS
    return [dict(zip(hdr, [f'FC-CDL-{i:03d}', 'CDL', t, f'Fixture term {i}', f'Fixture definition {i}.', '', '',
                           '49 CFR 383.111', URL, 'Regulation', '', ''])) for i, t in enumerate(topics, 1)]


def write(path, items, headers, reviewed=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=headers + (['Reviewed'] if reviewed else []))
        w.writeheader()
        w.writerows(items)


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def fixture_build(target, live=False):
    """Copy the site to target, add two questions and one card per CDL test, and build it. Returns dist.
    live: set the CDL family and all eight tests live; otherwise all of it hidden, whatever the real registry
    says (core tests went live in #1365), so the fixture tests the hidden preview."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    reg = load(target / 'site/content/fields.json')
    for x in reg['exams']:
        if x['prefix'] == 'CDL':
            x['live'] = live
    reg['families'][0]['live'] = live
    (target / 'site/content/fields.json').write_text(json.dumps(reg, indent=2))
    qs = []
    for i, sec in enumerate(SLUGS):
        qs += rows(2, 2 * i + 1, sec)
    write(target / 'site/data/CDL_General_Bank.csv', qs, banks.CDL_GENERAL_HEADERS, reviewed=False)
    write(target / 'site/data/CDL_Cards.csv', card_rows(list(SLUGS)), banks.CARD_GENERAL_HEADERS + banks.DP_IMAGE_HEADERS,
          reviewed=False)
    for name in ('cheat_sheets.json', 'cheat_topics.json'):  # the real CDL sheets cite real cards, not these fixtures
        path = target / 'site/content' / name
        data = load(path)
        data = {k: v for k, v in data.items() if not (k.startswith('cdl-') or (isinstance(v, dict) and str(v.get('exam', '')).startswith('cdl-')))}
        path.write_text(json.dumps(data, indent=1))
    subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
    return target / 'site/dist'


class CDL(unittest.TestCase):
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
        cfg = banks.EXAMS['CDL']
        self.assertEqual(banks.exam_for_file('incoming/CDL_General_1.csv'), 'CDL')
        self.assertIsNone(cfg['state_bank'])
        for name in (cfg['general_bank'], 'CDL_Cards.csv'):
            for folder in ('question-bank', 'site/data'):
                self.assertTrue((ROOT / folder / name).exists(), name)
            self.assertEqual((ROOT / 'question-bank' / name).read_bytes(), (ROOT / 'site/data' / name).read_bytes())
        reg = load(ROOT / 'site/content/fields.json')
        xs = [x for x in reg['exams'] if x['prefix'] == 'CDL']
        self.assertEqual([x['bank_section'] for x in xs], list(banks.CDL_SECTIONS))  # validator and site agree
        for x in xs:  # core tests live since launch 1 (#1365), endorsements since launch 2 (#1377)
            self.assertTrue(x['live'], x['slug'])
            self.assertEqual(x['slug'], SLUGS[x['bank_section']])
            self.assertEqual(x['facts']['questions'], COUNTS.get(x['bank_section'], 20))
            self.assertEqual(x['facts']['passing_score'], 80)  # 49 CFR 383.135
            self.assertEqual(x['bank'], cfg['general_bank'])
        fam = next(f for f in reg['families'] if f['slug'] == 'cdl')
        self.assertEqual(fam['exams'], list(SLUGS.values()))
        self.assertTrue(fam['live'])  # live since launch 1 (#1365)

    def test_family_facts(self):
        fl, xs = fields.load(str(ROOT / 'site/content'), str(ROOT / 'site/data'), CRED)
        fam = next(f for f in fl if f['slug'] == 'transportation')['families'][0]
        self.assertEqual(len(fam['state_facts']), 51)
        self.assertTrue(all(x['family'] == 'cdl' for x in xs if x['prefix'] == 'CDL'))
        self.assertIsNone(next(x for x in xs if x['slug'] == 'drivers-permit')['family'])
        data = load(ROOT / 'site/content/cdl_exams.json')
        for bad in ({'agency': ''}, {'official_page': 'http://x'}, {'sources': []}, {'sources': ['http://x']},
                    {'state_notes': 'caf\u00e9'}):
            broken = json.loads(json.dumps(data))
            broken['states']['TX'].update(bad)
            Path('content').mkdir(exist_ok=True)
            Path('content/cdl_exams.json').write_text(json.dumps(broken))
            with self.assertRaises(fields.RegistryError, msg=bad):
                fields.load_family_facts('content', {'slug': 'cdl', 'state_facts': 'cdl_exams.json'})
        del data['states']['WY']
        Path('content/cdl_exams.json').write_text(json.dumps(data))
        with self.assertRaises(fields.RegistryError):
            fields.load_family_facts('content', {'slug': 'cdl', 'state_facts': 'cdl_exams.json'})

    def registry_variant(self, change, data_rows=None):
        """Load a copy of the real registry after change(reg) mutates it; returns (fields, exams)."""
        shutil.copytree(ROOT / 'site/content', 'content', dirs_exist_ok=True)
        shutil.copytree(ROOT / 'site/data', 'data', dirs_exist_ok=True)
        shutil.copytree(ROOT / 'site/src/q-img', 'src/q-img', dirs_exist_ok=True)  # question images are checked too
        reg = load('content/fields.json')
        for x in reg['exams']:  # fixture banks hold a few rows per test: start hidden, as before launch (#1365)
            if x['prefix'] == 'CDL':
                x['live'] = False
        for fam in reg.get('families', []):
            fam['live'] = False
        change(reg)
        Path('content/fields.json').write_text(json.dumps(reg))
        if data_rows is not None:
            write('data/CDL_General_Bank.csv', data_rows, banks.CDL_GENERAL_HEADERS, reviewed=False)
        return fields.load('content', 'data', CRED)

    def test_section_filtering(self):
        data = rows(3) + rows(2, 4, 'Air Brakes') + rows(1, 6, 'School Bus')
        data.append(dict(rows(1, 7, 'HazMat')[0], **{'Source Type': 'Secondary - fixture'}))  # hidden
        _, xs = self.registry_variant(lambda r: None, data)
        got = {x['slug']: [q['id'] for q in x['qs']] for x in xs if x['prefix'] == 'CDL'}
        self.assertEqual(got['cdl-general-knowledge'], ['CDL-001', 'CDL-002', 'CDL-003'])
        self.assertEqual(got['cdl-air-brakes'], ['CDL-004', 'CDL-005'])
        self.assertEqual(got['cdl-school-bus'], ['CDL-006'])
        self.assertEqual(got['cdl-hazmat'], [])

    def test_registry_rejects(self):
        def exam(reg, slug):
            return next(x for x in reg['exams'] if x['slug'] == slug)
        cases = [
            ('Section', lambda r: None, rows(1, 1, 'Hazmat')),  # not one of the eight tests
            ('national exams only', lambda r: exam(r, 'cdl-tank').update(kind='state-run', state_bank='X.csv',
                                                                facts=dict(exam(r, 'cdl-tank')['facts'], questions=25, state_questions=5)), None),
            ('sections', lambda r: exam(r, 'cdl-tank').update(sections={'Tank': {'name': 'Tank', 'count': 10},
                                                                       'HazMat': {'name': 'HazMat', 'count': 10}}), None),
            ('share a prefix', lambda r: exam(r, 'cdl-tank').update(bank_section='HazMat',
                                                                    sections={'HazMat': {'name': 'HazMat', 'count': 20}}), None),
            ('share a prefix', lambda r: exam(r, 'cdl-tank').pop('bank_section'), None),
            ('share a prefix', lambda r: exam(r, 'cdl-tank').update(bank='Other.csv'), None),
            ('not an exam', lambda r: r['families'][0]['exams'].append('nope'), None),
            ('already in family', lambda r: r['families'].append(dict(r['families'][0], slug='cdl-2')), None),
            ('unique', lambda r: r['families'].append(dict(r['families'][0], slug='cdl-tank', exams=['cdl-tank'])), None),
            ('missing', lambda r: r['families'][0].pop('state_facts'), None),
            ('outside the family', lambda r: r['families'][0].update(exams=[e for e in r['families'][0]['exams'] if e != 'cdl-tank']), None),
        ]
        for needle, change, data in cases:
            with self.subTest(needle=needle):
                with self.assertRaises(fields.RegistryError) as ctx:
                    self.registry_variant(change, data)
                self.assertIn(needle, str(ctx.exception))

    def test_batch_validate_and_merge(self):
        p = Path('incoming/CDL_General_1.csv')
        write(p, rows(2) + rows(1, 3, 'Air Brakes'), banks.CDL_GENERAL_HEADERS)
        self.assertEqual(self.check(p), [])
        ok, info = merge_wave.merge_one(str(p))
        self.assertTrue(ok, info)
        a, b = (Path(x) for x in banks.bank_paths('CDL', 'general'))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(validator.load_bank('CDL', 'general')[1], {'CDL': 3})
        for col, val in [('Section', 'Hazmat'), ('Line', 'Drivers Permit'), ('ID', 'CDL-1'), ('Batch', '2'),
                         ('Source URL', 'http://x'), ('Source Type', 'Guess'), ('Image Alt', 'alt with no image')]:
            bad = rows(1, 4)
            bad[0][col] = val
            write(Path('incoming/CDL_General_2.csv'), bad, banks.CDL_GENERAL_HEADERS)
            if col == 'Batch':
                bad[0]['Batch'] = '9'
                write(Path('incoming/CDL_General_2.csv'), bad, banks.CDL_GENERAL_HEADERS)
            self.assertTrue(self.check('incoming/CDL_General_2.csv'), (col, val))
        write(Path('incoming/CDL_Batch_1.csv'), rows(1, 4), banks.CDL_GENERAL_HEADERS)
        self.assertTrue(self.check('incoming/CDL_Batch_1.csv'))  # name must be CDL_General_N.csv

    def test_four_digit_ids(self):  # #1421: the eight tests outgrew CDL-999
        rx = banks.EXAMS['CDL']['general_id']
        for good in ('CDL-001', 'CDL-999', 'CDL-1000', 'CDL-9999'):
            self.assertTrue(rx.match(good), good)
        for bad in ('CDL-01', 'CDL-0999', 'CDL-10000', 'CDL-1A00'):
            self.assertIsNone(rx.match(bad), bad)
        self.assertIsNone(banks.EXAMS['DP']['general_id'].match('DP-1000'))  # other banks keep three digits
        data = [dict(r, ID=f'CDL-{n}') for r, n in zip(rows(3), (998, 999, 1000))]
        _, xs = self.registry_variant(lambda r: None, data)
        self.assertEqual([q['id'] for q in next(x for x in xs if x['slug'] == 'cdl-general-knowledge')['qs']],
                         ['CDL-998', 'CDL-999', 'CDL-1000'])
        bank = [dict(r, ID=f'CDL-{n:03d}') for n, r in enumerate(rows(999), 1)]
        write(Path(banks.bank_paths('CDL', 'general')[0]), bank, banks.CDL_GENERAL_HEADERS, reviewed=False)
        write(Path(banks.bank_paths('CDL', 'general')[1]), bank, banks.CDL_GENERAL_HEADERS, reviewed=False)
        p = Path('incoming/CDL_General_2.csv')
        write(p, [dict(r, ID=f'CDL-{n}', Batch='2') for r, n in zip(rows(2), (1000, 1001))], banks.CDL_GENERAL_HEADERS)
        self.assertEqual(self.check(p), [])
        write(p, [dict(r, ID='CDL-1002', Batch='2') for r in rows(1)], banks.CDL_GENERAL_HEADERS)
        self.assertTrue(any('CDL-1000' in m for m in self.check(p)))  # the sequence still holds past 999

    def test_cards_names(self):
        self.assertEqual(cards.parse_name('incoming/FC_CDL_1.csv')[:3], ('CDL', 'general', 1))
        self.assertIsNone(cards.parse_name('incoming/FC_CDL_Wave_1_CA.csv'))  # no state deck
        self.assertEqual(cards.id_pattern('CDL', 'general').match('FC-CDL-001').groups(), ('CDL', '001'))
        self.assertIsNone(cards.id_pattern('DP', 'general').match('FC-CDL-001'))

    def test_launch_registry(self):
        """Launch 1 (#1365) and launch 2 (#1377): the family and all eight tests are live."""
        reg = load(ROOT / 'site/content/fields.json')
        live = {x['slug']: x['live'] for x in reg['exams'] if x['prefix'] == 'CDL'}
        self.assertEqual({s for s, v in live.items() if v}, set(SLUGS.values()))
        self.assertTrue(next(f for f in reg['families'] if f['slug'] == 'cdl')['live'])

    def test_hidden_build(self):
        dist = fixture_build('b')
        sitemap = (dist / 'sitemap-all.xml').read_text()
        for i, (sec, slug) in enumerate(SLUGS.items()):
            page = dist / f'{slug}-practice-test.html'
            self.assertTrue(page.exists(), page)
            text = page.read_text()
            self.assertIn('noindex', text)  # hidden until launch
            self.assertNotIn(slug, sitemap)
            qjs = (dist / f'assets/q-{slug}.js').read_text()
            ids = sorted(set(re.findall(r'CDL-\d{3}', qjs)))
            self.assertEqual(ids, [f'CDL-{2 * i + 1:03d}', f'CDL-{2 * i + 2:03d}'], slug)  # its own test only
            spec = json.loads(html.unescape(re.search(r'data-securities="([^"]+)"', text).group(1)))
            self.assertEqual(spec['passing_score'], 80)
            self.assertEqual(list(spec['functions']), [sec])
            self.assertEqual(spec['functions'][sec]['count'], COUNTS.get(sec, 20))
        for page in ('index.html', 'exams.html'):
            self.assertNotIn('cdl-', (dist / page).read_text())
        for i, slug in enumerate(SLUGS.values()):  # each hidden preview deck (#1204) holds only its own test's card
            terms = sorted(set(re.findall(r'Fixture term \d+', (dist / f'assets/q-fc-{slug}.js').read_text())))
            self.assertEqual(terms, [f'Fixture term {i + 1}'], slug)
        # site section (#1364): hub and 51 state pages, hidden like the tests
        hub = (dist / 'cdl-practice-tests.html').read_text()
        self.assertIn('noindex', hub)
        for slug in SLUGS.values():
            self.assertIn(f'href="/{slug}-practice-test"', hub)
        self.assertIn('id="which-tests"', hub)
        self.assertIn('id="federal"', hub)
        states = sorted((dist / 'states').glob('*-cdl-requirements.html'))
        self.assertEqual(len(states), 51)
        self.assertNotIn('cdl-requirements', sitemap)
        self.assertNotIn('cdl-practice-tests', sitemap)
        tx = (dist / 'states/texas-cdl-requirements.html').read_text()
        self.assertIn('noindex', tx)
        self.assertIn('Texas Department of Public Safety', tx)
        self.assertIn('href="/cdl-general-knowledge-practice-test"', tx)
        self.assertIn('href="/cdl-practice-tests#states"', tx)
        gk = (dist / 'cdl-general-knowledge-practice-test.html').read_text()
        self.assertIn('href="/cdl-practice-tests">CDL</a>', gk)  # tests sit under the hub in the breadcrumb
        self.assertNotIn('cdl-practice-tests', (dist / 'transportation.html').read_text())

    def test_live_family(self):
        dist = fixture_build('b', live=True)
        sitemap = (dist / 'sitemap-all.xml').read_text()
        self.assertIn('cdl-practice-tests', sitemap)
        self.assertNotIn('texas-cdl-requirements', sitemap)  # #1760: state requirement pages are noindex, out of the sitemaps
        self.assertIn('noindex', (dist / 'states/texas-cdl-requirements.html').read_text())
        self.assertNotIn('noindex', (dist / 'cdl-practice-tests.html').read_text())
        field = (dist / 'transportation.html').read_text()
        self.assertIn('href="/cdl-practice-tests"', field)  # one family card on the field page
        self.assertNotIn('href="/cdl-tank-practice-test"', field)  # not eight separate test cards

    def test_cheat_sheets_use_deck_cards(self):
        # #1363, #1376: the build only shows a CDL sheet as a preview once every card it cites is in the deck, and
        # skips it quietly otherwise, so check the sheets here with the build's rules. Every ID is a card of that
        # test (merged, or in a pending FC_CDL_ file); an ID in neither must come after the last merged card (its
        # batch is still an open PR). No ID twice, short wording plain ASCII and shorter than the card, and figure
        # numbers backed by their cards.
        import cheat_visuals  # site/, on sys.path above
        deck = {}
        for path in [ROOT / 'question-bank/CDL_Cards.csv', *sorted((ROOT / 'incoming').glob('FC_CDL_*.csv'))]:
            with open(path, newline='', encoding='utf-8') as f:
                deck.update({r['ID']: r for r in csv.DictReader(f)})
        top = max(int(i.split('-')[-1]) for i in deck)
        section = {x['slug']: x['bank_section'] for x in load(ROOT / 'site/content/fields.json')['exams'] if x['prefix'] == 'CDL'}
        main = {k: v for k, v in load(ROOT / 'site/content/cheat_sheets.json').items() if k.startswith('cdl-')}
        topics = {k: t for k, t in load(ROOT / 'site/content/cheat_topics.json').items()
                  if not k.startswith('_') and t['exam'].startswith('cdl-')}
        for k in main:
            self.assertIn(k, section, f'{k}: a main sheet is keyed by a CDL test slug')
        pending = set()

        def card(name, exam, i):
            if i not in deck:
                self.assertGreater(int(i.split('-')[-1]), top, f'{name}: {i} is not a CDL card')
                pending.add(i)
                return None
            self.assertEqual(deck[i]['Topic'], section[exam], f'{name}: {i} belongs to the {deck[i]["Topic"]} deck')
            return deck[i]
        for name, exam, secs in [(k, k, v) for k, v in main.items()] + [(k, t['exam'], t['sections']) for k, t in topics.items()]:
            seen = set()
            for _h, ids in secs:
                for i, short in ids:
                    self.assertNotIn(i, seen, f'{name}: {i} listed twice')
                    seen.add(i)
                    c = card(name, exam, i)
                    self.assertTrue(short.isascii(), f'{name}: {i}')
                    if c:
                        self.assertLess(len(short), len(c['Definition']), f'{name}: {i} short wording')
        for k, t in topics.items():
            self.assertTrue(k.startswith(t['exam'] + '-'), k)
            self.assertIn(t['exam'], main, f'{k}: its test needs a main sheet')
            for fig in t['figures']:
                self.assertIn(fig['type'], cheat_visuals.RENDER, k)
                self.assertTrue(fig.get('cards'), f'{k}: {fig["title"]}')
                cards = [card(k, t['exam'], i) for i in fig['cards']]
                if fig['type'] == 'card_images':  # #1376: the figure shows each card's own picture
                    for i, c in zip(fig['cards'], cards):
                        self.assertTrue(c is None or c['Image'], f'{k}: {i} has no image')
                if all(cards):
                    corpus = ' '.join(c['Term'] + ' ' + c['Definition'] for c in cards)
                    self.assertEqual(cheat_visuals.unsourced_numbers(fig, corpus), [], f'{k}: {fig["title"]}')
        if pending:
            print(f'CDL cheat sheets: {len(pending)} cited cards still in open card PRs')

if __name__ == '__main__':
    unittest.main()
