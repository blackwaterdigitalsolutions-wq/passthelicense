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
    'exams.html': ['page-top', 'exams-mid'],
    'about.html': ['page-top', 'about-below'],
    'study-plan.html': ['plan-below', 'page-end'],
    'guides/index.html': ['page-top', 'guides-hub-mid', 'page-end'],
    'paths/index.html': ['paths-below'],
    'paths/insurance-agent.html': ['path-below'],
    'cheat-sheets/index.html': ['cheats-hub-below'],
    'cheat-sheets/life-health.html': ['page-top', 'sheet-below'],
    'topics.html': ['page-top', 'page-mid-1', 'topics-below'],
    'states.html': ['page-top', 'states-below'],
    'flashcards/index.html': ['cards-hub-below'],
    'flashcards/life-health.html': ['cards-below', 'page-end'],
    'glossary/index.html': ['glossary-hub-mid', 'page-end'],
    'glossary/life-health.html': ['glossary-mid', 'page-mid-1', 'page-mid-2', 'page-mid-3', 'page-mid-4', 'page-mid-5', 'page-mid-6', 'glossary-end'],
    'get-licensed.html': ['licensed-mid', 'page-end'],
    'exam-retake-rules.html': ['page-top', 'retake-mid', 'page-end'],
    'series-66-or-63-and-65.html': ['page-top', 'nasaa-paths-mid'],
    'real-estate.html': ['page-top', 're-hub-mid', 'page-end'],
    'guides/insurance-exam-week-before.html': ['guide-top', 'guide-mid', 'guide-mid-2', 'guide-end'],
    'states/texas-life-and-health-practice-exam.html': ['state-mid', 'page-mid-1', 'page-mid-2', 'page-mid-3', 'page-mid-4', 'state-below', 'page-end'],
    'life-health-practice-test.html': ['test-below', 'page-end'],
}
NO_ADS = ['contact.html', 'privacy.html', 'terms.html', 'disclaimer.html', 'progress.html', 'resources.html', '404.html', 'offline.html']
TOOLS = ('data-quiz', 'data-flashcards', 'data-planner', 'data-glossary', 'data-sample', 'data-plan-form')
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
            if self._txt(re.sub(r'<article class="cs".*?</article>', '', body, flags=re.S)) >= 6000:  # the printed sheet takes no slots
                self.assertGreaterEqual(n, 3, f'{rel}: long pages carry more slots')

    def test_new_slots_never_above_a_tool_or_too_close(self):
        for page in self.dist.rglob('*.html'):
            html = page.read_text()
            if '<main' not in html:
                continue
            body = self._main(html)
            found = list(re.finditer(r'<div class="ad-slot" data-ad="([a-z0-9-]+)">', body))
            tools = [body.index(t) for t in TOOLS if t in body]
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


if __name__ == '__main__':
    unittest.main()
