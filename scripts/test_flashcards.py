#!/usr/bin/env python3
"""Flashcard study pages (issue #466): build checks on the sample cards.

    python3 scripts/test_flashcards.py                       run the checks
    python3 scripts/test_flashcards.py --browser-fixture DIR  build a site with the sample cards in DIR,
                                                              print its dist path (test_flashcards_browser.cjs)

The live card banks are empty until the first batch merges, so the checks copy the site to a temp folder
and put the sample cards from scripts/fixtures/cards/ in its data folder.
"""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / 'scripts/fixtures/cards'


def browser_fixture(target, live=False, secondary=None):
    """Copy the site to target, load the sample cards and build. secondary: a card ID to mark unverified."""
    target = Path(target)
    if (target / 'site').exists():
        shutil.rmtree(target / 'site')
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    for src, bank in (('FC_LH_1.csv', 'LH_Cards.csv'), ('FC_PC_1.csv', 'PC_Cards.csv'), ('FC_SEC_1.csv', 'SEC_Cards.csv')):
        with (FIXTURES / src).open(newline='') as fh:
            rows = list(csv.DictReader(fh))
        for r in rows:
            if r['ID'] == secondary:
                r['Source Type'] = 'Secondary - needs verification'
        with (target / 'site/data' / bank).open('w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    if live:
        config = target / 'site/content/exams.json'
        data = json.loads(config.read_text())
        for d in data['exam_defs'] + data.get('securities_defs', []):
            d['flashcards_live'] = True
        config.write_text(json.dumps(data))
    subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
    return target / 'site/dist'


def deck(dist, slug):
    text = (dist / f'assets/q-fc-{slug}.js').read_text()
    return json.loads(text[len('window.FC_CARDS='):].rstrip().rstrip(';'))


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dist = browser_fixture(cls.tmp.name, secondary='FC-L-002')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_hidden_until_live(self):
        sitemap = (self.dist / 'sitemap.xml').read_text()
        for pg in ('flashcards/index.html', 'flashcards/life-health/index.html', 'flashcards/property-casualty/index.html'):
            html = (self.dist / pg).read_text()
            self.assertIn('<meta name="robots" content="noindex">', html, pg)
        self.assertNotIn('/flashcards', sitemap)
        for pg in self.dist.rglob('*.html'):
            if 'flashcards' not in pg.parts:
                self.assertNotIn('href="/flashcards', pg.read_text(), pg)

    def test_deck_data(self):
        lh = deck(self.dist, 'life-health')
        ids = [c['id'] for c in lh]
        self.assertNotIn('FC-L-002', ids)  # Secondary stays hidden
        self.assertIn('FC-L-001', ids)
        self.assertEqual({c['g'] for c in lh}, {'Life', 'Health'})
        s6 = deck(self.dist, 'series-6')
        self.assertTrue(s6 and all(c['t'].startswith(('F1', 'F2', 'F3', 'F4')) for c in s6))
        html = (self.dist / 'flashcards/life-health/index.html').read_text()
        self.assertIn('data-fc-deck="life-health"', html)
        self.assertIn('src="/assets/flashcards.js"', html)
        self.assertIn('data-ad="cards-below"', html)
        self.assertNotIn('q-fc-', html)  # the deck file loads on Start, not with the page

    def test_live_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = browser_fixture(tmp, live=True)
            sitemap = (dist / 'sitemap.xml').read_text()
            self.assertIn('/flashcards/life-health/', sitemap)
            self.assertIn('rel="canonical"', (dist / 'flashcards/life-health/index.html').read_text())


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--browser-fixture':
        print(browser_fixture(sys.argv[2]))
    else:
        unittest.main()
