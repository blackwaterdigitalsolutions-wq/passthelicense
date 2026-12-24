"""Driver permit site section (#1204, master #1161): the Transportation field page, the exam and state pages'
drill-down, and the flashcard, glossary and cheat sheet hookup. Before launch every page is a hidden preview
(noindex, out of the sitemap, unlinked from live pages); the exam's `live` flag in fields.json launches it all.
The fixtures set `live` themselves, so the preview checks keep working after launch (#1205). Fixture builds stay in
temporary directories."""
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import banks
from test_dp import add_image, general_rows, state_rows, write

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://mutcd.fhwa.dot.gov/pdfs/11th_Editionr1/Chapter2br1.pdf'
STATE_URL = 'https://www.flhsmv.gov/driver-licenses-id-cards/'
LIVE_HUBS = ['index.html', 'exams.html', 'flashcards/index.html', 'glossary/index.html', 'cheat-sheets/index.html']
PREVIEW = ['transportation.html', 'drivers-permit-practice-test.html', 'states/florida-drivers-permit-practice-exam.html',
           'flashcards/drivers-permit.html', 'glossary/drivers-permit.html', 'cheat-sheets/drivers-permit.html']


def card_rows():
    topics = ['Regulatory signs', 'Regulatory signs', 'Warning and guide signs', 'Signals and markings', 'Safe driving']
    return [dict(zip(banks.CARD_GENERAL_HEADERS, [
        f'FC-DP-{i:03d}', 'Drivers Permit', t, f'Fixture term {i}', f'Fixture definition number {i} for a road rule.',
        '', '', 'MUTCD 2B.04', URL, 'Regulation'])) for i, t in enumerate(topics, 1)]


def state_card_rows():
    return [dict(zip(banks.CARD_STATE_HEADERS, [
        f'FC-DP-FL-{i:03d}', 'FL', 'Right of way', f'Fixture Florida term {i}', f'Fixture Florida definition {i}.',
        '', 'Florida handbook', STATE_URL, 'Official guidance'])) for i in (1, 2)]


