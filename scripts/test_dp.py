"""Driver permit pipeline regressions (setup #1163, master #1161). Fixtures stay in temporary directories."""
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

URL = 'https://mutcd.fhwa.dot.gov/kno_11th_Editionr1.htm'
STATE_URL = 'https://www.flhsmv.gov/driver-licenses-id-cards/'


def general_rows(n=3, start=1, section='Regulatory signs', image=''):
    out = []
    for i in range(start, start + n):
        out.append(dict(zip(banks.DP_GENERAL_HEADERS, [
            f'DP-{i:03d}', '1', 'Drivers Permit', section, f'Fixture sign question {i}?',
            'One', 'Two', 'Six', 'Ten', 'A', 'Temporary fixture explanation.',
            'MUTCD 2B.04', URL, 'Official guidance', image, 'Red eight-sided sign' if image else ''])))
    return out


def state_rows(st='FL', n=3, start=1):
    out = []
    for i in range(start, start + n):
        out.append(dict(zip(banks.DP_STATE_HEADERS, [
            f'DP-{st}-{i:03d}', st, 'Right of way', f'Fixture {st} state question {i}?',
            'One', 'Two', 'Six', 'Ten', 'B', 'Temporary fixture explanation.',
            'Fixture manual section', STATE_URL, 'Official guidance', '', ''])))
    return out


def write(path, items, headers, reviewed=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=headers + (['Reviewed'] if reviewed else []))
        w.writeheader()
        w.writerows(items)


# A plain octagon standing in for a real FHWA sign file in fixtures only.
FIXTURE_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><polygon points="30,0 70,0 100,30 100,70 70,100 30,100 0,70 0,30" fill="#c1272d"/></svg>\n'


def add_image(root, name='stop-sign.svg'):
    d = Path(root) / 'site/src/q-img'
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(FIXTURE_SVG)


