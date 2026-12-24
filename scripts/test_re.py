"""Real estate pipeline regressions (setup #898). Fixtures stay in temporary directories."""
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
import realestate

URL = 'https://www.hud.gov/program_offices/fair_housing_equal_opp/fair_housing_act_overview'


def general_rows(n=3, start=1):
    out = []
    for i in range(start, start + n):
        out.append(dict(zip(banks.RE_GENERAL_HEADERS, [
            f'RE-{i:03d}', '1', 'Real Estate', 'Property characteristics', f'Fixture national question {i}?',
            'One', 'Two', 'Six', 'Ten', 'A', 'Temporary fixture explanation.',
            'Fixture citation', URL, 'Official guidance', 'I', 'I'])))
    return out


def state_rows(st='TX', n=3, start=1):
    out = []
    for i in range(start, start + n):
        out.append(dict(zip(banks.RE_STATE_HEADERS, [
            f'RE-{st}-{i:03d}', st, 'Licensing', f'Fixture state question {i}?',
            'One', 'Two', 'Six', 'Ten', 'B', 'Temporary fixture explanation.',
            'Fixture citation', URL, 'Statute', '', ''])))
    return out


def write(path, items, headers, reviewed=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=headers + (['Reviewed'] if reviewed else []))
        w.writeheader()
        w.writerows(items)


