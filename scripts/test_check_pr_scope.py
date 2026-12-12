"""Content PR scope check: wave and batch branches may only change content files."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_pr_scope import is_content_branch, outside  # noqa: E402


class Scope(unittest.TestCase):
    def test_content_branches(self):
        for b in ('wave-9-OR-OK-CT', 'pc-general-4', 'pc-wave-1-CA-TX-FL', 're-general-2', 're-wave-27-HI-NH-ME',
                  'dp-general-3', 'dp-wave-12-va-wa', 'cdl-general-14', 'cdl-general-17-20', 's24-batch-3',
                  's57-batch-1', 'fc-lh-1', 'fc-sec-27', 'fc-cdl-2', 'fc-dp-wave-3-ca-tx-fl-ny', 'fc-re-wave-1-TX-FL',
                  'nclex-rn-1', 'nclex-pn-6', 'nclex-rn-cs-2', 'nclex-pn-cs-3', 'nclex-ngn-1', 'nclex-publish-1',
                  'nclex-reopen-2', 'fc-nclex-1'):
            self.assertTrue(is_content_branch(b), b)

    def test_code_branches(self):
        for b in ('cdl-setup', 'cdl-site', 'cdl-ids', 'cdl-research', 'fc-card-images', 's57-launch',
                  's57-cheat-sheets', 'dp-site-section', 'fix-1387-start-button-article', 'main', '',
                  'cut-actions-minutes-2', 'homepage-v2', 'q-img-sources', 'nclex-setup', 'nclex-engine-1',
                  'nclex-research', 'nclex-ngn-scoring'):
            self.assertFalse(is_content_branch(b), b)

    def test_allowed_files(self):
        self.assertEqual(outside(['incoming/CDL_General_14.csv', 'incoming/FC_LH_3.csv', 'incoming/Wave_9_OR.xlsx',
                                  'question-bank/SEC_Cards.csv', 'site/data/SEC_Cards.csv',
                                  'question-bank/waves-archive/CDL_General_13.csv',
                                  'site/src/q-img/placard-poison.svg', 'site/src/q-img/SOURCES.md',
                                  'incoming/NCLEX_RN_1.json', 'incoming/NCLEX_PN_CS_2.json',
                                  'question-bank/NCLEX_Items.json', 'site/data/NCLEX_Cases.json']), [])
        self.assertEqual(outside(['incoming/notes.json', 'site/data/other.json']), ['incoming/notes.json', 'site/data/other.json'])

    def test_code_is_flagged(self):  # what cdl-general-14 carried while stacked on cdl-general-13
        self.assertEqual(outside(['incoming/CDL_General_14.csv', 'site/build.py', 'scripts/banks.py',
                                  'scripts/test_hubs_browser.cjs', 'docs/workflow/cdl.md', 'site/src/site.css']),
                         ['site/build.py', 'scripts/banks.py', 'scripts/test_hubs_browser.cjs',
                          'docs/workflow/cdl.md', 'site/src/site.css'])


if __name__ == '__main__':
    unittest.main()
