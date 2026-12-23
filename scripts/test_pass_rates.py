"""Issue #1751: the official pass rates page data (site/content/pass_rates.json) stays honest. Every entry has an
official HTTPS source, a real verified date and a next-release note for the yearly source watch; every NCLEX state
row's rate matches its own passed/takers; the state rows add up to NCSBN's national totals; and the national
first-time rates match the ones the NCLEX exam pages show (nclex_exams.json), so the two pages cannot drift."""
import datetime, json, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / 'site/content/pass_rates.json').read_text())
NCLEX = json.loads((ROOT / 'site/content/nclex_exams.json').read_text())
PCT = re.compile(r'^\d{1,3}(\.\d)?%$')


def entries():
    yield 'nclex_by_state', D['nclex_by_state']
    yield 'securities', D['securities']
    for g in D['exams']: yield g['exam'], g


class PassRates(unittest.TestCase):
    def test_ascii(self):
        (ROOT / 'site/content/pass_rates.json').read_text().encode('ascii')

    def test_sources_and_dates(self):
        today = datetime.date.today()
        for k, g in entries():
            with self.subTest(k):
                self.assertTrue(g['url'].startswith('https://'), g['url'])
                self.assertTrue(g['source'].strip())
                self.assertTrue(g['next'].strip(), 'needs a next-release note for the source watch')
                self.assertLessEqual(datetime.date.fromisoformat(g['verified']), today)

    def test_exam_rows(self):
        for g in D['exams']:
            for lab, rate, n in g['rows']:
                self.assertRegex(rate, PCT)
                self.assertTrue(n is None or (isinstance(n, int) and n > 0))

    def test_ptce_count_is_not_tied_to_the_rate(self):
        # PTCB reports the rate and the number of exams separately and does not link them.
        g = next(g for g in D['exams'] if g['exam'] == 'ptcb-ptce')
        self.assertEqual(g['rows'], [['2025 pass rate (CPhT)', '69%', None]])
        self.assertIn('does not say the pass rate is based on that number', ' '.join(g['notes']))

    def test_state_rows_match_their_counts(self):
        bs = D['nclex_by_state']
        for k in ('RN', 'PN'):
            self.assertGreaterEqual(len(bs[k]), 51, 'every state plus DC')
            for name, (n, p, rate) in list(bs[k].items()) + [('total', bs[k + '_total']), *bs.get(k + '_degree', {}).items()]:
                with self.subTest(k=k, state=name):
                    self.assertRegex(rate, PCT)
                    self.assertLessEqual(p, n)
                    self.assertEqual(f'{100 * p / n:.1f}%', rate)

    def test_states_add_up_to_national(self):
        bs = D['nclex_by_state']
        for k in ('RN', 'PN'):
            n = sum(v[0] for v in bs[k].values()); p = sum(v[1] for v in bs[k].values())
            self.assertEqual([n, p], bs[k + '_total'][:2], k)

    def test_national_matches_exam_pages(self):
        for k in ('RN', 'PN'):
            self.assertEqual(NCLEX['exams'][k]['pass_rates']['first_us'], D['nclex_by_state'][k + '_total'][2], k)


if __name__ == '__main__':
    unittest.main()