class RealEstate(unittest.TestCase):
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
        cfg = banks.EXAMS['RE']
        self.assertEqual(banks.exam_for_file('incoming/RE_General_1.csv'), 'RE')
        self.assertEqual(banks.exam_for_file('incoming/RE_Wave_1_TX.csv'), 'RE')
        self.assertEqual(cfg['general_bank'], 'RE_General_Bank.csv')
        self.assertEqual(cfg['state_bank'], 'RE_State_Questions.csv')
        self.assertIn(('RE', 'state'), [(p, k) for p, k, _ in banks.all_banks()])
        for name in (cfg['general_bank'], cfg['state_bank'], 'RE_Cards.csv', 'RE_State_Cards.csv'):
            for folder in ('question-bank', 'site/data'):
                self.assertTrue((ROOT / folder / name).exists(), name)
        self.assertEqual((ROOT / 'question-bank/RE_General_Bank.csv').read_bytes(),
                         (ROOT / 'site/data/RE_General_Bank.csv').read_bytes())

    def test_outline_and_mix(self):
        self.assertEqual(sum(n for _, n in realestate.PEARSON.values()), 80)
        self.assertEqual(sum(n for _, n in realestate.PSI.values()), 100)
        for vendor in ('Pearson VUE', 'PSI'):
            self.assertEqual(sum(realestate.section_mix(vendor).values()), 80)
        self.assertEqual(realestate.section_mix('PSI')['V'], 15)
        with self.assertRaises(ValueError):
            realestate.section_mix('State-run')

    def test_definitions_file(self):
        data = realestate.load_definitions()
        self.assertEqual(len(data['states']), 51)
        self.assertEqual(data['states']['TX']['license_name'], 'Sales agent')
        self.assertEqual(data['states']['CA']['vendor'], 'State-run')
        bad = json.loads(json.dumps(data))
        bad['states']['VT'].update(vendor='PSI', vendor_status='to confirm')  # unconfirmed vendor must be rejected (VT confirmed in wave 30)
        self.assertTrue(realestate.check_definitions(bad))

    def test_stacked_batches_chain_ids(self):
        # Batch 2 stacked on an unmerged batch 1 continues its numbering in a full run.
        b1 = general_rows(3, 1)
        b2 = general_rows(2, 4)
        for r in b2:
            r['Batch'] = '2'
        write('incoming/RE_General_1.csv', b1, banks.RE_GENERAL_HEADERS)
        write('incoming/RE_General_2.csv', b2, banks.RE_GENERAL_HEADERS)
        self.assertEqual(validator.main(), 0, validator.errors)
        # Alone, batch 2 still has to start where the bank ends.
        os.remove('incoming/RE_General_1.csv')
        self.assertEqual(validator.main(), 1)
        self.assertTrue(any('breaks sequence' in e for e in validator.errors))

    def test_national_merge_and_dual_tags(self):
        p = Path('incoming/RE_General_1.csv')
        write(p, general_rows(), banks.RE_GENERAL_HEADERS)
        self.assertEqual(self.check(p), [])
        ok, info = merge_wave.merge_one(str(p))
        self.assertTrue(ok, info)
        a, b = (Path(x) for x in banks.bank_paths('RE', 'general'))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(validator.load_bank('RE', 'general')[1], {'RE': 3})
        self.assertTrue(Path('question-bank/waves-archive/RE_General_1.csv').exists())
        # next batch must continue the sequence
        p2 = Path('incoming/RE_General_2.csv')
        rows = general_rows(2, 4)
        for r in rows:
            r['Batch'] = '2'
        write(p2, rows, banks.RE_GENERAL_HEADERS)
        self.assertEqual(self.check(p2), [])

    def test_national_rejects(self):
        p = Path('incoming/RE_General_1.csv')
        for col, val in [('Pearson Section', ''), ('Pearson Section', 'IX'), ('PSI Section', 'XII'),
                         ('PSI Section', ''), ('Line', 'Life'), ('ID', 'RE-TX-001'), ('Batch', '2'),
                         ('Source URL', 'http://x'), ('Source Type', 'Guess'), ('Answer', 'E'), ('Reviewed', 'y')]:
            rows = general_rows()
            rows[0][col] = val
            write(p, rows, banks.RE_GENERAL_HEADERS)
            if col == 'Reviewed':
                rows[0]['Reviewed'] = 'y'
            self.assertTrue(self.check(p), (col, val))
        write(Path('incoming/RE_General_X.csv'), general_rows(), banks.RE_GENERAL_HEADERS)
        self.assertTrue(self.check('incoming/RE_General_X.csv'))

    def test_state_wave(self):
        p = Path('incoming/RE_Wave_1_TX.csv')
        write(p, state_rows(), banks.RE_STATE_HEADERS)
        self.assertEqual(self.check(p), [])
        ok, info = merge_wave.merge_one(str(p))
        self.assertTrue(ok, info)
        a, b = (Path(x) for x in banks.bank_paths('RE', 'state'))
        self.assertEqual(a.read_bytes(), b.read_bytes())
        self.assertEqual(validator.load_bank('RE', 'state')[1], {'TX': 3})
        # LH and PC state ID formats do not collide with RE
        self.assertIsNone(banks.EXAMS['LH']['state_id'].match('RE-TX-001'))
        self.assertIsNone(banks.EXAMS['PC']['state_id'].match('RE-TX-001'))

    def test_state_rejects(self):
        p = Path('incoming/RE_Wave_1_TX.csv')
        for col, val in [('Pearson Section', 'I'), ('PSI Section', 'V'), ('State', 'FL'), ('ID', 'RE-001'),
                         ('Source', ''), ('Source URL', '')]:
            rows = state_rows()
            rows[0][col] = val
            write(p, rows, banks.RE_STATE_HEADERS)
            self.assertTrue(self.check(p), (col, val))
        write(p, state_rows('FL'), banks.RE_STATE_HEADERS)  # FL rows in a TX-named file
        self.assertTrue(self.check(p))
        write(Path('incoming/RE_Wave_1.csv'), state_rows(), banks.RE_STATE_HEADERS)
        self.assertTrue(self.check('incoming/RE_Wave_1.csv'))

    def test_duplicate_scan_sees_re(self):
        os.makedirs('incoming')
        rows = general_rows(2)
        rows[1]['Question'] = rows[0]['Question']
        write('incoming/RE_General_1.csv', rows, banks.RE_GENERAL_HEADERS)
        shutil.copytree(ROOT / 'question-bank', 'question-bank')
        r = subprocess.run([sys.executable, str(ROOT / 'scripts/check_duplicates.py')], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('RE GENERAL', r.stdout)

    def test_cards(self):
        cases = [('incoming/FC_RE_1.csv', banks.CARD_GENERAL_HEADERS, ['FC-RE-001', 'Real Estate', 'Fixture topic', 'Fixture term',
                  'A temporary definition.', '', '', 'Fixture', URL, 'Official guidance']),
                 ('incoming/FC_RE_Wave_1_TX.csv', banks.CARD_STATE_HEADERS, ['FC-RE-TX-001', 'TX', 'Licensing', 'Fixture term',
                  'A temporary definition.', '', 'Fixture', URL, 'Statute'])]
        self.assertEqual(cards.parse_name('incoming/FC_RE_1.csv')[:3], ('RE', 'general', 1))
        self.assertEqual(cards.parse_name('incoming/FC_RE_Wave_2_TX-FL.csv')[:3], ('RE', 'state', 2))
        self.assertEqual(cards.id_pattern('RE', 'general').match('FC-RE-001').groups(), ('RE', '001'))
        self.assertEqual(cards.id_pattern('RE', 'state').match('FC-RE-TX-001').groups(), ('TX', '001'))
        self.assertIsNone(cards.id_pattern('LH', 'general').match('FC-RE-001'))
        # With no question bank rows yet, topics are rejected (cards follow their questions)
        for path, header, row in cases:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', newline='') as fh:
                w = csv.writer(fh)
                w.writerow(header)
                w.writerow(row)
            cards.reset_validation()
            cards.validate(path)
            self.assertTrue(any('not a' in e or 'no Real Estate' in e for e in cards.errors), cards.errors)
        # Once the question banks hold the topics, both card files validate and merge into mirrored banks.
        for folder in ('question-bank', 'site/data'):
            write(f'{folder}/RE_General_Bank.csv', general_rows(1), banks.RE_GENERAL_HEADERS, reviewed=False)
            write(f'{folder}/RE_State_Questions.csv', state_rows(), banks.RE_STATE_HEADERS, reviewed=False)
        for path, header, row in cases:
            row = list(row)
            row[2] = 'Property characteristics' if len(header) == 10 else 'Licensing'
            with open(path, 'w', newline='') as fh:
                w = csv.writer(fh)
                w.writerow(header)
                w.writerow(row)
            ok, info = cards.merge_one(path)
            self.assertTrue(ok, info)
        for kind in ('general', 'state'):
            a, b = (Path(x) for x in banks.card_bank_paths('RE', kind))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            self.assertEqual(len(cards.read_dicts(str(a))), 1)

    def _build(self, target, fixture):
        shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        (target / 'site/content/cheat_sheets.json').write_text('{}\n')
        if fixture:
            write(target / 'site/data/RE_General_Bank.csv', general_rows(), banks.RE_GENERAL_HEADERS, reviewed=False)
            write(target / 'site/data/RE_State_Questions.csv', state_rows(), banks.RE_STATE_HEADERS, reviewed=False)
        env = {k: v for k, v in os.environ.items() if k != 'PTL_PREVIEW_RE'}
        subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL, env=env)
        dist = target / 'site/dist'
        return sorted(str(p.relative_to(dist)) for p in dist.rglob('*') if p.is_file()), dist

    def test_live_build_follows_re_banks(self):
        # Live since #919 (no preview switch): a build adds the hub, national test, sitemap entries and resume
        # routes straight from the banks, and the other exams' pages are the same with any RE bank.
        real_files, real = self._build(Path('real'), False)
        fix_files, fix = self._build(Path('fixture'), True)
        for files, dist in ((real_files, real), (fix_files, fix)):
            self.assertIn('real-estate.html', files)
            self.assertIn('real-estate-practice-test.html', files)
            self.assertIn('real-estate-practice-test', (dist / 'sitemap-all.xml').read_text())
            self.assertIn('"/real-estate-practice-test":["real-estate"', (dist / 'assets' / 'q-resume-index.js').read_text())
        self.assertIn('"RE-001":["real-estate",4,""]', (fix / 'assets' / 'q-resume-index.js').read_text())
        self.assertEqual({f for f in real_files if 'real-estate' not in f and 'q-fc-real' not in f},
                         {f for f in fix_files if 'real-estate' not in f and 'q-fc-real' not in f})


