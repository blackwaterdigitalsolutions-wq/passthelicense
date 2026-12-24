"""#1796: a choice much longer than the others must not give the answer away."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_wave as v  # noqa: E402

LONG = 'A written notice sent by certified mail 30 days before'


def row(answer, long_letter, long_text=LONG):
    q = {'Choice ' + k: 'A short choice' for k in 'ABCD'}
    q['Choice ' + long_letter] = long_text
    return dict(q, Answer=answer)


class Standout(unittest.TestCase):
    def setUp(self):
        v.errors.clear()

    tearDown = setUp

    def test_what_stands_out(self):
        self.assertEqual(v.standout(row('A', 'C')), 'C')
        self.assertIsNone(v.standout(row('A', 'C', 'x' * 25)), '25 characters is short enough')
        self.assertIsNone(v.standout(dict(row('A', 'C', 'x' * 41), **{'Choice B': 'y' * 30})), 'under 40% longer')
        self.assertEqual(v.standout(dict(row('A', 'C', 'x' * 42), **{'Choice B': 'y' * 30})), 'C')

    def test_count(self):
        self.assertEqual(v.standout_count([row('A', 'A'), row('B', 'A'), row('A', 'A', 'short')]), (1, 2))

    def test_file_fails_from_five(self):
        v.check_answer_lengths('w.csv', [row('A', 'A')] * 5 + [row('A', 'A', 'A short choice')] * 40)
        self.assertEqual(len(v.errors), 1)
        self.assertIn('5 of 5 rows', v.errors[0])

    def test_short_or_balanced_files_pass(self):
        v.check_answer_lengths('w.csv', [row('A', 'A')] * 4 + [row('A', 'A', 'A short choice')] * 40)
        v.check_answer_lengths('w.csv', [row('A', 'A')] * 6 + [row('A', 'B')] * 9 + [row('A', 'A', 'A short choice')] * 40)
        self.assertEqual(v.errors, [])


if __name__ == '__main__':
    unittest.main()
