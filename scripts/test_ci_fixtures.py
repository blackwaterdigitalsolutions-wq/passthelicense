"""Fixture picker for validate-waves: data-only PRs skip unrelated slow fixtures, anything else runs all."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ci_fixtures import ALL_SLOW, FAST, browser_paths, browser_runs, plan  # noqa: E402

FULL = FAST + ALL_SLOW


class Picker(unittest.TestCase):
    def slow(self, *files):
        tests, _ = plan(list(files))
        return [t for t in tests if t not in FAST]

    def test_full_run_cases(self):
        for files in ([], ['site/build.py'], ['scripts/merge_wave.py'], ['site/content/exams.json'],
                      ['incoming/NMLS_General_1.csv'], ['site/content/nmls_exams.json'],
                      ['incoming/RE_Wave_9_IL.csv', 'site/src/quiz.js']):
            self.assertEqual(plan(files)[0], FULL, files)

    def test_insurance_and_guides_skip_slow(self):
        self.assertEqual(self.slow('incoming/PC_Wave_3_TX-FL.csv'), [])
        self.assertEqual(self.slow('incoming/Wave_16_VT-WY-DC.csv'), [])
        self.assertEqual(self.slow('incoming/LH_General_3.csv'), [])
        self.assertEqual(self.slow('site/content/guides/how-to-get-licensed-in-iowa.txt',
                                   'site/data/state_facts.json', 'site/data/state_license_guides.json'), [])

    def test_exam_data_runs_its_fixture(self):
        self.assertEqual(self.slow('incoming/RE_Wave_27_HI-NH-ME.csv', 'site/content/real_estate_exams.json'),
                         ['test_re.py'])
        self.assertEqual(self.slow('incoming/SIE_General_2.csv'), ['test_sie.py'])
        self.assertEqual(self.slow('incoming/S7_General_1.csv'), ['test_s7.py', 'test_s7_site.py'])
        self.assertEqual(self.slow('incoming/NASAA_General_4.csv'), ['test_nasaa.py'])
        self.assertEqual(self.slow('incoming/DP_Wave_1_CA.csv', 'site/content/permit_exams.json'), ['test_dp.py'])
        self.assertEqual(self.slow('incoming/FC_DP_1.csv'), ['test_cards.py', 'test_dp.py'])
        self.assertEqual(self.slow('incoming/CDL_General_1.csv', 'site/content/cdl_exams.json'), ['test_cdl.py'])
        self.assertEqual(self.slow('incoming/FC_CDL_1.csv'), ['test_cards.py', 'test_cdl.py'])
        self.assertEqual(self.slow('incoming/MLO_Batch_1.csv', 'site/content/mlo_exams.json'), ['test_mlo.py'])
        self.assertEqual(self.slow('incoming/FC_MLO_1.csv'), ['test_cards.py', 'test_mlo.py'])
        self.assertEqual(self.slow('incoming/PTCB_Batch_1.csv'), ['test_ptcb.py'])
        self.assertEqual(self.slow('incoming/FC_PTCB_1.csv'), ['test_cards.py', 'test_ptcb.py'])
        self.assertEqual(self.slow('incoming/NCLEX_RN_1.json'), ['test_nclex.py'])
        self.assertEqual(self.slow('incoming/NCLEX_PN_CS_2.json', 'question-bank/NCLEX_Items.json',
                                   'site/data/NCLEX_Cases.json'), ['test_nclex.py'])

    def test_cards(self):
        self.assertEqual(self.slow('incoming/FC_LH_1.csv'), ['test_cards.py'])
        self.assertEqual(self.slow('incoming/FC_RE_Wave_1_TX-FL.csv'), ['test_cards.py', 'test_re.py'])
        self.assertEqual(self.slow('site/data/PC_Cards.csv'), ['test_cards.py'])
        self.assertEqual(plan(['incoming/FC_NMLS_1.csv'])[0], FULL)

    def test_cheat_sheets(self):
        self.assertEqual(self.slow('site/content/cheat_topics.json'), ['test_cheat_topics.py'])


    def test_browser_dedup(self):  # validate-waves skips its fixtures when the browser workflow runs them
        pats = browser_paths()
        self.assertIn('site/**', pats)
        self.assertIn('!site/data/*.csv', pats)
        for files in (['site/build.py'], ['site/src/quiz.js', 'incoming/CDL_General_1.csv'],
                      ['scripts/test_hubs_browser.cjs'], ['scripts/test_dp.py'], ['site/content/exams.json'],
                      ['site/content/cheat_topics.json'],
                      ['scripts/test_timer_lifecycle.cjs'], ['scripts/test_quiz_controls.cjs'],
                      ['scripts/test_report_response.cjs']):  # #1439: helpers the browser tests require
            self.assertTrue(browser_runs(files, pats), files)
        for files in (['incoming/CDL_General_1.csv'], ['site/data/LH_Cards.csv'], ['scripts/banks.py'],
                      ['scripts/test_cdl.py'], ['site/content/guides/how-to-get-licensed-in-iowa.txt'],
                      ['site/content/real_estate_exams.json'], ['site/print/x.html'], ['site/data/state_facts.json'],
                      ['site/data/NCLEX_Items.json'], ['incoming/NCLEX_RN_1.json']):
            self.assertFalse(browser_runs(files, pats), files)

    def test_glob_rules(self):
        pats = ['site/**', 'scripts/test_*', '!site/data/*.csv']
        self.assertTrue(browser_runs(['site/data/sub/x.csv'], pats))   # * stays inside one folder
        self.assertFalse(browser_runs(['site/data/x.csv'], pats))
        self.assertFalse(browser_runs(['scripts/sub/test_x.py'], pats))
        self.assertFalse(browser_runs([], pats))

    def test_shards(self):  # browser-regressions.yml splits the full set over its four machines
        import ci_fixtures as c
        tests = c.FAST + c.ALL_SLOW
        w = lambda t: c.WEIGHTS.get(t, c.DEFAULT_WEIGHT)
        for n in (2, 4):
            parts = [c.shard(tests, k, n) for k in range(1, n + 1)]
            self.assertEqual(sorted(sum(parts, [])), sorted(tests))   # every fixture runs once
            self.assertEqual(len(sum(parts, [])), len(set(sum(parts, []))))
            self.assertTrue(set(c.FAST) <= set(parts[0]))
            secs = [sum(w(t) for t in p if t not in c.FAST) for p in parts]
            self.assertLess(max(secs) - min(secs), max(c.WEIGHTS.values()))   # within one fixture of even
        self.assertEqual(c.shard(['test_dp.py'], 2, 2), [])   # a short plan can leave a shard empty
        self.assertEqual(c.shard(tests, 1, 1), c.FAST + sorted(c.ALL_SLOW, key=lambda t: (-w(t), t)))

if __name__ == '__main__':
    unittest.main()
