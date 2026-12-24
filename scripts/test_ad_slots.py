"""Ad slots (issue #1117, hybrid #1437): every content page carries manual slots in the in-page positions Auto ads used
(under the page head, between sections, above the footer), none sits above the practice tools or inside the
printed cheat sheet, and no two sit close together. Every static slot holds the one responsive
AdSense unit (data-ad-slot 7357786153) with its push script; the quiz results slot is filled by quiz.js when
results open. The adsbygoogle.js loader appears once per page and ads.txt is unchanged. Builds into a temp folder."""
import re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# page -> slots it carries, in order. The per-page cap is gone (#1437, Trevor 2026-12-08): page-* and guide-*
# slots come from place_ad_slots() and the guide builder, spaced by text length.
EXPECT = {
    'index.html': ['home-top', 'home-lower', 'page-end'],
    'exams.html': ['exams-mid', 'page-end'],  # no page-top: the exam list is the first section, and exams-mid follows it (#1790)
    'about.html': ['page-top', 'about-below'],
    'study-plan.html': ['plan-below', 'page-end'],
    'license-cost.html': ['cost-below', 'page-end'],
    'guides/index.html': ['page-top', 'guides-hub-mid', 'page-mid-1', 'page-end'],  # #1749: six field sections, so a third-section slot
    'paths/index.html': ['paths-below'],
    'paths/insurance-agent.html': ['path-below'],
    'cheat-sheets/index.html': ['page-top', 'cheats-hub-below'],  # page-top once the CDL endorsement sheets made the hub long enough (#1377)
    'cheat-sheets/life-health.html': ['page-top', 'sheet-below'],
    'topics.html': ['page-mid-1', 'topics-below'],
    'states.html': ['page-top', 'states-below'],
    'flashcards/index.html': ['page-top', 'cards-hub-below'],  # page-top once the CDL decks made the hub long enough (#1365)
    'flashcards/life-health.html': ['cards-below', 'page-end'],
    'glossary/index.html': ['glossary-hub-mid', 'page-end'],
    'glossary/life-health.html': ['glossary-mid', 'page-mid-1', 'page-mid-2', 'page-mid-3', 'page-mid-4', 'page-mid-5', 'page-mid-6', 'glossary-end'],
    'get-licensed.html': ['licensed-mid', 'page-end'],
    'exam-retake-rules.html': ['page-top', 'retake-mid', 'page-end'],
    'cdl-practice-tests.html': ['page-top', 'page-end'],
    'real-estate.html': ['page-top', 're-hub-mid', 'page-end'],
    'guides/insurance-exam-week-before.html': ['guide-top', 'guide-mid', 'guide-mid-2', 'guide-end'],
    'states/texas-life-and-health-practice-exam.html': ['state-mid', 'page-mid-1', 'page-mid-2', 'page-mid-3', 'page-mid-4', 'state-below', 'page-end'],
    'life-health-practice-test.html': ['test-below', 'page-end'],
}
NO_ADS = ['contact.html', 'privacy.html', 'terms.html', 'disclaimer.html', 'progress.html', 'resources.html', '404.html', 'offline.html',
          'ngn-preview.html', 'ngn-practice-preview.html']
TOOLS = ('data-quiz', 'data-flashcards', 'data-planner', 'data-glossary', 'data-sample', 'data-plan-form', 'data-state-pick', 'data-ngn',
         '<form')
NEW = re.compile(r'(?:page-(?:top|mid-\d+|end)|guide-top|guide-mid-\d+)$')


