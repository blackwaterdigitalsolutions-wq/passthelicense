"""Ad slots (issue #1117): every content page type carries at least one .ad-slot, long pages a second, and none
sits above the practice tools or inside the printed cheat sheet. Every static slot holds the one responsive
AdSense unit (data-ad-slot 7357786153) with its push script; the quiz results slot is filled by quiz.js when
results open. The adsbygoogle.js loader appears once per page and ads.txt is unchanged. Builds into a temp folder."""
import re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# page -> slots it must carry (more is fine only where listed)
EXPECT = {
    'index.html': ['home-top', 'home-lower'],
    'exams.html': ['exams-mid'],
    'about.html': ['about-below'],
    'study-plan.html': ['plan-below'],
    'guides/index.html': ['guides-hub-mid'],
    'paths/index.html': ['paths-below'],
    'paths/insurance-agent.html': ['path-below'],
    'cheat-sheets/index.html': ['cheats-hub-below'],
    'cheat-sheets/life-health.html': ['sheet-below'],
    'topics.html': ['topics-below'],
    'states.html': ['states-below'],
    'flashcards/index.html': ['cards-hub-below'],
    'flashcards/life-health.html': ['cards-below'],
    'glossary/index.html': ['glossary-hub-mid'],
    'glossary/life-health.html': ['glossary-mid', 'glossary-end'],
    'get-licensed.html': ['licensed-mid'],
    'exam-retake-rules.html': ['retake-mid'],
    'series-66-or-63-and-65.html': ['nasaa-paths-mid'],
    'real-estate.html': ['re-hub-mid'],
    'guides/insurance-exam-week-before.html': ['guide-mid', 'guide-end'],
    'states/texas-life-and-health-practice-exam.html': ['state-mid', 'state-below'],
    'life-health-practice-test.html': ['test-below'],
}
NO_ADS = ['contact.html', 'privacy.html', 'terms.html', 'disclaimer.html', 'progress.html', 'resources.html']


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


if __name__ == '__main__':
    unittest.main()
