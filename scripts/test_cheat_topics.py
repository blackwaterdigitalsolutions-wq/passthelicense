"""Topic cheat sheets and the cheat sheet launch rule (issues #1009, #1014).

Checks the numbers the charts compute, that every figure and entry cites visible cards, that a bad ID stops
the build, and that every live exam has a main cheat sheet. One-page printing is checked in the browser by
scripts/test_cheat_sheets_browser.cjs.
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'site'))
import cheat_visuals as cv  # noqa: E402


def build(target, edit=None):
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    if edit: edit(target)
    env = {k: v for k, v in os.environ.items() if k != 'PTL_PREVIEW_RE'}
    return subprocess.run([sys.executable, str(target / 'site/build.py')], capture_output=True, text=True, env=env)


class Math(unittest.TestCase):
    def test_split_limits(self):
        _, cap, _ = cv.split_limits_svg({'title': 't', 'limits': '50/100/25'})
        self.assertIn('50/100/25', cap)
        body = cv.split_limits_svg({'title': 't', 'limits': '50/100/25'})[0]
        for v in ('$50,000', '$100,000', '$25,000'): self.assertIn(v, body)

    def test_number_check(self):
        v = {'type': 'formula', 'title': 'x', 'rows': [['Rule of 72', '72 / 6 = 12 years']], 'cards': []}
        self.assertEqual(cv.unsourced_numbers(v, 'divide 72 by the return, so 6 percent doubles in about 12 years'), [])
        self.assertEqual(cv.unsourced_numbers(v, 'divide 72 by the return'), ['6', '12'])

    def test_option_payoffs(self):
        # long call 50 strike, $3 premium
        self.assertEqual(cv.payoff_facts('long-call', 50, 3), (53, 'Unlimited', '$300'))
        self.assertEqual(cv.payoff_facts('long-put', 50, 3), (47, '$4,700 (stock to $0)', '$300'))
        self.assertEqual(cv.payoff_facts('short-call', 50, 3), (53, '$300', 'Unlimited'))
        self.assertEqual(cv.payoff_facts('covered-call', 50, 3, cost=48), (45, '$500', '$4,500 (stock to $0)'))
        for pos, k, p, c in (('long-call', 50, 3, None), ('long-put', 50, 3, None), ('short-put', 50, 3, None), ('covered-call', 50, 3, 48)):
            be = cv.payoff_facts(pos, k, p, c)[0]
            self.assertAlmostEqual(cv.payoff_per_share(pos, be, k, p, c), 0.0, msg=pos)

    def test_bond_prices(self):
        self.assertAlmostEqual(cv.bond_price(5, 10, 5), 1000.0, places=6)
        self.assertEqual(round(cv.bond_price(5, 10, 3)), 1172)
        self.assertEqual(round(cv.bond_price(5, 10, 7)), 858)

    def test_coinsurance_matches_published_question(self):
        # P-033: $400,000 building, 80% clause, $240,000 carried, $50,000 loss -> $37,500
        _, _, facts = cv.coinsurance_svg({'title': 't', 'value': 400000, 'required_pct': 80, 'carried': 240000, 'loss': 50000})
        self.assertEqual(facts[1][1], '$240,000 / $320,000 x $50,000 = $37,500')
        self.assertEqual(facts[0][1], '80% x $400,000 = $320,000')

    def test_percent_format(self):
        self.assertEqual(cv.pct(80, 0), '80%')
        self.assertEqual(cv.pct(5.0), '5%')
        self.assertEqual(cv.pct(10.0), '10%')
        self.assertEqual(cv.pct(5.5555), '5.56%')

    def test_figure_text_is_ascii(self):
        with self.assertRaises(ValueError):
            cv.figure({'type': 'table', 'title': 'Bad — dash', 'head': ['a'], 'rows': [['b']]}, [])


class Content(unittest.TestCase):
    def test_topics_file(self):
        data = json.loads((ROOT / 'site/content/cheat_topics.json').read_text())
        sheets = json.loads((ROOT / 'site/content/cheat_sheets.json').read_text())
        for slug, t in data.items():
            if slug.startswith('_'): continue
            self.assertRegex(slug, r'^[a-z0-9-]+$')
            for x in t.get('also', []):
                self.assertIn(x, sheets, slug)
            self.assertIn(t['exam'], sheets, slug)
            self.assertTrue(slug.startswith(t['exam'] + '-'), slug)
            self.assertGreaterEqual(len(t['figures']), 3, slug)
            self.assertTrue(all(f.get('cards') for f in t['figures']), slug)
            self.assertTrue(t['title'].isascii() and t['blurb'].isascii(), slug)


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.res = build(Path(cls.tmp.name) / 'ok')
        cls.dist = Path(cls.tmp.name) / 'ok/site/dist'

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_live_exam_has_a_cheat_sheet(self):
        self.assertEqual(self.res.returncode, 0, self.res.stderr[-2000:])
        m = re.search(r'live exams missing a sheet: (\[.*\])', self.res.stdout)
        self.assertIsNotNone(m)
        self.assertEqual(m.group(1), '[]', 'Every live exam needs a main cheat sheet in content/cheat_sheets.json (#1009)')

    def test_topic_pages(self):
        data = json.loads((ROOT / 'site/content/cheat_topics.json').read_text())
        hub = (self.dist / 'cheat-sheets/index.html').read_text()
        # NCLEX (#1603): built as hidden previews until launch (#1605, #1606): noindex and off the hub until then
        fields = json.loads((ROOT / 'site/content/fields.json').read_text())
        hidden = {x['slug'] for x in fields.get('exams', []) if x.get('engine') == 'ngn' and not x.get('live')}
        # A securities exam's sheets build only once it is live, so one still hidden (Series 9 and 10 until #1698) is skipped
        exams = json.loads((ROOT / 'site/content/exams.json').read_text())
        sec_hidden = {x['slug'] for x in exams.get('securities_defs', []) if not x.get('live')}
        pages = []
        for slug, t in data.items():
            if slug.startswith('_') or t['exam'] == 'real-estate' or t['exam'].startswith('cdl-'): continue  # real estate: test_re.py (#919); CDL until launch #1365/#1377: test_cdl.py
            if t['exam'] == 'nmls-safe-mlo': continue  # NMLS until launch #1481: test_mlo.py (cards still merging)
            if t['exam'] in sec_hidden: continue
            pages.append((slug, t))
            pages += [(x + slug[len(t['exam']):], dict(t, exam=x)) for x in t.get('also', [])]
        self.assertGreaterEqual(len(pages), 15)
        for slug, t in pages:
            html = (self.dist / f'cheat-sheets/{slug}.html').read_text()
            self.assertEqual(html.count('<figure class="cs-fig'), len(t['figures']), slug)
            self.assertIn('Based on:', html, slug)
            self.assertGreaterEqual(html.count('class="ad-slot"'), 1, slug)  # #1117, #1437: slots around the sheet, never in it
            art = html[html.index('<article class="cs"'):html.index('</article>', html.index('<article class="cs"'))]
            self.assertNotIn('ad-slot', art, slug)
            self.assertIn('data-ad="sheet-below"', html, slug)
            if t['exam'] in hidden:
                self.assertIn('<meta name="robots" content="noindex">', html, slug)
                self.assertNotIn(f'cheat-sheets/{slug}', hub, slug)
            else:
                self.assertIn(f'cheat-sheets/{slug}', hub, slug)
            main = (self.dist / f"cheat-sheets/{t['exam']}.html").read_text()
            self.assertIn(f'cheat-sheets/{slug}', main, slug)
        sm = (self.dist / 'sitemap-all.xml').read_text()
        self.assertIn('cheat-sheets/series-7-options', sm)

    def test_sheet_pdfs(self):
        # #1750: a Download PDF button only where the PDF was copied, and never on a hidden sheet
        sheets = self.dist / 'cheat-sheets'
        offered = 0
        for f in sheets.glob('*.html'):
            doc = f.read_text()
            m = re.findall(r'<a class="btn ghost" href="/assets/sheets/([a-z0-9-]+)\.pdf" download>Download PDF</a>', doc)
            if 'name="robots" content="noindex' in doc:
                self.assertEqual(m, [], f.name + ' is hidden but offers a PDF')
                self.assertFalse((self.dist / 'assets/sheets' / (f.stem + '.pdf')).exists(), f.name)
                continue
            if m:
                self.assertEqual(m, [f.stem])
                self.assertTrue((self.dist / 'assets/sheets' / (f.stem + '.pdf')).exists(), f.name)
                offered += 1
        self.assertGreater(offered, 0)
        self.assertEqual(offered, len(list((self.dist / 'assets/sheets').glob('*.pdf'))))
        self.assertIn('/assets/sheets/*\n  X-Robots-Tag: noindex', (self.dist / '_headers').read_text())

    def test_stale_sheet_pdf_not_offered(self):
        def edit(target):
            (target / 'site/src/sheet-pdfs/sie.pdf.src').write_text('0' * 64 + '\n')
        with tempfile.TemporaryDirectory() as t:
            res = build(Path(t), edit)
            self.assertEqual(res.returncode, 0, res.stderr[-800:])
            self.assertIn('cheat sheet PDF sie.pdf is out of date', res.stdout)
            dist = Path(t) / 'site/dist'
            self.assertNotIn('Download PDF', (dist / 'cheat-sheets/sie.html').read_text())
            self.assertFalse((dist / 'assets/sheets/sie.pdf').exists())
            self.assertIn('Download PDF', (dist / 'cheat-sheets/series-7.html').read_text())

    def test_bad_card_stops_build(self):
        def edit(target):
            p = target / 'site/content/cheat_topics.json'
            d = json.loads(p.read_text())
            d['series-7-options']['figures'][0]['cards'] = ['FC-SEC-999999']
            p.write_text(json.dumps(d))
        with tempfile.TemporaryDirectory() as t:
            res = build(Path(t), edit)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn('FC-SEC-999999 is not a visible card', res.stderr)

    def test_unsourced_number_stops_build(self):
        def edit(target):
            p = target / 'site/content/cheat_topics.json'
            d = json.loads(p.read_text())
            d['series-7-options']['figures'][4]['rows'][0][2] = 'Unlimited, about $9,999'
            p.write_text(json.dumps(d))
        with tempfile.TemporaryDirectory() as t:
            res = build(Path(t), edit)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("states ['9999']", res.stderr)

    def test_bad_question_stops_build(self):
        def edit(target):
            p = target / 'site/content/cheat_topics.json'
            d = json.loads(p.read_text())
            d['property-casualty-homeowners']['figures'][1]['questions'] = ['SIE-001']
            p.write_text(json.dumps(d))
        with tempfile.TemporaryDirectory() as t:
            res = build(Path(t), edit)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn('SIE-001 is not a published', res.stderr)


if __name__ == '__main__':
    unittest.main()