class AdSlots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / 'site', cls.tmp / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
        for d in ('question-bank', 'scripts'):
            if (ROOT / d).exists():
                shutil.copytree(ROOT / d, cls.tmp / d, ignore=shutil.ignore_patterns('__pycache__'))
        r = subprocess.run([sys.executable, str(cls.tmp / 'site/build.py')], capture_output=True, text=True, cwd=cls.tmp / 'site')
        assert r.returncode == 0, r.stderr[-2000:]
        cls.dist = cls.tmp / 'site/dist'

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def slots(self, page):
        return re.findall(r'<div class="ad-slot" data-ad="([a-z0-9-]+)">', (self.dist / page).read_text())

    def test_every_slot_holds_the_unit(self):
        unit = re.compile(r'<div class="ad-slot" data-ad="[a-z0-9-]+"><ins class="adsbygoogle" style="display:block" '
                          r'data-ad-client="ca-pub-8375256374217128" data-ad-slot="7357786153" data-ad-format="auto" '
                          r'data-full-width-responsive="true"></ins><script>\(adsbygoogle=window\.adsbygoogle\|\|\[\]\)\.push\(\{\}\);</script></div>')
        for page in self.dist.rglob('*.html'):
            html = page.read_text()
            n_slots = len(re.findall(r'<div class="ad-slot"', html))
            self.assertEqual(len(unit.findall(html)), n_slots, f'{page}: every slot holds the unit')
            self.assertLessEqual(html.count('pagead/js/adsbygoogle.js'), 1, f'{page}: loader once')
            for bad in ('vignette', 'interstitial', 'anchor', 'data-ad-format="fluid"', 'data-ad-layout'):
                self.assertNotIn(bad, ' '.join(re.findall(r'<ins class="adsbygoogle"[^>]*>', html)), f'{page}: {bad}')
        self.assertIn('adsbygoogle.js', (self.dist / 'index.html').read_text())

    def test_results_slot_filled_on_open(self):
        js = (ROOT / 'site/src/quiz.js').read_text()
        self.assertIn('<div class="ad-slot" data-ad="results"></div>', js)
        self.assertIn('fillResultsAd', js)
        test = (self.dist / 'life-health-practice-test.html').read_text()
        self.assertIn('window.PTL_AD={"client": "ca-pub-8375256374217128", "slot": "7357786153"}', test)

    def test_ads_txt_unchanged(self):
        self.assertEqual((self.dist / 'ads.txt').read_text(), 'google.com, pub-8375256374217128, DIRECT, f08c47fec0942fa0\n')

    def test_each_page_type_has_its_slots(self):
        for page, want in EXPECT.items():
            if not (self.dist / page).exists():
                continue  # a section that is switched off (for example real estate before launch)
            self.assertEqual(self.slots(page), want, page)

    def test_hub_pages_show_content_before_the_first_slot(self):  # #1790
        for page in ('exams.html', 'states.html', 'flashcards/index.html', 'cheat-sheets/index.html', 'real-estate.html',
                     'cdl-practice-tests.html'):
            body = self._main((self.dist / page).read_text())
            above = body[:body.index('<div class="ad-slot"')]
            sections = re.findall(r'<section\b.*?</section>', above, flags=re.S)
            self.assertTrue(sections, f'{page}: no whole section above the first slot')
            self.assertGreaterEqual(sum(self._txt(s) for s in sections), 200, page)

    def test_utility_pages_stay_clean(self):
        for page in NO_ADS:
            if (self.dist / page).exists():
                self.assertEqual(self.slots(page), [], page)

    def test_no_slot_inside_printed_sheet_or_above_the_test(self):
        sheet = (self.dist / 'cheat-sheets/life-health.html').read_text()
        art = sheet[sheet.index('<article class="cs"'):sheet.index('</article>')]
        self.assertNotIn('ad-slot', art)
        test = (self.dist / 'life-health-practice-test.html').read_text()
        self.assertLess(test.index('data-quiz') if 'data-quiz' in test else 0, test.index('data-ad="test-below"'))

    def test_slots_show_on_screen_but_never_print(self):
        css = (ROOT / 'site/src/site.css').read_text()
        self.assertNotIn('\n.ad-slot{display:none}', css)
        self.assertRegex(css, r'@media print[^@]*\.ad-slot[^{]*\{ *display:none!important')

    def _main(self, html):
        end = html.find('<footer class="site"')
        return html[html.index('<main'):end if end > 0 else len(html)] if '<main' in html else html

    @staticmethod
    def _txt(h):
        return len(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h)).strip())

    def test_every_content_page_carries_slots(self):  # #1437: manual slots replace the in-page Auto ads
        for page in self.dist.rglob('*.html'):
            rel = str(page.relative_to(self.dist))
            if rel in NO_ADS or rel.startswith('assets/'):
                continue
            html = page.read_text()
            if '<main' not in html or 'noindex' in html[:3000]:
                continue
            body = self._main(html)
            n = len(re.findall(r'<div class="ad-slot"', body))
            self.assertGreaterEqual(n, 1, rel)
            # About one slot per 3,000 characters of text that can take them: below the first tool or form, and
            # outside the printed sheet, tables, the glossary's term lists (A-Z and the hidden By topic copy), and the
            # closed state rows on /states (#1791), which show one line each.
            nosides = re.sub(r'<aside\b.*?</aside>', lambda m: ' ' * len(m.group(0)), body, flags=re.S)
            tools = [nosides.index(t) for t in TOOLS if t in nosides]
            start = body.rfind('<', 0, min(tools) + 1) if tools else 0   # from the tool's opening tag, not mid-attribute
            open_text = self._txt(re.sub(r'<article class="cs".*?</article>|<table\b.*?</table>|<dl\b.*?</dl>|<ul class="gl-tl".*?</ul>|<details class="st".*?</details>', '', body[start:], flags=re.S))  # none inside a table or list
            self.assertGreaterEqual(n, open_text // 4000, f"{rel}: long pages carry more slots")  # slots only fall between blocks

    def test_new_slots_never_above_a_tool_or_too_close(self):
        for page in self.dist.rglob('*.html'):
            html = page.read_text()
            if '<main' not in html:
                continue
            body = self._main(html)
            found = list(re.finditer(r'<div class="ad-slot" data-ad="([a-z0-9-]+)">', body))
            nosides = re.sub(r'<aside\b.*?</aside>', lambda m: ' ' * len(m.group(0)), body, flags=re.S)  # sidebar forms don't count
            tools = [nosides.index(t) for t in TOOLS if t in nosides]  # first tool or form on the page
            for m in found:
                if NEW.match(m.group(1)) and tools:
                    self.assertGreater(m.start(), min(tools), f'{page}: {m.group(1)} above the practice tool')
            for a, b in zip(found, found[1:]):
                if NEW.match(a.group(1)) or NEW.match(b.group(1)):
                    self.assertGreaterEqual(self._txt(body[a.end():b.start()]), 800, f'{page}: {a.group(1)} / {b.group(1)}')

    def test_unfilled_slots_stay_clear_in_dark_mode(self):  # #1436
        css = (ROOT / 'site/src/site.css').read_text()
        self.assertIn('.ad-slot:has(ins.adsbygoogle[data-ad-status="unfilled"]){display:none}', css)
        self.assertIn('.ad-slot,.ad-slot ins,.ad-slot iframe{color-scheme:light;background:transparent}', css)

    def test_new_pages_get_the_same_treatment(self):
        """A page type added later runs through the same pass: exec place_ad_slots() from build.py on made-up pages."""
        src = (ROOT / 'site/build.py').read_text()
        ns = {'re': re}
        exec(src[src.index('AD_FREE = {'):src.index('def fill_ad_slots(')], ns)
        para = '<p>' + 'Study text that a visitor reads on a long page. ' * 12 + '</p>'
        long_page = ('<div class="wrap"><div class="page-head"><h1>New hub</h1></div>' +
                     ''.join(f'<section class="block"><h2>Part {i}</h2>{para * 3}</section>' for i in range(12)) + '</div>')
        out = ns['place_ad_slots'](long_page, 'new-hub.html')
        names = re.findall(r'data-ad="([a-z0-9-]+)"', out)
        self.assertEqual(names[0], 'page-top')
        self.assertIn('page-mid-1', names)
        self.assertEqual(names[-1], 'page-end')
        self.assertGreaterEqual(len(names), 5)
        # a new tool nobody listed: any <form> keeps every new slot below it
        tool_page = long_page.replace('</div><section', '</div><form class="calc"><input name="x"><button>Go</button></form><section', 1)
        out = ns['place_ad_slots'](tool_page, 'new-calculator.html')
        self.assertNotIn('page-top', out)
        self.assertGreater(out.index('data-ad='), out.index('</form>'))
        self.assertEqual(ns['place_ad_slots'](long_page, 'privacy.html'), long_page)   # AD_FREE pages stay clean

    def test_preview_builds_leave_out_the_loader(self):
        """Issue #1512: Cloudflare Pages previews (CF_PAGES_BRANCH other than main) get no adsbygoogle.js, so
        AdSense never counts preview visits; production builds keep exactly one loader per page."""
        import os
        self.assertEqual((self.dist / 'index.html').read_text().count('pagead/js/adsbygoogle.js'), 1)
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(self.tmp / 'site', tmp / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
            for d in ('question-bank', 'scripts'):
                if (self.tmp / d).exists():
                    shutil.copytree(self.tmp / d, tmp / d, ignore=shutil.ignore_patterns('__pycache__'))
            r = subprocess.run([sys.executable, str(tmp / 'site/build.py')], capture_output=True, text=True,
                               cwd=tmp / 'site', env={**os.environ, 'CF_PAGES_BRANCH': 'some-pr-branch'})
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            for page in ('index.html', 'life-health-practice-test.html', 'glossary/life-health.html'):
                self.assertNotIn('adsbygoogle.js', (tmp / 'site/dist' / page).read_text(), page)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        headers = (self.dist / '_headers').read_text()
        self.assertIn('font-src \'self\' https://fonts.gstatic.com', headers, 'consent message fonts')
        self.assertIn('https://fonts.googleapis.com', headers)


if __name__ == '__main__':
    unittest.main()
