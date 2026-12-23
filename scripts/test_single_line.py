"""Issue #1760 phase 3: the single-line insurance tests (site/content/single_line_tests.json) have their own text, and
every exam length shown is still in that state's sourced fact."""
import json, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = (ROOT / 'site/content/single_line_tests.json').read_text()
D = json.loads(RAW)
LINES = {'Life': 'state_facts.json', 'Health': 'state_facts.json',
         'Property': 'state_facts_property-casualty.json', 'Casualty': 'state_facts_property-casualty.json'}
LABELS = ('Exam length', 'Exam format', 'Questions', 'Passing score')
NAMES = {'Life': r'\blife\b', 'Health': r'health|sickness|disability|life or', 'Property': r'property', 'Casualty': r'casualty'}


class SingleLine(unittest.TestCase):
    def test_ascii(self):
        RAW.encode('ascii')

    def test_lengths_match_one_official_fact(self):
        for line, fname in LINES.items():
            facts = json.loads((ROOT / 'site/data' / fname).read_text())['states']
            for code, (q, t) in D[line]['states'].items():
                self.assertTrue(q or t, f'{line} {code}: a row needs questions or a time')
                for col in filter(None, (q, t)):
                    with self.subTest(line=line, state=code, col=col):
                        nums = set(re.findall(r'\d+(?:\.\d+)?', col))
                        ok = [f for f in facts[code]['facts'] if f['label'] in LABELS and f['url'].startswith('https://')
                              and not f.get('status', '').lower().startswith('secondary')
                              and nums <= set(re.findall(r'\d+(?:\.\d+)?', f['value']))]
                        self.assertTrue(ok, f'{sorted(nums)} not in one sourced fact')
                        self.assertTrue(any(re.search(NAMES[line] + r'|each exam|single.line|two-part|separate', f['value'], re.I) for f in ok))

    def test_each_page_has_its_own_text(self):
        def grams(line):
            t = ' '.join([D[line]['lede'], D[line]['lead']] + [f['q'] + ' ' + f['a'] for f in D[line]['faqs']]).split()
            return {tuple(t[i:i + 8]) for i in range(len(t) - 7)}
        for a in LINES:
            for b in LINES:
                if a < b:
                    ga, gb = grams(a), grams(b)
                    self.assertLess(len(ga & gb) / min(len(ga), len(gb)), 0.35, f'{a} and {b} read alike')


if __name__ == '__main__':
    unittest.main()
