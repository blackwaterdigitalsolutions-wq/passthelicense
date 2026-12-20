"""Series 7 site contracts with temporary banks; production stays hidden."""
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_securities import ROOT, rows, write_csv


class Series7Site(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / 'site', self.root / 'site',
                        ignore=shutil.ignore_patterns('dist', '__pycache__'))
        self.config = self.root / 'site/content/exams.json'
        self.data = json.loads(self.config.read_text())
        self.exam = next(d for d in self.data['securities_defs'] if d['prefix'] == 'S7')
        self.sample = rows('S7', 'Series 7', [('F1', 9), ('F2', 11), ('F3', 91), ('F4', 14)])

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, sample=None):
        self.config.write_text(json.dumps(self.data))
        write_csv(self.root / 'site/data/S7_Bank.csv', self.sample if sample is None else sample)
        subprocess.run([sys.executable, str(self.root / 'site/build.py')],
                       check=True, stdout=subprocess.DEVNULL)
        return self.root / 'site/dist'

    def enable(self):
        self.exam['live'] = self.exam['flashcards_live'] = True

    def test_hub_facts_faq_schema_and_hidden_contract(self):
        # Production flags must stay coupled (launch #654); force the hidden state to exercise the rollback path.
        self.assertEqual(self.exam['live'], self.exam['flashcards_live'])
        self.exam['live'] = self.exam['flashcards_live'] = False
        self.assertFalse((self.build() / 'series-7-practice-test.html').exists())
        self.enable()
        dist = self.build()
        hub = (dist / 'series-7-practice-test.html').read_text()
        for expected in ['125 scored plus 5 unscored', '3 hour 45 minutes',
                         'Passing score', '72', 'Sponsorship', 'Series 52',
                         'SIE', 'November 2, 2026', '34-84376.pdf',
                         'FAQPage', 'BreadcrumbList', 'rel="canonical"',
                         'not an equivalent official score', 'unscored pretest']:
            self.assertIn(expected, hub)
        self.assertEqual(len(self.exam['faqs']), 6)
        self.assertIn('series-7-practice-test', (dist / 'sitemap-all.xml').read_text())
        self.assertIn('data-ad="test-below"', hub)
        self.assertIn('not affiliated with FINRA', hub)
        for name in ['sie', 'series-6']:
            self.assertTrue((dist / (name + '-practice-test.html')).exists())

    def test_all_function_routes_sources_thresholds_and_rollback(self):
        self.enable()
        dist = self.build()
        routes = {}
        for key, function in self.exam['functions'].items():
            route = 'topics/series-7-' + re.sub(r'[^a-z0-9]+', '-', function['name'].lower()).strip('-') + '.html'
            routes[key] = route
            html = (dist / route).read_text()
            self.assertIn(f'data-sec="{key}"', html)
            self.assertIn(function['blurb'], html)
            self.assertIn(f'This function is {function["count"]} of the 125', html)
            self.assertIn('<noscript>', html)
            self.assertIn('rel="canonical"', html)
            expected = {str(int(q['ID'][3:])) for q in self.sample if q['Section'] == key}
            self.assertEqual(set(re.findall(r'Test fixture (\d+)\?', html)), expected)
            self.assertEqual(html.count('FINRA fixture citation'), function['count'])
            for name in ['series-7-practice-test.html', 'topics.html', 'sitemap-all.xml', 'assets/q-resume-index.js']:
                self.assertIn(route[:-5], (dist / name).read_text())
        # A Secondary row cannot satisfy the verified-row page threshold.
        self.sample[-1]['Source Type'] = 'Secondary - fixture only'
        dist = self.build()
        self.assertFalse((dist / routes['F4']).exists())
        for name in ['series-7-practice-test.html', 'topics.html', 'sitemap-all.xml', 'assets/q-resume-index.js', routes['F3']]:
            self.assertNotIn(routes['F4'][:-5], (dist / name).read_text())
        self.exam['live'] = self.exam['flashcards_live'] = False
        dist = self.build()
        for route in routes.values():
            self.assertFalse((dist / route).exists())


    def test_coupled_discovery_cards_glossary_and_termlinks(self):
        # Real shared cards stay unchanged; fixture questions are temporary.
        for practice, cards in [(False, False), (False, True), (True, False), (True, True)]:
            self.exam['live'], self.exam['flashcards_live'] = practice, cards
            dist = self.build()
            published = practice and cards
            for route in ['series-7-practice-test.html', 'flashcards/series-7.html',
                          'assets/q-fc-series-7.js', 'assets/q-series-7.js']:
                self.assertEqual((dist / route).exists(), published)
            for name in ['index.html', 'exams.html', 'topics.html', 'progress.html',
                         'flashcards/index.html', 'sitemap-all.xml', 'assets/q-resume-index.js']:
                html = (dist / name).read_text()
                if not published:
                    self.assertNotIn('series-7-practice-test', html)
                    self.assertNotIn('/flashcards/series-7', html)
            glossary = (dist / 'glossary/securities.html').read_text()
            self.assertEqual('&quot;t&quot;:&quot;S7&quot;' in glossary, published)
            self.assertIn('&quot;t&quot;:&quot;SIE&quot;', glossary)
            self.assertIn('&quot;t&quot;:&quot;S6&quot;', glossary)
            if published:
                for route in ['series-7-practice-test.html'] + [p.relative_to(dist).as_posix() for p in (dist / 'topics').glob('series-7-*.html')]:
                    html = (dist / route).read_text()
                    self.assertIn('window.PTL_TERMS_CFG=', html)
                    self.assertIn('Securities glossary</a>', html)
                    if route.startswith('topics/'):
                        key = re.search(r'data-sec="(F[1-4])"', html).group(1)
                        self.assertIn('/flashcards/series-7#topic=' + key.lower(), html)
                payload = (dist / 'assets/q-fc-series-7.js').read_text()
                self.assertIn('FC-SEC-', payload)
                for key in self.exam['functions']:
                    self.assertIn('"k":"' + key.lower() + '"', payload)


if __name__ == '__main__':
    unittest.main()
