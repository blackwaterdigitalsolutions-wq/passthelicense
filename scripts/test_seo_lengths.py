#!/usr/bin/env python3
"""Issue #970: every indexable page keeps a title and meta description that show in full in search results.

Run after a build: python3 scripts/test_seo_lengths.py
Titles: at most 60 characters. Descriptions: 70 to 160 characters. Titles stay unique.
Pages marked noindex are skipped.
"""
import glob, html, os, re, sys, unittest

DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site', 'dist')
TITLE_MAX, DESC_MIN, DESC_MAX = 60, 70, 160


def pages():
    for f in sorted(glob.glob(os.path.join(DIST, '**', '*.html'), recursive=True)):
        t = open(f, encoding='utf-8').read()
        if '<meta name="robots" content="noindex">' in t: continue
        ti = re.search(r'<title>(.*?)</title>', t, re.S)
        d = re.search(r'<meta name="description" content="(.*?)"', t)
        yield os.path.relpath(f, DIST), html.unescape(ti.group(1)) if ti else '', html.unescape(d.group(1)) if d else ''


class SeoLengths(unittest.TestCase):
    def setUp(self):
        self.pages = list(pages())
        if not self.pages: self.skipTest('no built pages; run python3 site/build.py first')

    def test_titles_fit(self):
        bad = [f'{len(t)} {p}: {t}' for p, t, _ in self.pages if not t or len(t) > TITLE_MAX]
        self.assertFalse(bad, 'titles over %d characters:\n' % TITLE_MAX + '\n'.join(bad))

    def test_descriptions_fit(self):
        bad = [f'{len(d)} {p}: {d}' for p, _, d in self.pages if not DESC_MIN <= len(d) <= DESC_MAX]
        self.assertFalse(bad, 'descriptions outside %d-%d characters:\n' % (DESC_MIN, DESC_MAX) + '\n'.join(bad))

    def test_titles_unique(self):
        seen = {}
        for p, t, _ in self.pages: seen.setdefault(t, []).append(p)
        dup = {t: ps for t, ps in seen.items() if len(ps) > 1}
        self.assertFalse(dup, f'duplicate titles: {dup}')

    def test_descriptions_unique(self):
        # #1760 phase 4: no two indexable pages share a meta description.
        seen = {}
        for p, _, d in self.pages: seen.setdefault(d, []).append(p)
        dup = {d: ps for d, ps in seen.items() if len(ps) > 1}
        self.assertFalse(dup, f'duplicate descriptions: {dup}')


if __name__ == '__main__':
    unittest.main()
