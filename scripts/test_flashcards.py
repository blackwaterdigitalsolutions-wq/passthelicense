"""Flashcard study tool: loader checks and a browser fixture (issues #218, #466).

    python3 scripts/test_flashcards.py                          # loader unit tests
    python3 scripts/test_flashcards.py --browser-fixture DIR    # build a full site with synthetic cards in DIR

All sample cards are synthetic and live only in temporary directories; they are never written to the
real banks. The fixture turns Life and Health flashcards live and leaves Series 6 as a hidden preview,
so the browser test can check both states.
"""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'site'))
import banks
import flashcards

LH = banks.CARD_GENERAL_HEADERS
SEC = banks.CARD_SEC_HEADERS


def write_csv(path, header, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        w.writerows(rows)


def lh_cards():
    """15 synthetic Life and Health cards across three topics."""
    plan = [('Life', 'Insurance Basics', 6), ('Life', 'Policy Types', 4), ('Health', 'Plan Types and Basics', 5)]
    out, n = [], {'Life': 0, 'Health': 0}
    for line, topic, count in plan:
        for _ in range(count):
            n[line] += 1
            k = sum(n.values())
            out.append(dict(zip(LH, [f'FC-{line[0]}-{n[line]:03d}', line, topic, f'Test term {k:02d}',
                                     f'Synthetic definition number {k:02d} for the browser test.',
                                     'Alt name ' + str(k) if k == 1 else '', '', '', '', ''])))
    return out


def s6_cards():
    out = []
    for i in range(1, 9):
        sec = ('F1', 'F2', 'F3', 'F4')[i % 4]
        out.append(dict(zip(SEC, [f'FC-SEC-{i:03d}', f'S6={sec}; SIE=1', f'Series term {i:02d}', f'Synthetic series definition {i:02d}.',
                                  '', '', 'FINRA fixture', 'https://www.finra.org/rules-guidance/rulebooks/finra-rules/2210', 'Regulation'])))
    return out


def browser_fixture(target):
    """Copy the site to `target`, add synthetic cards, turn Life and Health flashcards on, and build."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    for rel in ('scripts', 'question-bank'):  # build.py reads nothing from these, but keep paths intact
        pass
    write_csv(target / 'site/data/LH_Cards.csv', LH, lh_cards())
    write_csv(target / 'site/data/SEC_Cards.csv', SEC, s6_cards())
    cfg = target / 'site/content/exams.json'
    data = json.loads(cfg.read_text())
    for d in data['exam_defs']:
        d['flashcards_live'] = d['slug'] == 'life-health'
    for d in data['securities_defs']:
        d['flashcards_live'] = False
    cfg.write_text(json.dumps(data))
    subprocess.run([sys.executable, str(target / 'site/build.py')], check=True, stdout=subprocess.DEVNULL)
    return target / 'site/dist'


class Loader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_general_deck_and_topics(self):
        write_csv(f'{self.dir}/LH_Cards.csv', LH, lh_cards())
        cards = flashcards.load_general(self.dir, 'LH_Cards.csv', ['Life', 'Health'])
        self.assertEqual(len(cards), 15)
        topics = flashcards.topics(cards, ['Life', 'Health'])
        self.assertEqual([(t['line'], t['name'], t['count']) for t in topics],
                         [('Life', 'Insurance Basics', 6), ('Life', 'Policy Types', 4), ('Health', 'Plan Types and Basics', 5)])
        self.assertEqual(cards[0]['tkey'], 'life-insurance-basics')

    def test_payload_is_ascii_and_compact(self):
        write_csv(f'{self.dir}/LH_Cards.csv', LH, lh_cards())
        cards = flashcards.load_general(self.dir, 'LH_Cards.csv', ['Life', 'Health'])
        text = flashcards.payload('life-health', cards, flashcards.topics(cards, ['Life', 'Health']))
        text.encode('ascii')
        body = json.loads(text.split('=', 2)[2].rstrip(';\n'))
        self.assertEqual(len(body['cards']), 15)
        self.assertEqual(body['cards'][0]['a'], 'Alt name 1')
        self.assertNotIn('a', body['cards'][1])
        self.assertEqual(body['cards'][14]['k'], 2)

    def test_missing_bank_is_an_empty_deck(self):
        self.assertEqual(flashcards.load_general(self.dir, 'Nope.csv', ['Life']), [])

    def test_secondary_cards_stay_hidden(self):
        rows = lh_cards()[:3]
        rows[1]['Source'], rows[1]['Source URL'], rows[1]['Source Type'] = 'Mirror', 'https://example.com', 'Secondary - mirror'
        write_csv(f'{self.dir}/LH_Cards.csv', LH, rows)
        self.assertEqual([c['id'] for c in flashcards.load_general(self.dir, 'LH_Cards.csv', ['Life', 'Health'])],
                         [rows[0]['ID'], rows[2]['ID']])

    def test_bad_rows_fail_the_build(self):
        rows = lh_cards()[:2]
        rows[1]['Line'] = 'Casualty'
        write_csv(f'{self.dir}/LH_Cards.csv', LH, rows)
        with self.assertRaises(ValueError):
            flashcards.load_general(self.dir, 'LH_Cards.csv', ['Life', 'Health'])
        rows = lh_cards()[:2]
        rows[1]['Term'] = rows[0]['Term'].upper()
        write_csv(f'{self.dir}/LH_Cards.csv', LH, rows)
        with self.assertRaises(ValueError):
            flashcards.load_general(self.dir, 'LH_Cards.csv', ['Life', 'Health'])
        rows = lh_cards()[:1]
        rows[0]['Definition'] = ''
        write_csv(f'{self.dir}/LH_Cards.csv', LH, rows)
        with self.assertRaises(ValueError):
            flashcards.load_general(self.dir, 'LH_Cards.csv', ['Life', 'Health'])

    def test_securities_slice_by_exam(self):
        rows = s6_cards()
        rows[0]['Exams'] = 'SIE=1'      # not a Series 6 card
        write_csv(f'{self.dir}/SEC_Cards.csv', SEC, rows)
        functions = {k: {'name': 'Function ' + k} for k in ('F1', 'F2', 'F3', 'F4')}
        cards = flashcards.load_securities(self.dir, 'SEC_Cards.csv', 'S6', functions)
        self.assertEqual(len(cards), 7)
        topics = flashcards.topics(cards, names={k: f'{k}: Function {k}' for k in functions})
        self.assertEqual([t['name'] for t in topics], ['F1: Function F1', 'F2: Function F2', 'F3: Function F3', 'F4: Function F4'])
        self.assertEqual(len(flashcards.load_securities(self.dir, 'SEC_Cards.csv', 'SIE', {'1': {'name': 'x'}})), 8)

    def test_unknown_section_fails(self):
        write_csv(f'{self.dir}/SEC_Cards.csv', SEC, s6_cards())
        with self.assertRaises(ValueError):
            flashcards.load_securities(self.dir, 'SEC_Cards.csv', 'S6', {'F1': {'name': 'only one'}})

    def test_real_banks_load(self):
        """The committed banks and exam definitions agree (empty banks are fine)."""
        cfg = json.loads((ROOT / 'site/content/exams.json').read_text())
        for d in cfg['exam_defs']:
            flashcards.load_general(str(ROOT / 'site/data'), d['prefix'] + '_Cards.csv', d['lines'])
        for d in cfg['securities_defs']:
            flashcards.load_securities(str(ROOT / 'site/data'), 'SEC_Cards.csv', d['prefix'], d['functions'])
            self.assertIn('flashcards_live', d)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--browser-fixture':
        print(browser_fixture(sys.argv[2]))
    else:
        unittest.main()