def preview_build(target):
    """Copy site/ and build it with the real estate preview switch on (#918). Returns the dist path."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    res = subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, capture_output=True, text=True,
                         env=dict(os.environ, PTL_PREVIEW_RE='1'))
    (target / 'build.log').write_text(res.stdout)
    return target / 'site/dist'


class RealEstateSite(unittest.TestCase):
    """The live section (#919) built from the real banks."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dist = preview_build(Path(cls.tmp.name) / 'preview')
        sys.path.insert(0, str(ROOT / 'site'))
        cls.names = json.loads((ROOT / 'site/content/state_names.json').read_text())
        cls.defs = realestate.load_definitions()
        cls.done = realestate.done_states(str(ROOT / 'site/data'), cls.defs, cls.names)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def spec(self, html):
        import html as h, re
        m = re.search(r'data-securities="([^"]+)"', html)
        return json.loads(h.unescape(m.group(1))) if m else None

    def test_live_switch_is_on(self):
        src = (ROOT / 'site/build.py').read_text()
        self.assertIn('REAL_ESTATE_LIVE = True', src)

    def test_pages_indexed_and_in_sitemap(self):
        sm = (self.dist / 'sitemap-all.xml').read_text()
        pages = ['real-estate.html', 'real-estate-practice-test.html', 'flashcards/real-estate.html', 'glossary/real-estate.html',
                 'cheat-sheets/real-estate.html', 'cheat-sheets/real-estate-math.html']  # sheets: #1019
        pages += [f'real-estate/{realestate_slug(self.names[c])}.html' for c in self.done]
        for pg in pages:
            text = (self.dist / pg).read_text()
            if pg.startswith('flashcards/'):  # #1760: thin decks are noindex and out of the sitemaps
                self.assertIn('<meta name="robots" content="noindex">', text, pg)
                self.assertNotIn(pg.removesuffix('.html'), sm, pg)
                continue
            self.assertNotIn('<meta name="robots" content="noindex">', text, pg)
            self.assertIn('<link rel="canonical"', text, pg)
            self.assertIn(pg.removesuffix('.html').removesuffix('/index'), sm, pg)
        # Derived from the bank and definitions, not a fixed count, so each new wave adds its pages (#1011).
        import csv
        with open(ROOT / 'site/data/RE_State_Questions.csv', newline='', encoding='utf-8-sig') as fh:
            bank = {r['State'].strip().upper() for r in csv.DictReader(fh) if (r.get('State') or '').strip()}
        ready = {c for c in bank if all((self.defs['states'].get(c) or {}).get(k) for k in ('license_name', 'shape', 'vendor'))}
        self.assertEqual(set(self.done), ready)
        for c in 'TX FL CA NY PA IL OH GA NC MI NJ VA WA AZ TN'.split():  # #918 launch set never drops out
            self.assertIn(c, self.done)
        built = sorted(p.name for p in (self.dist / 'real-estate').glob('*.html'))
        self.assertEqual(built, sorted(f'{realestate_slug(self.names[c])}.html' for c in self.done))
        hub = (self.dist / 'real-estate.html').read_text()
        states = hub[hub.index('id="states"'):hub.index('id="how-it-works"')]
        for c in self.done:  # #1794: compact picker, but every state page keeps a plain link
            self.assertIn(f'href="/real-estate/{realestate_slug(self.names[c])}"', states)

    def test_cheat_sheet_ready_for_launch(self):
        # #1009: every live exam needs its cheat sheet; the preview builds real estate as if live.
        html = (self.dist / 'real-estate-practice-test.html').read_text()
        self.assertIn('cheat-sheets/real-estate', html)
        hub = (self.dist / 'real-estate.html').read_text()
        self.assertIn('Print cheat sheet', hub)
        self.assertIn('any state real estate commission', (self.dist / 'cheat-sheets/real-estate.html').read_text())
        log = (self.dist.parent.parent / 'build.log').read_text()
        self.assertIn('live exams missing a sheet: []', log)

    def test_untouched_ads(self):
        self.assertTrue((self.dist / 'ads.txt').read_text().startswith('google.com, pub-8375256374217128'))
        for pg in ('real-estate.html', 'real-estate-practice-test.html', 'real-estate/texas.html'):
            self.assertIn('pagead2.googlesyndication.com/pagead/js/adsbygoogle.js', (self.dist / pg).read_text())

    def test_state_pages_use_own_license_name_and_shape(self):
        for c in self.done:
            d = self.defs['states'][c]
            html = (self.dist / f'real-estate/{realestate_slug(self.names[c])}.html').read_text()
            self.assertIn(d['license_name'].lower()[:12], html.lower(), c)
            spec = self.spec(html)
            if c in ('NY', 'WI'):
                # Practice sets only: NY's scored count is not verified; WI's 140-item exam is
                # larger than its standard bank (Trevor's scope decision on #950).
                self.assertIsNone(spec, c)
                continue
            self.assertEqual(sum(f['count'] for f in spec['functions'].values()), spec['questions'], c)
            if d['shape'] == 'Single state exam':
                self.assertEqual(spec['questions'], d['state_scored'], c)
                self.assertNotIn('q-real-estate.js', html.split('data-re-files=')[1][:60], c)
            else:
                nat = d['national_scored'] or 80
                self.assertEqual(spec['questions'], nat + d['state_scored'], c)
                self.assertIn(f'data-re-vendor="{d["vendor"]}"', html, c)

    def test_launch_copy_plan_and_resume(self):
        # #919: hub-wide copy names real estate; the study plan and the resume index include the section.
        man = json.loads((self.dist / 'site.webmanifest').read_text())
        self.assertIn('real estate', man['description'])
        for pg in ('guides/index.html', 'about.html', 'index.html'):
            self.assertIn('real estate', (self.dist / pg).read_text().lower(), pg)
        plan = (self.dist / 'assets/plan-data.js').read_text()
        data = json.loads(plan[plan.index('=') + 1:].rstrip().rstrip(';'))
        re_plan = next(x for x in data['exams'] if x['slug'] == 'real-estate')
        self.assertEqual(sum(t['w'] for t in re_plan['topics'] if t['id'] != 'state-law'), 80)
        self.assertIn('state-law', [t['id'] for t in re_plan['topics']])
        self.assertEqual(re_plan['fc'], '/flashcards/real-estate')
        idx = (self.dist / 'assets/q-resume-index.js').read_text()
        self.assertIn('"/real-estate/texas":["real-estate","Texas real estate practice exam","TX"]', idx)
        self.assertIn('"RE-TX-001":["real-estate",4,"TX"]', idx)

    def test_shared_copy_says_entry_level(self):
        for pg in ('real-estate.html', 'real-estate-practice-test.html'):
            self.assertIn('entry-level', (self.dist / pg).read_text(), pg)

    def test_national_specs(self):
        html = (self.dist / 'real-estate-practice-test.html').read_text()
        import html as h, re
        specs = json.loads(h.unescape(re.search(r'data-re-specs="([^"]+)"', html).group(1)))
        self.assertEqual(set(specs), {'Pearson VUE', 'PSI'})
        for v, sp in specs.items():
            self.assertEqual(sp['questions'], 80)
            self.assertEqual(sum(f['count'] for f in sp['functions'].values()), 80, v)
        self.assertIn('data-re-picker', html)
        q = (self.dist / 'assets/q-real-estate.js').read_text()
        self.assertIn('"ps":', q)


def realestate_slug(name):
    import re
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--browser-fixture':
        print(preview_build(sys.argv[2]))
    else:
        unittest.main()
