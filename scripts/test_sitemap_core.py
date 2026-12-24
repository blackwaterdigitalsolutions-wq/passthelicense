#!/usr/bin/env python3
"""Issue #1760 (phase 1): sitemap.xml is a deliberate core list for Google; sitemap-all.xml lists every
published page (for IndexNow / Bing and the launch-gate tests).

Run after a build: python3 scripts/test_sitemap_core.py
"""
import os, re, unittest

DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site', 'dist')
LOC = re.compile(r'<loc>https://[^/<]+/([^<]*)</loc>')
CORE_MAX = 350
DEFERRED = [r'^topics(/|$)', r'^flashcards/', r'^glossary/', r'^paths/',
            r'^states/.+-requirements$', r'^(privacy|terms|disclaimer|contact|progress|nclex-corrections)$']


def locs(name):
    return LOC.findall(open(os.path.join(DIST, name), encoding='utf-8').read())


def page_file(u):
    if u == '': return 'index.html'
    return u + 'index.html' if u.endswith('/') else u + '.html'


class SitemapCore(unittest.TestCase):
    def setUp(self):
        if not os.path.exists(os.path.join(DIST, 'sitemap-all.xml')):
            self.skipTest('no build; run python3 site/build.py first')
        self.core, self.all = locs('sitemap.xml'), locs('sitemap-all.xml')

    def test_core_is_a_small_subset(self):
        self.assertLessEqual(len(self.core), CORE_MAX)
        self.assertFalse(set(self.core) - set(self.all), 'core URLs missing from sitemap-all.xml')
        self.assertEqual(len(self.core), len(set(self.core)), 'duplicate core URLs')

    def test_core_has_the_main_pages(self):
        for u in ['', 'exams', 'states', 'sie-practice-test', 'series-7-practice-test', 'life-health-practice-test',
                  'guides/', 'cheat-sheets/series-7', 'states/texas-life-and-health-practice-exam']:
            self.assertIn(u, self.core)

    def test_deferred_families_stay_out_of_core(self):
        bad = [u for u in self.core if any(re.search(p, u) for p in DEFERRED)]
        self.assertFalse(bad, f'deferred pages in sitemap.xml: {bad[:10]}')
        # Topic cheat sheets are out; main sheets (one per practice test) are in.
        for u in self.core:
            if u.startswith('cheat-sheets/') and u != 'cheat-sheets/':
                self.assertIn(u[len('cheat-sheets/'):] + '-practice-test', self.core, u)

    def test_core_pages_exist_and_are_indexable_and_self_canonical(self):
        for u in self.core:
            f = os.path.join(DIST, page_file(u))
            self.assertTrue(os.path.exists(f), u)
            t = open(f, encoding='utf-8').read()
            self.assertNotIn('<meta name="robots" content="noindex', t, u)
            m = re.search(r'<link rel="canonical" href="https://[^/"]+/([^"]*)"', t)
            self.assertTrue(m and m.group(1) == u, f'{u} canonical {m and m.group(1)}')

    def test_thin_families_are_noindex_and_out_of_both_sitemaps(self):
        # #1760 phase 3 step 3: flashcard decks, CDL/NMLS/PTCB state pages and career paths are noindex, except the
        # pages GA4 showed real entrances on (hub pages, 7 decks, the MLO path).
        keep = {'flashcards/', 'paths/', 'paths/mortgage-loan-originator', 'flashcards/property-casualty',
                'flashcards/life-health', 'flashcards/series-66', 'flashcards/series-63', 'flashcards/series-7',
                'flashcards/series-6', 'flashcards/sie'}
        fams = [r'^flashcards/', r'^paths/', r'^states/.+-requirements$']
        for u in keep:
            self.assertIn(u, self.all, u)
            t = open(os.path.join(DIST, page_file(u)), encoding='utf-8').read()
            self.assertNotIn('<meta name="robots" content="noindex', t, u)
        for u in self.all:
            self.assertFalse(any(re.search(p, u) for p in fams) and u not in keep, f'noindex family in sitemap-all: {u}')
        for f in ('flashcards/series-65.html', 'flashcards/real-estate.html', 'paths/insurance-agent.html',
                  'states/alabama-cdl-requirements.html', 'states/alabama-nmls-requirements.html',
                  'states/alabama-pharmacy-technician-requirements.html'):
            t = open(os.path.join(DIST, f), encoding='utf-8').read()
            self.assertIn('<meta name="robots" content="noindex">', t, f)
            self.assertNotIn('rel="canonical"', t, f)

    def test_merged_63_65_66_pages_redirect(self):
        # #1760 phase 4: one comparison page for the 63/65/66 question; the two old pages 301 to it.
        red = open(os.path.join(DIST, '_redirects')).read()
        for old in ('/series-66-or-63-and-65', '/guides/series-65-vs-series-66'):
            self.assertIn(f'{old} /guides/series-63-vs-series-65-vs-series-66 301', red)
            self.assertFalse(os.path.exists(os.path.join(DIST, old.lstrip('/') + '.html')), old)
            self.assertNotIn(old + '<', open(os.path.join(DIST, 'sitemap-all.xml')).read())
        self.assertIn('guides/series-63-vs-series-65-vs-series-66', self.core)

    def test_robots_points_at_core_sitemap_only(self):
        robots = open(os.path.join(DIST, 'robots.txt')).read()
        self.assertIn('/sitemap.xml', robots)
        self.assertNotIn('sitemap-all', robots)


if __name__ == '__main__':
    unittest.main()
