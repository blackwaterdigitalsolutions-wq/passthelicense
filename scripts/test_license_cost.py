#!/usr/bin/env python3
"""License cost calculator (#1754): the sums, the "only while the fact still says so" rule, and the amounts file.

Amounts that no longer match a fact are printed, not failed: the page already leaves them out of the total, so a
fee correction is never blocked by this file. Update site/content/license_costs.json when one is listed.
"""
import json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'site'))
import license_cost as lc  # noqa: E402


def load(*p):
    with open(os.path.join(ROOT, 'site', *p), encoding='utf-8') as fh: return json.load(fh)
def fact(label, value, url='https://x.gov/a'): return {'label': label, 'value': value, 'source': 'X', 'url': url}


class Sums(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(lc.parse('55+43')[:2], (9800, 9800))
        self.assertEqual(lc.parse('100..100+40'), (10000, 14000, {10000, 4000}))
        self.assertEqual(lc.parse('8.25+22.44')[0], 3069)
        for bad in ('', '$5', '5+', '10..5', '1..2..3', 'free', None, 5):
            with self.assertRaises(ValueError): lc.parse(bad)

    def test_line(self):
        lab = ('Exam fee',)
        self.assertEqual(lc.line([fact('Exam fee', '$55 each')], lab, '55+55')['lo'], 11000)
        self.assertEqual(lc.line([fact('Exam fee', '$60 each')], lab, '55')['status'], 'open')  # the fact changed: do not count
        self.assertEqual(lc.line([fact('Exam fee', '$155')], lab, '55')['status'], 'open')  # not a match inside a longer number
        self.assertEqual(lc.line([fact('Exam fee', '$1,155')], lab, '1155')['status'], 'ok')
        self.assertEqual(lc.line([fact('Exam fee', '$55')], lab, None)['status'], 'open')
        self.assertEqual(lc.line([fact('Exam fee', '$55', 'http://x')], lab, '55')['status'], 'missing')  # https sources only
        self.assertEqual(lc.line([fact('Exam fee', 'Required')], lab, '55')['status'], 'missing')
        self.assertEqual(lc.line([], lab, '55')['status'], 'missing')
        self.assertEqual(lc.line([fact('Exam fee', 'Not required.')], lab, None)['status'], 'none')
        self.assertEqual(lc.line([fact('Exam fee', '$0: no fee')], lab, '0')['status'], 'ok')

    def test_state(self):
        fs = [fact('Exam fee', '$50'), fact('License fee', '$80'), fact('Fingerprints', 'Not required')]
        s = lc.state(fs, {'exam': '50', 'license': '80'})
        self.assertEqual((s['lo'], s['hi'], s['uncounted'], s['complete']), (13000, 13000, 0, False))  # education unknown
        self.assertTrue(lc.state(fs + [fact('Pre-licensing education', 'Not required')], {'exam': '50', 'license': '80'})['complete'])
        s = lc.state(fs[:1], {'exam': '50', 'license': '80'})
        self.assertEqual((s['lo'], s['uncounted'], s['complete']), (5000, 2, False))
        self.assertEqual(lc.span(3069, 3069), '$30.69'); self.assertEqual(lc.span(0, 120000), '$0 to $1,200')


class Amounts(unittest.TestCase):
    def test_file(self):
        d, keys, stale = load('content', 'license_costs.json'), {k for k, _, _ in lc.LINES}, []
        extra = load('data', 'state_license_guides.json')['states']
        for slug, amts in d['amounts'].items():
            states = load('data', 'state_facts.json' if slug == 'life-health' else f'state_facts_{slug}.json')['states']
            for c, specs in amts.items():
                self.assertIn(c, states); self.assertLessEqual(set(specs), keys, c)
                for v in specs.values(): lc.parse(v)
            for c, st in states.items():
                facts = [f for f in st['facts'] + (extra.get(c, {}).get('extra', []) if slug == 'life-health' else [])
                         if not f.get('status', '').lower().startswith('secondary')]
                for l in lc.state(facts, amts.get(c))['lines']:
                    if l['status'] == 'open': stale.append(f"  {slug} {c} {l['key']}: amount {amts.get(c, {}).get(l['key'])!r}, fact: {' / '.join(f['value'][:90] for f in l['facts'])}")
            for c, n in d['notes'].get(slug, {}).items():
                self.assertLessEqual(set(n), set(amts.get(c, {})), f'{slug} {c}: a note needs an amount')
        if stale: print(f'\n{len(stale)} line(s) with a dollar figure on file but not counted:\n' + '\n'.join(stale), file=sys.stderr)


if __name__ == '__main__': unittest.main()
