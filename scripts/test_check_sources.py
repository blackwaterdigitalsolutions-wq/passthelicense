#!/usr/bin/env python3
"""Offline fixtures for the weekly source checker's issue body (no network)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_sources import SUMMARY_LIMIT, short_report  # noqa: E402

HEAD = ['Checked 10 unique source URLs: 5 OK, 2 broken, 3 blocked by the site, 0 verified by hand.', '']
BROKEN_HEAD = ['## Broken (fix these)', '', '| URL | Result | Used by |', '|---|---|---|']
SITE_HEAD = ['## Blocked by site', '', '| Site | URLs |', '|---|---|']


class ShortReportTests(unittest.TestCase):
    def test_small_report_keeps_every_broken_row_and_site_count(self):
        rows = ['| https://a.gov/x | 404 | AL-001 |', '| https://b.gov/y | 404 | AK-002 |']
        out = short_report(HEAD, BROKEN_HEAD, rows, SITE_HEAD, ['| c.gov | 3 |'])
        for row in rows + ['| c.gov | 3 |']:
            self.assertIn(row, out)
        self.assertIn('source-report', out)
        self.assertNotIn('more broken URLs', out)

    def test_huge_report_stays_under_github_body_cap(self):
        used_by = ', '.join(f'RE-XX-{i:03d}' for i in range(200))
        rows = [f'| https://site{i}.gov/page | 404 | {used_by} |' for i in range(100)]
        sites = [f'| site{i}.gov | {i} |' for i in range(3000)]
        out = short_report(HEAD, BROKEN_HEAD, rows, SITE_HEAD, sites)
        self.assertLessEqual(len(out), SUMMARY_LIMIT)
        self.assertLess(len(out) + 200, 65536)  # room for the run link the workflow appends
        self.assertIn(rows[0], out)
        self.assertIn('more broken URLs, see the full report', out)
        self.assertNotIn(SITE_HEAD[0], out)  # site table dropped when there is no room for it whole

    def test_no_broken_rows_only_site_counts(self):
        out = short_report(HEAD, BROKEN_HEAD, [], SITE_HEAD, ['| c.gov | 3 |'])
        self.assertNotIn('## Broken', out)
        self.assertIn('| c.gov | 3 |', out)


if __name__ == '__main__':
    unittest.main()
