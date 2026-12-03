"""Ad placeholders (issue #1117): every content page type carries at least one hidden .ad-slot, long pages a
second, and none sits above the practice tools or inside the printed cheat sheet. Builds the site into a temp
folder. The slots are display:none until filled; ads.txt and the AdSense loader are not touched here."""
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
        return re.findall(r'<div class="ad-slot" data-ad="([a-z-]+)"></div>', (self.dist / page).read_text())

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

    def test_slots_stay_hidden(self):
        css = (ROOT / 'site/src/site.css').read_text()
        self.assertIn('.ad-slot{display:none}', css)


if __name__ == '__main__':
    unittest.main()
