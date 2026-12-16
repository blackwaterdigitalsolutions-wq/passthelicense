"""Flashcard pipeline regressions (issue #450). Runs in a temporary copy of
the question banks, so nothing in the repo changes.

    python3 scripts/test_cards.py
"""
import contextlib
import csv
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import banks  # noqa: E402
import cards  # noqa: E402
import check_duplicates  # noqa: E402
import merge_wave  # noqa: E402
import validate_wave  # noqa: E402

FIX = HERE / 'fixtures' / 'cards'
G = banks.CARD_GENERAL_HEADERS


def lh_row(n=1, **kw):
    row = dict(zip(G, [f'FC-L-{n:03d}', 'Life', 'Insurance Basics', f'Sample term {n}',
                       'A plain definition used only by the tests.', '', '', '', '', '']))
    row.update(kw)
    return row


def write(path, header, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def fixture_rows(name):
    with (FIX / name).open(newline='', encoding='utf-8') as fh:
        return list(csv.DictReader(fh))


class Cards(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        shutil.copytree(ROOT / 'question-bank', 'question-bank',
                        ignore=shutil.ignore_patterns('waves-archive'))
        os.makedirs('site/data')
        for f in (ROOT / 'site/data').glob('*'):
            shutil.copy(f, 'site/data')
        os.makedirs('incoming')
        for deck, kind, _ in banks.all_card_banks():  # start every test from empty decks
            for path in banks.card_bank_paths(deck, kind):
                write(path, cards.headers_for(deck, kind), [])
        cards.errors, cards.warnings = [], []
        cards._running_max.clear()
        cards._running_names.clear()

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def check(self, path):
        cards.errors, cards.warnings = [], []
        cards._running_max.clear()
        cards._running_names.clear()
        cards.validate(str(path))
        return cards.errors

    def assertError(self, path, text):
        errs = self.check(path)
        self.assertTrue(any(text in e for e in errs), f'expected "{text}" in {errs}')

    # --- happy path -----------------------------------------------------
    def test_fixtures_are_valid(self):
        for f in sorted(FIX.glob('*.csv')):
            shutil.copy(f, 'incoming')
            self.assertEqual(self.check(Path('incoming') / f.name), [], f.name)

    def test_banks_have_headers_and_copies_match(self):
        for deck, kind, path in banks.all_card_banks():
            with open(ROOT / path, encoding='utf-8') as fh:
                self.assertEqual(next(csv.reader(fh)), cards.headers_for(deck, kind), path)
            self.assertEqual((ROOT / path).read_text(),
                             (ROOT / 'site/data' / os.path.basename(path)).read_text())

    # --- names and headers ---------------------------------------------
    def test_card_files_never_reach_the_question_pipeline(self):
        self.assertTrue(banks.is_card_file('incoming/FC_LH_1.csv'))
        self.assertFalse(banks.is_card_file('incoming/PC_General_1.csv'))
        self.assertEqual(cards.parse_name('incoming/FC_PC_Wave_3_CA-TX.csv'),
                         ('PC', 'state', 3, ['CA', 'TX']))

    def test_bad_name(self):
        write('incoming/FC_Life_1.csv', G, [lh_row()])
        self.assertError('incoming/FC_Life_1.csv', 'card files must be named')

    def test_bad_headers(self):
        write('incoming/FC_LH_1.csv', G[:-1], [{k: v for k, v in lh_row().items() if k in G[:-1]}])
        self.assertError('incoming/FC_LH_1.csv', 'headers must be exactly')

    # --- text rules -----------------------------------------------------
    def test_non_ascii(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(Definition='A smart \u2019quote\u2019 sneaks in.')])
        self.assertError('incoming/FC_LH_1.csv', 'non-ASCII')

    def test_definition_rules(self):
        write('incoming/FC_LH_1.csv', G, [
            lh_row(1, Definition='x' * 241),
            lh_row(2, Definition='One. Two. Three.'),
            lh_row(3, Term='Premium', Definition='Premium is the price of a policy.'),
            lh_row(4, Definition=''),
        ])
        errs = self.check('incoming/FC_LH_1.csv')
        for text in ('maximum is 240', 'must not start by repeating', 'Definition is empty'):
            self.assertTrue(any(text in e for e in errs), text)
        self.assertTrue(any('longer than two sentences' in w for w in cards.warnings))

    def test_abbreviations_are_not_sentences(self):
        for text in ('Set by W. Va. Code 33-13-3. Applies to each premium.',
                     'Required under U.S. law, e.g. for annuities.'):
            self.assertLessEqual(cards.sentence_count(text), 2, text)
        self.assertEqual(cards.sentence_count('One. Two. Three.'), 3)

    def test_long_definition_warns(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(Definition='y' * 170 + '.')])
        self.assertEqual(self.check('incoming/FC_LH_1.csv'), [])
        self.assertTrue(any('target is under 160' in w for w in cards.warnings))

    def test_term_and_alias_collisions(self):
        write('incoming/FC_LH_1.csv', G, [
            lh_row(1, Term='Beneficiary'),
            lh_row(2, Term='beneficiary!'),
            lh_row(3, Term='Grace period', **{'Also Known As': 'Beneficiary'}),
            lh_row(4, Term='Rider', **{'Also Known As': 'rider'}),
        ])
        errs = self.check('incoming/FC_LH_1.csv')
        self.assertEqual(sum('already used by FC-L-001' in e for e in errs), 2)
        self.assertTrue(any('repeats the term' in e for e in errs))

    # --- IDs, lines, topics --------------------------------------------
    def test_sequence_and_line_letter(self):
        write('incoming/FC_LH_1.csv', G, [
            lh_row(1), lh_row(3),
            dict(lh_row(1), ID='FC-H-001', Term='Health term'),          # Line Life but H id
        ])
        errs = self.check('incoming/FC_LH_1.csv')
        self.assertTrue(any('breaks sequence (next should be FC-L-002)' in e for e in errs))
        self.assertTrue(any('should start with FC-L-' in e for e in errs))

    def test_four_digit_ids_after_999(self):  # #1696: the shared SEC deck passed FC-SEC-999
        rx = cards.id_pattern('SEC', 'general')
        for good in ('FC-SEC-001', 'FC-SEC-999', 'FC-SEC-1000', 'FC-SEC-9999'):
            self.assertTrue(rx.match(good), good)
        for bad in ('FC-SEC-01', 'FC-SEC-0999', 'FC-SEC-10000'):
            self.assertFalse(rx.match(bad), bad)
        self.assertEqual(rx.match('FC-SEC-1000').group(2), '1000')
        self.assertEqual(cards.id_fmt('SEC', 'general', 'SEC', 1000), 'FC-SEC-1000')
        self.assertEqual(cards.id_fmt('SEC', 'general', 'SEC', 7), 'FC-SEC-007')
        self.assertTrue(cards.id_pattern('LH', 'general').match('FC-L-1000'))
        self.assertFalse(cards.id_pattern('LH', 'state').match('FC-LH-CA-1000'))

    def test_topic_must_exist_in_question_bank(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(Topic='Made Up Topic')])
        self.assertError('incoming/FC_LH_1.csv', 'is not a Life topic')
        write('incoming/FC_LH_2.csv', G, [lh_row(Line='Health', ID='FC-H-001', Topic='Annuities')])
        self.assertError('incoming/FC_LH_2.csv', 'is not a Health topic')

    def test_general_sources_are_all_or_nothing(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(**{'Source URL': 'http://example.com'})])
        errs = self.check('incoming/FC_LH_1.csv')
        self.assertTrue(any('Source is required when any source column' in e for e in errs))
        self.assertTrue(any('HTTPS' in e for e in errs))

    def test_related_unknown_is_a_warning(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(1, Related='Sample term 2; Not here yet'), lh_row(2)])
        self.assertEqual(self.check('incoming/FC_LH_1.csv'), [])
        self.assertEqual(sum('Not here yet' in w for w in cards.warnings), 1)

    # --- securities -------------------------------------------------------
    def test_securities_exams_column(self):
        rows = fixture_rows('FC_SEC_1.csv')
        rows[0]['Exams'] = 'S6=F9'
        rows[1]['Exams'] = 'S8=1'
        rows[2]['Exams'] = 'SIE'
        rows[3]['Exams'] = ''
        rows[4]['Source URL'] = ''
        write('incoming/FC_SEC_1.csv', banks.CARD_SEC_HEADERS, rows)
        errs = self.check('incoming/FC_SEC_1.csv')
        for text in ('S6 section must be one of', 'unknown exam "S8"', 'needs its outline section',
                     'Exams is empty', 'Source URL is required'):
            self.assertTrue(any(text in e for e in errs), text)

    # --- state decks ------------------------------------------------------
    def test_state_rules(self):
        rows = fixture_rows('FC_LH_Wave_1_WV.csv')
        rows[1]['Source'] = ''
        rows[2]['Topic'] = 'Not A State Topic'
        rows.append(dict(rows[0], ID='FC-LH-OH-001', State='OH', Term='Ohio term'))
        write('incoming/FC_LH_Wave_1_WV.csv', banks.CARD_STATE_HEADERS, rows)
        errs = self.check('incoming/FC_LH_Wave_1_WV.csv')
        for text in ('Source is required', 'is not a state topic', 'not in the file name'):
            self.assertTrue(any(text in e for e in errs), text)

    def test_same_term_allowed_in_different_states(self):
        rows = fixture_rows('FC_LH_Wave_1_WV.csv')[:1]
        rows.append(dict(rows[0], ID='FC-LH-OH-001', State='OH'))
        write('incoming/FC_LH_Wave_1_OH-WV.csv', banks.CARD_STATE_HEADERS, rows)
        self.assertEqual(self.check('incoming/FC_LH_Wave_1_OH-WV.csv'), [])

    # --- merge and duplicate scan -------------------------------------------
    def test_merge_writes_both_copies_then_next_batch_continues(self):
        shutil.copy(FIX / 'FC_LH_1.csv', 'incoming')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(merge_wave.main(), 0)
        qb, data = banks.card_bank_paths('LH', 'general')
        self.assertEqual(Path(qb).read_text(), Path(data).read_text())
        self.assertEqual(len(Path(qb).read_text().strip().splitlines()), 6)
        self.assertTrue(Path('question-bank/waves-archive/FC_LH_1.csv').exists())
        write('incoming/FC_LH_2.csv', G, [lh_row(5, Term='Fresh term')])
        self.assertEqual(self.check('incoming/FC_LH_2.csv'), [])
        write('incoming/FC_LH_3.csv', G, [lh_row(5, Term='Beneficiary')])
        errs = self.check('incoming/FC_LH_3.csv')
        self.assertTrue(any('already used by FC-L-002' in e for e in errs))

    def test_two_open_batches_chain_ids(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(1)])
        write('incoming/FC_LH_2.csv', G, [lh_row(2)])
        out = io.StringIO()
        validate_wave.errors = []
        cards.errors, cards.warnings = [], []
        with contextlib.redirect_stdout(out):
            self.assertEqual(validate_wave.main(), 0, out.getvalue())

    def test_validate_wave_reports_card_errors(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(Term='')])
        validate_wave.errors = []
        cards.errors, cards.warnings = [], []
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(validate_wave.main(), 1)
        self.assertIn('Term is empty', out.getvalue())

    def test_duplicate_scan(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(1, Term='Insurable interest')])
        write('incoming/FC_LH_2.csv', G, [lh_row(2, Term='Insurable  Interest')])
        state = fixture_rows('FC_LH_Wave_1_WV.csv')[:1]
        state[0]['Term'] = 'Insurable interest'
        write('incoming/FC_LH_Wave_1_WV.csv', banks.CARD_STATE_HEADERS, state)
        errs, warns = cards.duplicate_scan()
        self.assertTrue(any('repeats the term of FC-L-001' in e for e in errs))
        self.assertTrue(any('state cards should be state-specific' in w for w in warns))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(check_duplicates.main(), 1)
        self.assertIn('cards LH GENERAL', out.getvalue())

    def test_all_fixture_decks_round_trip_through_commands(self):
        for f in FIX.glob('*.csv'):
            shutil.copy(f, 'incoming')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(validate_wave.main(), 0)
            self.assertEqual(check_duplicates.main(), 0)
            self.assertEqual(merge_wave.main(), 0)
        for deck, kind, bank in banks.all_card_banks():
            if deck in ('RE', 'DP', 'CDL', 'MLO', 'PTCB', 'RN', 'PN'):
                continue  # RE, DP, CDL, MLO and PTCB decks are covered by test_re.py, test_dp.py, test_cdl.py, test_mlo.py and test_ptcb.py; RN and PN by test_nclex.py
            self.assertEqual(Path(bank).read_bytes(), Path(banks.card_bank_paths(deck, kind)[1]).read_bytes())
            self.assertEqual(len(cards.read_dicts(bank)), 5)
        self.assertEqual(len(list(Path('question-bank/waves-archive').glob('FC_*.csv'))), 5)

    def test_numeric_batch_order_and_repeat_validation(self):
        for n in range(1, 12):
            write(f'incoming/FC_LH_{n}.csv', G, [lh_row(n)])
        for _ in range(2):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(validate_wave.main(), 0)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(merge_wave.main(), 0)
        self.assertEqual(cards.bank_max('LH', 'general'), {'L': 11})

    def test_alias_collision_across_pending_batches(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(1, **{'Also Known As': 'Shared alias'})])
        write('incoming/FC_LH_2.csv', G, [lh_row(2, Term='Shared alias')])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(validate_wave.main(), 1)
        self.assertTrue(any('already used by' in e for e in cards.errors))

    def test_invalid_source_types_and_punctuation_term(self):
        write('incoming/FC_LH_1.csv', G, [lh_row(Term='!!!', Source='Example',
            **{'Source URL': 'https://example.com', 'Source Type': 'Verified-ish'})])
        errs = self.check('incoming/FC_LH_1.csv')
        self.assertTrue(any('Term is empty' in e for e in errs))
        self.assertTrue(any('invalid Source Type' in e for e in errs))

    def test_malformed_exam_mapping(self):
        rows = fixture_rows('FC_SEC_1.csv')[:1]
        rows[0]['Exams'] = 'SIE=2=3'
        write('incoming/FC_SEC_1.csv', banks.CARD_SEC_HEADERS, rows)
        self.assertError('incoming/FC_SEC_1.csv', 'malformed outline section')


if __name__ == '__main__':
    unittest.main()