def build(target, live=False, sheet_ids=('FC-DP-001', 'FC-DP-002', 'FC-DP-003', 'FC-DP-004')):
    """Copy the site, add driver permit fixture questions and cards plus a main cheat sheet listing sheet_ids,
    set the exam's live flag and build. Returns the dist folder."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    rows = general_rows(4) + general_rows(4, 5, 'Warning and guide signs') + general_rows(2, 9, 'Signals and markings') + \
        general_rows(2, 11, 'Safe driving')
    write(target / 'site/data/DP_General_Bank.csv', rows, banks.DP_GENERAL_HEADERS, reviewed=False)
    write(target / 'site/data/DP_State_Questions.csv', state_rows('FL') + state_rows('CA'), banks.DP_STATE_HEADERS, reviewed=False)
    write(target / 'site/data/DP_Cards.csv', card_rows(), banks.CARD_GENERAL_HEADERS, reviewed=False)
    write(target / 'site/data/DP_State_Cards.csv', state_card_rows(), banks.CARD_STATE_HEADERS, reviewed=False)
    add_image(target)
    sheets = target / 'site/content/cheat_sheets.json'
    data = json.loads(sheets.read_text())
    data['drivers-permit'] = [['Signs', list(sheet_ids)]]
    sheets.write_text(json.dumps(data, indent=1))
    topics = target / 'site/content/cheat_topics.json'  # the real permit topic sheets cite real cards, not these fixtures
    data = {k: v for k, v in json.loads(topics.read_text()).items() if k.startswith('_') or v['exam'] != 'drivers-permit'}
    topics.write_text(json.dumps(data, indent=1))
    reg = target / 'site/content/fields.json'
    data = json.loads(reg.read_text())
    next(x for x in data['exams'] if x['slug'] == 'drivers-permit')['live'] = live
    for x in data['exams']:  # the CDL tests share the Transportation field; keep them out of this fixture (#1365)
        if x['prefix'] == 'CDL':
            x['live'] = False
    for fam in data.get('families', []):
        fam['live'] = False
    reg.write_text(json.dumps(data, indent=1))
    out = subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, capture_output=True, text=True)
    return target / 'site/dist', out.stdout


def read(dist, page):
    return (dist / page).read_text(encoding='utf-8')


def crumb_hrefs(html):
    m = re.search(r'<div class="crumbs">.*?</div>', html, re.S)
    return re.findall(r'href="([^"]+)"', m.group(0)) if m else []


class Preview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dist, cls.log = build(cls.tmp.name)
        cls.sitemap = read(cls.dist, 'sitemap-all.xml')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_page_is_a_hidden_preview(self):
        for pg in PREVIEW:
            html = read(self.dist, pg)
            self.assertIn('<meta name="robots" content="noindex">', html, pg)
            self.assertNotIn(pg[:-5], self.sitemap, pg)

    def test_live_hubs_do_not_link_the_preview(self):
        for hub in LIVE_HUBS:
            html = read(self.dist, hub)
            for bit in ('transportation', 'drivers-permit'):
                self.assertNotIn(bit, html, f'{hub} links {bit}')

    def test_field_page_drills_down(self):
        html = read(self.dist, 'transportation.html')
        self.assertIn('<h1>Transportation practice tests</h1>', html)
        for href in ('/drivers-permit-practice-test', '/drivers-permit-practice-test#states', '/flashcards/drivers-permit',
                     '/cheat-sheets/drivers-permit'):
            self.assertIn(f'href="{href}"', html)
        self.assertIn('data-state-pick', html)  # quick-start picker routes to the state pages
        routes = json.loads(re.search(r'data-routes="([^"]+)"', html).group(1).replace('&quot;', '"'))
        self.assertEqual(routes['drivers-permit']['states'], {'CA': '/states/california-drivers-permit-practice-exam',
                                                              'FL': '/states/florida-drivers-permit-practice-exam'})
        self.assertIn('data-field-state', html)  # the remembered-state line

    def test_crumbs_run_field_exam_state(self):
        self.assertEqual(crumb_hrefs(read(self.dist, 'drivers-permit-practice-test.html')), ['/', '/transportation'])
        self.assertEqual(crumb_hrefs(read(self.dist, 'states/florida-drivers-permit-practice-exam.html')),
                         ['/', '/transportation', '/drivers-permit-practice-test'])
        self.assertEqual(crumb_hrefs(read(self.dist, 'transportation.html')), ['/'])

    def test_hub_offers_the_remembered_state(self):
        html = read(self.dist, 'drivers-permit-practice-test.html')
        m = re.search(r"data-state-href='([^']+)'", html)
        self.assertTrue(m)
        self.assertEqual(json.loads(m.group(1))['FL'], '/states/florida-drivers-permit-practice-exam')
        self.assertIn('data-page-state="FL"', read(self.dist, 'states/florida-drivers-permit-practice-exam.html'))

    def test_state_page_shows_state_cards_and_term_links(self):
        html = read(self.dist, 'states/florida-drivers-permit-practice-exam.html')
        self.assertIn('id="state-cards"', html)
        self.assertIn('Fixture Florida term 1', html)
        self.assertIn('href="/flashcards/drivers-permit#state=FL"', html)
        self.assertIn('data-deck="drivers-permit"', html)
        self.assertIn('termlinks.js', html)
        self.assertNotIn('id="state-cards"', read(self.dist, 'states/california-drivers-permit-practice-exam.html'))

    def test_deck_glossary_and_sheet(self):
        deck = read(self.dist, 'flashcards/drivers-permit.html')
        self.assertIn('data-practice="../drivers-permit-practice-test.html"', deck)
        self.assertTrue((self.dist / 'assets/q-fc-drivers-permit.js').exists())
        self.assertTrue((self.dist / 'assets/q-fc-drivers-permit-FL.js').exists())
        gl = read(self.dist, 'glossary/drivers-permit.html')
        self.assertIn('Driver&#x27;s Permit Test Glossary', gl)
        self.assertNotIn('Insurance', re.search(r'<title>(.*?)</title>', gl).group(1))
        sheet = read(self.dist, 'cheat-sheets/drivers-permit.html')
        self.assertIn('Fixture term 3', sheet)
        self.assertIn('not affiliated with any exam vendor or any state driver licensing agency.', sheet)

    def test_ads_untouched(self):
        self.assertTrue((self.dist / 'ads.txt').exists())
        for pg in ('drivers-permit-practice-test.html', 'states/florida-drivers-permit-practice-exam.html'):
            self.assertIn('data-ad="test-below"', read(self.dist, pg), pg)


class PreviewSheetWaitingOnCards(unittest.TestCase):
    def test_missing_card_skips_the_preview_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist, log = build(tmp, sheet_ids=('FC-DP-001', 'FC-DP-002', 'FC-DP-003', 'FC-DP-999'))
            self.assertFalse((dist / 'cheat-sheets/drivers-permit.html').exists())
            self.assertIn('Cheat sheet preview drivers-permit skipped', log)

    def test_missing_card_still_fails_a_live_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(subprocess.CalledProcessError):
                build(tmp, live=True, sheet_ids=('FC-DP-001', 'FC-DP-002', 'FC-DP-003', 'FC-DP-999'))


class Launch(unittest.TestCase):
    """The one `live` flag publishes the field page, exam, deck, glossary and sheet together (#1205)."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dist, cls.log = build(cls.tmp.name, live=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pages_index_and_hubs_link(self):
        sitemap = read(self.dist, 'sitemap-all.xml')
        for pg in PREVIEW:
            if pg.startswith('flashcards/'):  # #1760: thin decks are noindex and out of the sitemaps
                self.assertIn('content="noindex"', read(self.dist, pg), pg)
                self.assertNotIn(pg[:-5], sitemap, pg)
                continue
            self.assertNotIn('content="noindex"', read(self.dist, pg), pg)
            self.assertIn(pg[:-5], sitemap, pg)
        self.assertIn('transportation', read(self.dist, 'exams.html'))
        # footer links the Transportation field page (#1418), which links the permit test
        self.assertIn('<a href="/transportation">Transportation</a>', read(self.dist, 'about.html'))
        self.assertIn('href="/drivers-permit-practice-test"', read(self.dist, 'transportation.html'))
        self.assertIn('drivers-permit', read(self.dist, 'flashcards/index.html'))
        self.assertIn('drivers-permit', read(self.dist, 'glossary/index.html'))
        self.assertIn('drivers-permit', read(self.dist, 'cheat-sheets/index.html'))
        self.assertIn('live exams missing a sheet: []', self.log)


if __name__ == '__main__':
    unittest.main()