def fixture_build(target, image=True):
    """Copy the site to target, add driver permit fixture rows (FL, CA, NY; one national row with an image
    when image is True) and build it. Returns the dist folder."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    rows = general_rows(4) + general_rows(4, 5, 'Warning and guide signs') + general_rows(2, 9, 'Signals and markings') + \
        general_rows(2, 11, 'Safe driving')
    if image:
        rows[0].update({'Image': 'stop-sign.svg', 'Image Alt': 'Red eight-sided sign'})
        add_image(target)
    write(target / 'site/data/DP_General_Bank.csv', rows, banks.DP_GENERAL_HEADERS, reviewed=False)
    write(target / 'site/data/DP_State_Questions.csv', state_rows('FL') + state_rows('CA') + state_rows('NY'),
          banks.DP_STATE_HEADERS, reviewed=False)
    subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
    return target / 'site/dist'


def load(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def registry_exam():
    return next(x for x in load(ROOT / 'site/content/fields.json')['exams'] if x['slug'] == 'drivers-permit')


class DriversPermit(unittest.TestCase):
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
        cfg = banks.EXAMS['DP']
        self.assertEqual(banks.exam_for_file('incoming/DP_General_1.csv'), 'DP')
        self.assertEqual(banks.exam_for_file('incoming/DP_Wave_1_CA.csv'), 'DP')
        for name in (cfg['general_bank'], cfg['state_bank'], 'DP_Cards.csv', 'DP_State_Cards.csv'):
            for folder in ('question-bank', 'site/data'):
                self.assertTrue((ROOT / folder / name).exists(), name)
            self.assertEqual((ROOT / 'question-bank' / name).read_bytes(), (ROOT / 'site/data' / name).read_bytes())
        x = registry_exam()
        self.assertTrue(x['live'])  # launched #1205
        self.assertEqual((x['prefix'], x['bank'], x['state_bank']), ('DP', cfg['general_bank'], cfg['state_bank']))
        self.assertEqual(tuple(x['sections']), banks.DP_SECTIONS)  # validator and site agree on the national sections
        field = next(f for f in load(ROOT / 'site/content/fields.json')['fields'] if f['slug'] == x['field'])
        self.assertIsNone(field['credential'])  # non-finance field: name-only byline (#1123)

    def test_state_facts_file(self):
        x = fields.load(str(ROOT / 'site/content'), str(ROOT / 'site/data'), {'insurance', 'securities'})[1]
        dp = next(e for e in x if e['slug'] == 'drivers-permit')
        self.assertEqual(len(dp['state_facts']), 51)
        self.assertEqual(dp['state_facts']['FL']['questions'], 50)
        self.assertEqual(dp['national_share'], 25)
        data = load(ROOT / 'site/content/permit_exams.json')
        for bad in ({'questions': '50'}, {'passing_pct': 180}, {'official_page': 'http://x'}, {'agency': 'caf\u00e9'}):
            broken = json.loads(json.dumps(data))
            broken['states']['FL'].update(bad)
            Path('content').mkdir(exist_ok=True)
            Path('content/permit_exams.json').write_text(json.dumps(broken))
            with self.assertRaises(fields.RegistryError, msg=bad):
                fields.load_state_facts('content', {'slug': 'drivers-permit', 'state_facts': 'permit_exams.json'})
        del data['states']['WY']
        Path('content/permit_exams.json').write_text(json.dumps(data))
        with self.assertRaises(fields.RegistryError):
            fields.load_state_facts('content', {'slug': 'drivers-permit', 'state_facts': 'permit_exams.json'})

    def test_national_batch_and_images(self):
        p = Path('incoming/DP_General_1.csv')
        rows = general_rows() + general_rows(1, 4, 'Warning and guide signs', 'stop-sign.svg')
        write(p, rows, banks.DP_GENERAL_HEADERS)
        self.assertTrue(any('missing' in e for e in self.check(p)))  # the image file must come with the rows (#1164)
        add_image('.')
        self.assertEqual(self.check(p), [])
        big = Path('site/src/q-img/big-sign.svg')
        big.write_text('<svg>' + ' ' * (validator.IMAGE_MAX_BYTES + 1) + '</svg>')
        rows[-1]['Image'] = 'big-sign.svg'
        write(p, rows, banks.DP_GENERAL_HEADERS)
        self.assertTrue(any('KB' in e for e in self.check(p)))
        big.unlink()
        rows[-1]['Image'] = 'stop-sign.svg'
        write(p, rows, banks.DP_GENERAL_HEADERS)
        self.assertEqual(self.check(p), [])
        ok, info = merge_wave.merge_one(str(p))
        self.assertTrue(ok, info)
        a, b = (Path(x) for x in banks.bank_paths('DP', 'general'))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(validator.load_bank('DP', 'general')[1], {'DP': 4})

    def test_national_rejects(self):
        p = Path('incoming/DP_General_1.csv')
        for col, val in [('Section', 'Road signs'), ('Line', 'Real Estate'), ('ID', 'DP-CA-001'), ('Batch', '2'),
                         ('Source URL', 'http://x'), ('Source Type', 'Guess'), ('Image', 'Stop Sign.SVG'),
                         ('Image Alt', 'alt with no image')]:
            rows = general_rows()
            rows[0][col] = val
            write(p, rows, banks.DP_GENERAL_HEADERS)
            self.assertTrue(self.check(p), (col, val))
        rows = general_rows()
        rows[0]['Image'] = 'stop-sign.svg'  # image without alt text
        write(p, rows, banks.DP_GENERAL_HEADERS)
        self.assertTrue(any('Image Alt' in e for e in self.check(p)))
        write(Path('incoming/DP_General_X.csv'), general_rows(), banks.DP_GENERAL_HEADERS)
        self.assertTrue(self.check('incoming/DP_General_X.csv'))

    def test_state_wave(self):
        p = Path('incoming/DP_Wave_1_FL.csv')
        write(p, state_rows(), banks.DP_STATE_HEADERS)
        self.assertEqual(self.check(p), [])
        ok, info = merge_wave.merge_one(str(p))
        self.assertTrue(ok, info)
        self.assertEqual(validator.load_bank('DP', 'state')[1], {'FL': 3})
        for other in ('LH', 'PC', 'RE'):
            self.assertIsNone(banks.EXAMS[other]['state_id'].match('DP-FL-001'))
        write(p, state_rows('CA'), banks.DP_STATE_HEADERS)  # CA rows in an FL-named file
        self.assertTrue(self.check(p))
        rows = state_rows()
        rows[0]['Source URL'] = ''
        write(p, rows, banks.DP_STATE_HEADERS)
        self.assertTrue(self.check(p))

    def test_cards_names(self):
        self.assertEqual(cards.parse_name('incoming/FC_DP_1.csv')[:3], ('DP', 'general', 1))
        self.assertEqual(cards.parse_name('incoming/FC_DP_Wave_2_CA-TX.csv')[:3], ('DP', 'state', 2))
        self.assertEqual(cards.id_pattern('DP', 'general').match('FC-DP-001').groups(), ('DP', '001'))
        self.assertEqual(cards.id_pattern('DP', 'state').match('FC-DP-CA-001').groups(), ('CA', '001'))
        self.assertIsNone(cards.id_pattern('RE', 'general').match('FC-DP-001'))

    def test_card_images(self):
        """#1226: DP card banks end with Image, Image Alt; card files may carry them or leave both columns off."""
        qb = Path('question-bank'); qb.mkdir()
        write(qb / 'DP_General_Bank.csv', general_rows(), banks.DP_GENERAL_HEADERS, reviewed=False)
        for p in banks.card_bank_paths('DP', 'general'):
            write(p, [], cards.headers_for('DP', 'general'), reviewed=False)
        self.assertEqual(cards.headers_for('DP', 'general')[-2:], ['Image', 'Image Alt'])
        self.assertEqual(cards.headers_for('LH', 'general'), banks.CARD_GENERAL_HEADERS)  # other decks unchanged
        full = cards.headers_for('DP', 'general')
        short = cards.headers_for('DP', 'general', images=False)

        def card(n, img='', alt=''):
            return dict(zip(full, [f'FC-DP-{n:03d}', 'Drivers Permit', 'Regulatory signs', f'Fixture sign term {n}',
                                   'A temporary definition for the test.', '', '', '', '', '', img, alt]))

        def check(rows, header=full):
            path = Path('incoming/FC_DP_1.csv')
            write(path, [{k: r[k] for k in header} for r in rows], header, reviewed=False)
            cards.reset_validation(); cards.validate(str(path))
            return cards.errors

        rows = [card(1, 'stop-sign.svg', 'Red eight-sided sign'), card(2)]
        self.assertTrue(any('missing' in e for e in check(rows)))  # the file comes with the cards
        add_image('.')
        self.assertEqual(check(rows), [])
        self.assertEqual(check([card(1)], short), [])  # a file without the image columns is fine
        for img, alt, text in [('stop-sign.svg', '', 'needs Image Alt'), ('', 'Red sign', 'Image is blank'),
                               ('Stop Sign.SVG', 'Red sign', 'lower-case')]:
            self.assertTrue(any(text in e for e in check([card(1, img, alt)])), (img, alt))
        check(rows)
        ok, info = cards.merge_one('incoming/FC_DP_1.csv')
        self.assertTrue(ok, info)
        a, b = (Path(x) for x in banks.card_bank_paths('DP', 'general'))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual([r['Image'] for r in cards.read_dicts(a)], ['stop-sign.svg', ''])
        write('incoming/FC_DP_2.csv', [{k: card(3)[k] for k in short}], short, reviewed=False)
        ok, info = cards.merge_one('incoming/FC_DP_2.csv')  # a short file still fills the bank's image columns
        self.assertTrue(ok, info)
        self.assertEqual([r['Image Alt'] for r in cards.read_dicts(a)], ['Red eight-sided sign', '', ''])
        self.assertEqual(cards.read_csv(a)[0], full)

    def test_build_uses_state_facts(self):
        dist = fixture_build('b')
        # question images (#1164): only referenced files are copied, and the question carries file and alt text
        # Other exams' image questions (CDL placards, gauges) ship in the same folder, so compare against every
        # image any question bank references rather than a fixed list.
        referenced = set()
        for f in (dist / 'assets').glob('q-*.js'):
            referenced |= set(re.findall(r'"img":"([^"]+)"', f.read_text()))
        # NCLEX hot spot items (#1567) carry their image as "image" in the pages that show them
        for f in dist.glob('*.html'):
            referenced |= set(re.findall(r'"image":"([^"]+)"', f.read_text()))
        copied = sorted(p.name for p in (dist / 'assets/q-img').iterdir())
        self.assertIn('stop-sign.svg', copied)
        self.assertEqual(copied, sorted(referenced))
        qjs = (dist / 'assets/q-drivers-permit.js').read_text()
        self.assertIn('"img":"stop-sign.svg"', qjs)
        self.assertIn('"alt":"Red eight-sided sign"', qjs)
        self.assertEqual(qjs.count('"img"'), 1)
        hub = dist / 'drivers-permit-practice-test.html'
        fl = dist / 'states/florida-drivers-permit-practice-exam.html'
        ca = dist / 'states/california-drivers-permit-practice-exam.html'
        for page in (hub, fl, ca):
            self.assertTrue(page.exists(), page)
            self.assertNotIn('noindex', page.read_text())  # live since launch #1205
        sitemap = (dist / 'sitemap-all.xml').read_text()
        for page in ('drivers-permit-practice-test', 'states/florida-drivers-permit-practice-exam', 'transportation'):
            self.assertIn(f'https://passthelicense.com/{page}<', sitemap)
        self.assertIn('drivers-permit-practice-test', (dist / 'exams.html').read_text())
        self.assertIn('Set by each state', hub.read_text())

        def spec(page):
            raw = re.search(r'data-securities="([^"]+)"', page.read_text()).group(1)
            return json.loads(html.unescape(raw))
        s = spec(fl)  # Florida: 50 questions, 80% -> 13 national (25%, half up) plus up to 37 state
        national = sum(v['count'] for k, v in s['functions'].items() if 'state portion' not in k)
        self.assertEqual(national, 13)
        self.assertEqual(s['passing_score'], 80)
        self.assertEqual(s['functions']['Florida state portion']['count'], 3)  # only 3 fixture rows
        self.assertTrue(s['source_url'].startswith('https://www.flhsmv.gov/'))
        self.assertIn('40 of 50 (80%)', fl.read_text())
        s = spec(ca)  # California publishes no count: fallback practice set, the state's own passing score
        national = sum(v['count'] for k, v in s['functions'].items() if 'state portion' not in k)
        self.assertEqual(national, 10)
        self.assertEqual(s['passing_score'], 80)
        self.assertIn('Not published by the state', ca.read_text())
        self.assertEqual(spec(dist / 'states/new-york-drivers-permit-practice-exam.html')['passing_score'], 70)


    def test_build_stops_on_a_broken_image(self):
        for change in ({'Image': 'zz-not-in-q-img.svg', 'Image Alt': 'Red sign'},  # file not added
                       {'Image': 'Stop.SVG', 'Image Alt': 'Red sign'}, {'Image': '', 'Image Alt': 'Red sign'}):
            target = Path('broken') / str(len(change['Image']) + len(change['Image Alt']))
            shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
            rows = general_rows(1)
            rows[0].update(change)
            write(target / 'site/data/DP_General_Bank.csv', rows, banks.DP_GENERAL_HEADERS, reviewed=False)
            done = subprocess.run([sys.executable, str(target / 'site/build.py')], capture_output=True, text=True)
            self.assertNotEqual(done.returncode, 0, change)
            self.assertRegex(done.stdout + done.stderr, r'DP-001 in DP_General_Bank.csv: (Image|image)', change)

    def test_cheat_sheets_use_deck_cards(self):
        # #1203: the build skips the permit sheets until the exam and its deck are live (#1204, #1205), so check
        # them here with the build's own rules: every ID is a permit card (merged, or in a pending FC_DP_ file),
        # no ID twice, short wording plain ASCII and shorter than the card, figure numbers backed by their cards.
        import cheat_visuals  # site/, on sys.path above
        deck = {}
        for path in [ROOT / 'question-bank/DP_Cards.csv', *sorted((ROOT / 'incoming').glob('FC_DP_*.csv'))]:
            with open(path, newline='', encoding='utf-8') as f:
                deck.update({r['ID']: r for r in csv.DictReader(f)})
        main = json.loads((ROOT / 'site/content/cheat_sheets.json').read_text()).get('drivers-permit')
        topics = {k: t for k, t in json.loads((ROOT / 'site/content/cheat_topics.json').read_text()).items()
                  if not k.startswith('_') and t['exam'] == 'drivers-permit'}
        self.assertIsNotNone(main, 'driver permit main cheat sheet (#1203)')
        for name, secs in [('drivers-permit', main)] + [(k, t['sections']) for k, t in topics.items()]:
            seen = set()
            for _h, ids in secs:
                for ent in ids:
                    i, short = (ent, '') if isinstance(ent, str) else ent
                    self.assertTrue(i in deck, f'{name}: {i} is not a permit card')
                    self.assertNotIn(i, seen, f'{name}: {i} listed twice')
                    seen.add(i)
                    if short:
                        self.assertTrue(short.isascii(), f'{name}: {i}')
                        self.assertLess(len(short), len(deck[i]['Definition']), f'{name}: {i} short wording')
        for k, t in topics.items():
            self.assertTrue(k.startswith('drivers-permit-'), k)
            for fig in t['figures']:
                self.assertIn(fig['type'], cheat_visuals.RENDER, k)
                self.assertTrue(fig.get('cards'), f'{k}: {fig["title"]}')
                for i in fig['cards']:
                    self.assertTrue(i in deck, f'{k}: {i} is not a permit card')
                corpus = ' '.join(deck[i]['Term'] + ' ' + deck[i]['Definition'] for i in fig['cards'])
                self.assertEqual(cheat_visuals.unsourced_numbers(fig, corpus), [], f'{k}: {fig["title"]}')


if __name__ == '__main__':
    # --browser-fixture DIR: build the hidden driver permit fixture (with a question image) for
    # scripts/test_question_images_browser.cjs (#1164).
    if len(sys.argv) == 3 and sys.argv[1] == '--browser-fixture':
        print(fixture_build(sys.argv[2]))
    else:
        unittest.main()
