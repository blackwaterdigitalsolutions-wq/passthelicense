#!/usr/bin/env python3
"""Small generated-site fixtures for the internal link checker."""

import tempfile
import unittest
from pathlib import Path

from check_links import check


class CheckLinksTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dist = Path(self.temp.name)
        (self.dist / 'assets').mkdir()
        (self.dist / 'assets' / 'site.css').write_text(
            'body { background: url("logo.svg"); }', encoding='utf-8')
        (self.dist / 'assets' / 'logo.svg').write_text('<svg/>', encoding='utf-8')
        (self.dist / 'next.html').write_text('<h1 id="topic">Next</h1>', encoding='utf-8')
        (self.dist / 'next').mkdir()  # assets can share a clean route's stem
        (self.dist / 'index.html').write_text(
            '<a href="/next#topic">Read</a><a href="https://example.com/">External</a>'
            '<link href="/assets/site.css" rel="stylesheet">'
            '<img src="/assets/logo.svg" alt="Logo"><p>None are copied from exams.</p>'
            '<ol><li>None</li></ol>'
            '<script>const x = "undefined";</script>', encoding='utf-8')

    def test_valid_local_links_assets_and_external_exemption(self):
        self.assertEqual(check(self.dist), [])

    def test_deliberately_broken_link_fails(self):
        (self.dist / 'index.html').write_text('<a href="/missing.html">Broken</a>', encoding='utf-8')
        self.assertIn('missing.html', '\n'.join(check(self.dist)))

    def test_missing_anchor_asset_and_visible_typos_fail(self):
        (self.dist / 'index.html').write_text(
            '<a href="next.html#absent">Wrong anchor</a><img src="/assets/missing.png">'
            '<p>1 questions, 1 topics, undefined</p><p>None</p>', encoding='utf-8')
        problems = '\n'.join(check(self.dist))
        for expected in ('missing anchor', 'missing.png', '1 questions', '1 topics',
                         'undefined', 'None'):
            self.assertIn(expected, problems)

    def test_key_value_fragments_are_page_state_not_anchors(self):
        (self.dist / 'index.html').write_text(
            '<a href="/next#card=FC-L-001">Study</a><a href="/next#absent">Wrong anchor</a>', encoding='utf-8')
        problems = check(self.dist)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn('#absent', problems[0])

    def test_missing_css_asset_fails(self):
        (self.dist / 'assets' / 'logo.svg').unlink()
        self.assertIn('logo.svg', '\n'.join(check(self.dist)))

    def test_csp_headers_contain_form_action(self):
        headers_path = Path(__file__).resolve().parent.parent / 'site' / 'dist' / '_headers'
        if headers_path.exists():
            headers = headers_path.read_text(encoding='utf-8')
            self.assertIn("form-action 'self'", headers)
            self.assertIn("upgrade-insecure-requests;", headers)


if __name__ == '__main__':
    unittest.main()
