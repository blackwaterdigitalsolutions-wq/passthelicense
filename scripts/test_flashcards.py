"""Flashcard study tool: loader checks and a browser fixture (issues #218, #466).

    python3 scripts/test_flashcards.py                          # loader unit tests
    python3 scripts/test_flashcards.py --browser-fixture DIR    # build a full site with synthetic cards in DIR

All sample cards are synthetic and live only in temporary directories; they are never written to the
real banks. The fixture turns Life and Health and Property and Casualty flashcards live and leaves Series 6 as a hidden preview,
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
                                     'Alt name ' + str(k) if k == 1 else '', 'Test term 01' if k == 2 else '', '', '', ''])))
    return out


STATE = ['ID', 'State', 'Topic', 'Term', 'Definition', 'Also Known As', 'Source', 'Source URL', 'Source Type']


def lh_state_cards():
    """Synthetic Texas (4 cards, two topics) and Ohio (2 cards) decks for the state picker test (issue #471)."""
    plan = [('TX', 'Licensing and CE', 2), ('TX', 'Annuities', 2), ('OH', 'Licensing and CE', 2)]
    out, n = [], {}
    for st, topic, count in plan:
        for _ in range(count):
            n[st] = n.get(st, 0) + 1
            out.append(dict(zip(STATE, [f'FC-LH-{st}-{n[st]:03d}', st, topic, f'{st} term {n[st]}',
                                        f'Synthetic {st} definition {n[st]} for the browser test.', '', 'Fixture', 'https://example.com', 'Statute'])))
    return out


def pc_cards():
    """Six synthetic Property and Casualty cards. The terms are real ones that appear in genuine question
    explanations, so the quiz term-link test can use the real question bank."""
    rows = [('FC-P-001', 'Property', 'Insurance Basics', 'Peril', ''), ('FC-P-002', 'Property', 'Insurance Basics', 'Deductible', ''),
            ('FC-P-003', 'Property', 'Dwelling Policies', 'Replacement cost', ''),
            ('FC-P-004', 'Property', 'Property Policy Structure', 'Actual cash value', 'ACV'),
            ('FC-C-001', 'Casualty', 'Liability Basics', 'Negligence', ''), ('FC-C-002', 'Casualty', 'Auto Physical Damage', 'Subrogation', '')]
    return [dict(zip(LH, [i, line, topic, term, f'Synthetic definition of {term.lower()} for the browser test.', aka, '', '', '', '']))
            for i, line, topic, term, aka in rows]


def s6_cards():
    # a shared bank: each card says which exams it is for, so the glossary can filter by exam
    tags = ['S6=F1; SIE=1', 'S6=F2; SIE=1', 'S6=F3; S7=F3', 'S6=F4', 'SIE=2', 'SIE=2; S7=F1', 'S7=F2', 'S6=F1; S7=F1; SIE=3']
    out = []
    for i, tag in enumerate(tags, 1):
        out.append(dict(zip(SEC, [f'FC-SEC-{i:03d}', tag, f'Series term {i:02d}', f'Synthetic series definition {i:02d}.',
                                  '', '', 'FINRA fixture', 'https://www.finra.org/rules-guidance/rulebooks/finra-rules/2210', 'Regulation'])))
    return out


def browser_fixture(target):
    """Copy the site to `target`, add synthetic cards, turn Life and Health flashcards on, and build."""
    target = Path(target)
    shutil.copytree(ROOT / 'site', target / 'site', ignore=shutil.ignore_patterns('dist', '__pycache__'))
    (target / 'site/content/cheat_sheets.json').write_text('{}\n')
    for rel in ('scripts', 'question-bank'):  # build.py reads nothing from these, but keep paths intact
        pass
    lh = lh_cards()  # one Health card carries a sign image (#1226) for test_flashcards_images_browser.cjs
    for r in lh:
        r.update({'Image': '', 'Image Alt': ''})
    lh[10].update({'Image': 'stop-sign.svg', 'Image Alt': 'Red eight-sided sign with the word STOP'})
    write_csv(target / 'site/data/LH_Cards.csv', LH + banks.DP_IMAGE_HEADERS, lh)
    write_csv(target / 'site/data/SEC_Cards.csv', SEC, s6_cards())
    write_csv(target / 'site/data/PC_Cards.csv', LH, pc_cards())
    write_csv(target / 'site/data/LH_State_Cards.csv', STATE, lh_state_cards())
    write_csv(target / 'site/data/PC_State_Cards.csv', STATE, [])
    cfg = target / 'site/content/exams.json'
    data = json.loads(cfg.read_text())
    for d in data['exam_defs']:
        d['flashcards_live'] = d['slug'] in ('life-health', 'property-casualty')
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
        write_csv(f'{self.dir}/SEC_Cards.csv', SEC, s6_cards())
        functions = {k: {'name': 'Function ' + k} for k in ('F1', 'F2', 'F3', 'F4')}
        cards = flashcards.load_securities(self.dir, 'SEC_Cards.csv', 'S6', functions)
        self.assertEqual(len(cards), 5)       # the cards tagged S6; the rest belong to other exams
        topics = flashcards.topics(cards, names={k: f'{k}: Function {k}' for k in functions})
        self.assertEqual([t['name'] for t in topics], ['F1: Function F1', 'F2: Function F2', 'F3: Function F3', 'F4: Function F4'])
        self.assertEqual(len(flashcards.load_securities(self.dir, 'SEC_Cards.csv', 'SIE', {k: {'name': 'x'} for k in '123'})), 5)

    def test_all_securities_cards_with_their_exams(self):
        write_csv(f'{self.dir}/SEC_Cards.csv', SEC, s6_cards())
        cards = flashcards.load_securities_all(self.dir, 'SEC_Cards.csv')
        self.assertEqual(len(cards), 8)
        self.assertEqual(cards[2]['exams'], {'S6': 'F3', 'S7': 'F3'})
        rows = s6_cards()[:1]
        rows[0]['Exams'] = 'S6'          # a tag with no section
        write_csv(f'{self.dir}/SEC_Cards.csv', SEC, rows)
        with self.assertRaises(ValueError):
            flashcards.load_securities_all(self.dir, 'SEC_Cards.csv')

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


class CardImages(unittest.TestCase):
    """#1226: an optional sign image rides on a card's term side; the build copies the file."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.hdr = LH + banks.DP_IMAGE_HEADERS

    def tearDown(self):
        self.tmp.cleanup()

    def rows(self, img='stop-sign.svg', alt='Red eight-sided sign'):
        out = lh_cards()[:2]
        for r in out:
            r.update({'Image': '', 'Image Alt': ''})
        out[0].update({'Image': img, 'Image Alt': alt})
        return out

    def test_payload_carries_image(self):
        write_csv(f'{self.dir}/X_Cards.csv', self.hdr, self.rows())
        cards = flashcards.load_general(self.dir, 'X_Cards.csv', ['Life'])
        self.assertEqual((cards[0]['img'], cards[0]['alt']), ('stop-sign.svg', 'Red eight-sided sign'))
        self.assertNotIn('img', cards[1])
        self.assertEqual(flashcards.images(cards), {'stop-sign.svg'})
        js = flashcards.payload('x', cards, flashcards.topics(cards, ['Life']))
        self.assertIn('"m":"stop-sign.svg","ma":"Red eight-sided sign"', js)
        self.assertEqual(js.count('"m":'), 1)

    def test_bad_images_stop_the_build(self):
        for img, alt in [('stop-sign.svg', ''), ('', 'Red sign'), ('Stop.SVG', 'Red sign'), ('zz-not-in-q-img.svg', 'Red sign')]:
            write_csv(f'{self.dir}/X_Cards.csv', self.hdr, self.rows(img, alt))
            with self.assertRaises(ValueError, msg=(img, alt)):
                flashcards.load_general(self.dir, 'X_Cards.csv', ['Life'])


class Glossary(unittest.TestCase):
    def test_entries_sort_group_and_anchor(self):
        import glossary
        cards = [dict(id=f'X-{i}', term=t, definition='d', line='L', topic='T', aka=[], related=[], src='', url='')
                 for i, t in enumerate(['beta', '12b-1 fee', 'Alpha', 'alpha!', 'Zebra'])]
        items = glossary.entries(cards)
        self.assertEqual([(t['term'], t['letter']) for t in items],
                         [('12b-1 fee', '#'), ('Alpha', 'A'), ('alpha!', 'A'), ('beta', 'B'), ('Zebra', 'Z')])
        self.assertEqual(len({t['anchor'] for t in items}), 5, 'anchors are unique even when two terms slug the same')
        self.assertEqual(glossary.jump_html(items).count('<a '), 4)

    def test_html_has_every_term_and_escapes(self):
        import glossary
        cards = [dict(id='X-1', term='Tom & Jerry <b>', definition='A "quote" & more', line='L', topic='T',
                      aka=['TJ'], related=['Other'], src='Rule 1', url='https://example.com/r'),
                 dict(id='X-2', term='Other', definition='Second', line='L', topic='T', aka=[], related=[], src='', url='')]
        items = glossary.entries(cards)
        out = glossary.letters_html(items, lambda t: f'../flashcards/x.html#card={t["id"]}')
        self.assertIn('Tom &amp; Jerry &lt;b&gt;', out)
        self.assertNotIn('<b>', out)
        self.assertIn('Also called: TJ', out)
        self.assertIn('See also: <a href="#other">Other</a>', out)
        self.assertIn('href="../flashcards/x.html#card=X-1"', out)
        self.assertIn('rel="nofollow noopener"', out)
        ld = glossary.structured_data('Test', 'https://x/g', items, 'https://x/g')
        self.assertEqual([t['name'] for t in ld['hasDefinedTerm']], ['Other', 'Tom & Jerry <b>'])
        self.assertNotIn('description', ld['hasDefinedTerm'][0])


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--browser-fixture':
        print(browser_fixture(sys.argv[2]))
    else:
        unittest.main()
