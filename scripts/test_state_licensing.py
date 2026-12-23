#!/usr/bin/env python3
"""Issue #1760: the 51 how-to-get-licensed guides are merged into the Life and Health state pages.

Run after a build: python3 scripts/test_state_licensing.py
"""
import html, json, os, re, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'site', 'dist')


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as fh:
        return fh.read()


load = lambda *p: json.loads(read(ROOT, 'site', *p))
EXTRA = load('data', 'state_license_guides.json')['states']
NAMES = load('content', 'state_names.json')
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
STEPS = ['Pre-licensing education', 'Exam provider', 'Fingerprints', 'License fee', 'Continuing education']


def licensing(code, exam='life-and-health'):
    page = read(DIST, 'states', f'{slug(NAMES[code])}-{exam}-practice-exam.html')
    return re.search(r'<section[^>]*id="licensing">.*?</section>', page, re.S).group(0)


class StateLicensing(unittest.TestCase):
    def setUp(self):
        if not os.path.exists(os.path.join(DIST, '_redirects')):
            self.skipTest('no build; run python3 site/build.py first')

    def test_every_extra_fact_and_source_is_on_the_state_page(self):
        self.assertEqual(len(EXTRA), 51)
        for code, st in EXTRA.items():
            block = licensing(code)
            rows = dict(re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', block, re.S))
            for f in st['extra']:
                self.assertIn(html.escape(f['value']), rows.get(html.escape(f['label']), ''), f"{code} {f['label']}")
                self.assertIn(f'href="{html.escape(f["url"])}"', block, f"{code} {f['label']} source")

    def test_facts_are_in_the_order_you_do_them(self):
        for code in EXTRA:
            for exam in ('life-and-health', 'property-and-casualty'):
                labels = re.findall(r'<dt>(.*?)</dt>', licensing(code, exam))
                self.assertEqual(len(labels), len(set(labels)), f'{code} {exam}: a label is listed twice')
                pos = [labels.index(s) for s in STEPS if s in labels]
                self.assertEqual(pos, sorted(pos), f'{code} {exam}: {labels}')

    def test_old_guides_redirect_in_one_hop(self):
        rules = dict(l.split()[:2] for l in read(DIST, '_redirects').splitlines() if l.strip().endswith(' 301'))
        for nm in NAMES.values():
            s = slug(nm)
            if not os.path.exists(os.path.join(DIST, 'states', f'{s}-life-and-health-practice-exam.html')): continue
            to = f'/states/{s}-life-and-health-practice-exam#licensing'
            for old in (f'/guides/how-to-get-licensed-in-{s}', f'/guides/how-to-get-licensed-in-{s}.html',
                        f'/assets/guides/how-to-get-licensed-in-{s}.pdf'):
                self.assertEqual(rules.get(old), to, old)
            self.assertFalse(os.path.exists(os.path.join(DIST, 'guides', f'how-to-get-licensed-in-{s}.html')))
        self.assertEqual(sum('how-to-get-licensed-in-' in r for r in rules), 153)
        self.assertFalse({t.split('#')[0] for t in rules.values()} & set(rules), 'a redirect points at another redirect')


if __name__ == '__main__':
    unittest.main()
