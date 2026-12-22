#!/usr/bin/env python3
"""Shared exam page regressions (issue #1132). A copy of site/ gets two registry exams that exist only in
content/fields.json plus their banks: a national exam and a state-run exam. The build must make their pages
from templates/exam.html with no new template, keep them hidden while live is false, and write their data."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://www.faa.gov/uas/commercial_operators'
HEAD = 'ID,Section,Question,Choice A,Choice B,Choice C,Choice D,Answer,Explanation,Source,Source URL,Source Type\n'
SHEAD = 'ID,State,Topic,Question,Choice A,Choice B,Choice C,Choice D,Answer,Explanation,Source,Source URL,Source Type\n'


def row(i, mid):
    return f'{i},{mid},Fixture question {i}?,One,Two,Three,Four,B,Fixture explanation.,Fixture rule,{URL},Regulation\n'


def build(target, live):
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    reg = json.loads((target / 'site/content/fields.json').read_text())
    reg['fields'].append({'slug': 'aviation', 'name': 'Aviation', 'icon': 'plane', 'credential': None, 'note': 'National exams'})
    if not any(f['slug'] == 'transportation' for f in reg['fields']):  # real since the driver permit setup (#1163)
        reg['fields'].append({'slug': 'transportation', 'name': 'Transportation', 'icon': 'truck', 'credential': None, 'note': 'Every state'})
    for x in reg['exams']:  # real registry banks would be read as legacy insurance rows once their exams are replaced
        for bank in (x['bank'], x.get('state_bank')):
            if bank:
                (target / 'site/data' / bank).unlink(missing_ok=True)
        # and their real card decks: the fixture's own CDL exam reuses the CDL prefix, so CDL_Cards.csv (topics from
        # the real eight tests) would be checked against the fixture's sections and fail the build
        for deck in (x['prefix'] + '_Cards.csv', x['prefix'] + '_State_Cards.csv'):
            (target / 'site/data' / deck).unlink(missing_ok=True)
    reg['exams'] = [
        {'slug': 'part-107', 'field': 'aviation', 'name': 'FAA Part 107', 'desc': 'Remote pilot certificate.', 'kind': 'national',
         'prefix': 'P107', 'bank': 'P107_Bank.csv', 'live': live,
         'sections': {'F1': {'name': 'Regulations', 'count': 2}, 'F2': {'name': 'Weather', 'count': 1}},
         'facts': {'questions': 3, 'minutes': 120, 'passing_score': 70, 'vendor': 'PSI'}, 'source_url': URL},
        {'slug': 'cdl-general', 'field': 'transportation', 'name': 'CDL General Knowledge', 'desc': 'Commercial driver general test.',
         'kind': 'state-run', 'prefix': 'CDL', 'bank': 'CDL_Bank.csv', 'state_bank': 'CDL_State.csv', 'live': live,
         'facts': {'questions': 3, 'state_questions': 1, 'minutes': 60, 'passing_score': 80, 'vendor': 'State DMV'}, 'source_url': URL},
    ]
    reg['families'] = []  # the real CDL family (#1348) names exams this fixture replaces
    (target / 'site/content/fields.json').write_text(json.dumps(reg, indent=2))
    (target / 'site/data/P107_Bank.csv').write_text(HEAD + row('P107-001', 'F1') + row('P107-002', 'F1') + row('P107-003', 'F2'))
    (target / 'site/data/CDL_Bank.csv').write_text(HEAD + row('CDL-001', '') + row('CDL-002', ''))
    (target / 'site/data/CDL_State.csv').write_text(SHEAD + row('CDL-TX-001', 'TX,Licensing') + row('CDL-TX-002', 'TX,Fees'))
    subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
    return target / 'site/dist'


class ExamPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.hidden = build(Path(cls.tmp.name) / 'hidden', False)
        cls.live = build(Path(cls.tmp.name) / 'live', True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, dist, path):
        return (dist / path).read_text()

    def test_pages_from_the_one_template(self):
        for dist in (self.hidden, self.live):
            nat = self.page(dist, 'part-107-practice-test.html')
            self.assertIn('data-progress data-exam="part-107"', nat)
            self.assertIn('data-files="q-part-107.js"', nat)
            self.assertIn('assets/progress.js', nat)
            self.assertIn('FAA Part 107 at a glance', nat)
            self.assertIn('Regulations<span>2 on the exam, 2 practice questions', nat)
            hub = self.page(dist, 'cdl-general-practice-test.html')
            self.assertIn('id="states"', hub)
            self.assertIn('/states/texas-cdl-general-practice-exam"', hub)
            self.assertIn('<dd>1 hour</dd>', hub)
            st = self.page(dist, 'states/texas-cdl-general-practice-exam.html')
            self.assertIn('data-files="q-cdl-general.js,q-cdl-general-tx.js"', st)
            self.assertIn('data-lines="General,Texas law"', st)
            self.assertIn('Texas state law questions', st)
            self.assertIn('Change state', st)
            # registry fields have no credential key: the byline is the name only
            self.assertNotIn('Licensed in', nat + hub + st)
            tx = (dist / 'assets/q-cdl-general-tx.js').read_text()
            self.assertIn('"line":"Texas law"', tx)
            self.assertTrue((dist / 'assets/q-part-107.js').exists())
            self.assertTrue((dist / 'assets/progress.js').exists())

    def test_hidden_until_live(self):
        nat = self.page(self.hidden, 'part-107-practice-test.html')
        self.assertIn('noindex', nat)
        sitemap = (self.hidden / 'sitemap-all.xml').read_text()
        self.assertNotIn('part-107', sitemap)
        self.assertNotIn('cdl-general', sitemap)
        self.assertNotIn('part-107-practice-test', self.page(self.hidden, 'index.html'))
        self.assertNotIn('"/part-107-practice-test"', (self.hidden / 'assets/q-resume-index.js').read_text())

    def test_live_exam_is_listed(self):
        self.assertNotIn('noindex', self.page(self.live, 'part-107-practice-test.html'))
        self.assertIn('part-107-practice-test', (self.live / 'sitemap-all.xml').read_text())
        self.assertIn('part-107-practice-test', self.page(self.live, 'exams.html'))
        idx = (self.live / 'assets/q-resume-index.js').read_text()
        self.assertIn('"/part-107-practice-test":["part-107"', idx)
        self.assertIn('"CDL-TX-001":["cdl-general",4,"TX"]', idx)

    def test_legacy_pages_unchanged(self):
        self.assertNotIn('data-progress', self.page(self.live, 'real-estate.html'))  # the field hub is not an exam page

    def test_insurance_on_the_shared_page(self):
        # Issue #1140: insurance practice tests and state pages build through the shared exam page.
        lh = self.page(self.live, 'life-health-practice-test.html')
        self.assertIn('data-progress data-exam="life-health"', lh)
        self.assertIn('id="practice" data-quiz data-exam="life-health"', lh)
        self.assertIn('Licensed in life, health, property and casualty insurance', lh)
        st = next(p for p in sorted((self.live / 'states').glob('*-life-and-health-practice-exam.html')))
        html = st.read_text()
        self.assertIn('data-study-layout="state"', html)
        self.assertIn('data-ad="state-mid"', html)
        self.assertIn('data-ad="state-below"', html)
        self.assertIn('id="study-shortcuts"', html)
        self.assertIn('data-progress data-exam="life-health"', html)

    def test_securities_on_the_shared_page(self):
        # Issue #1139: every securities practice test builds through the shared exam page.
        sie = self.page(self.live, 'sie-practice-test.html')
        self.assertIn('data-progress data-exam="sie" data-pass="70"', sie)
        self.assertIn('class="field-icon"', sie)
        self.assertIn('data-study-rail', sie)
        self.assertIn('Licensed in securities', sie)
        self.assertNotIn('insurance', sie.split('path-byline', 1)[1].split('</p>', 1)[0])

    def test_practice_check_outlines(self):
        # Issue #1753: the practice check weighs topics by the exam outline, and only by topics the page names.
        import html as H, json, re
        def read(name):
            m = re.search(r'data-topics="([^"]*)" data-outline="([^"]*)"', self.page(self.live, name))
            return json.loads(H.unescape(m[1])), json.loads(H.unescape(m[2]))
        names, outs = read('sie-practice-test.html')
        self.assertEqual([sum(o.values()) for o in outs], [75])  # scored SIE questions
        names, outs = read('real-estate-practice-test.html')
        self.assertEqual([sum(o.values()) for o in outs], [80, 80])  # Pearson VUE, then PSI
        for page in ('sie-practice-test.html', 'real-estate-practice-test.html', 'real-estate/texas.html', 'life-health-practice-test.html'):
            names, outs = read(page)
            for o in outs: self.assertLessEqual(set(o), set(names), page)
        st = next(p for p in sorted((self.live / 'states').glob('*-life-and-health-practice-exam.html')))
        self.assertIn('state law questions are not part of the topic numbers', st.read_text())

    def test_real_estate_on_the_shared_page(self):
        # Issue #1138: real estate's national and state pages build through the shared exam page.
        nat = self.page(self.live, 'real-estate-practice-test.html')
        self.assertIn('data-progress data-exam="real-estate"', nat)
        self.assertIn('class="field-icon"', nat)
        self.assertIn('data-re-picker', nat)
        self.assertIn('assets/progress.js', nat)
        self.assertLess(nat.index('assets/progress.js'), nat.index('assets/quiz.js'))
        st = self.page(self.live, 'real-estate/texas.html')
        self.assertIn('data-progress data-exam="real-estate-tx"', st)
        self.assertIn('data-ad="state-mid"', st)
        self.assertIn('Texas real estate law questions', st)
        self.assertNotIn('Licensed in', nat + st)  # real estate bylines show the name only (#1130)


if __name__ == '__main__':
    unittest.main(verbosity=1)
