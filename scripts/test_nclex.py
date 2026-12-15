"""NCLEX setup regressions (#1563, master #1560). Fixtures stay in temporary directories.

Covers the item schema for all 17 item types (site/ngn_items.py), case studies, the file rules (names, ID
blocks, status), the validator, merger and duplicate scan wiring, the status commands (mark-checked, publish,
reopen), the scoring library agreeing with the schema's max_points (#1564) and the site registry loading only
published items for the two hidden NGN exams."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

import check_duplicates
import merge_wave
import nclex
import validate_wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'site'))
import fields  # noqa: E402
import ngn_items as ngn  # noqa: E402

REF = [{'source': 'Fixture Nursing Text, 1st ed.', 'detail': 'Chapter 1', 'url': 'https://example.org/fixture'}]
CRED = {'insurance', 'securities'}


def opts(prefix, n):
    return [{'id': f'{prefix}{i}', 'text': f'Fixture {prefix} option {i}'} for i in range(1, n + 1)]


def item(iid, item_type, layout, key, model, unit, mx, ui, rationale_ids, exam=None, **over):
    exam = exam or iid.split('-')[0]
    it = {
        'item_id': iid, 'exam': exam, 'case_id': None, 'case_step': None, 'ncjmm_function': None,
        'client_need': 'SIPC', 'integrated_process': ['Clinical Judgment'], 'topic': 'Fixture topic',
        'subtopic': '', 'difficulty': 3, 'bloom_level': 'apply', 'item_type': item_type, 'is_trend': False,
        'stem': f'Fixture stem for {iid}?', 'instructions': '' if item_type == 'mc' else 'Fixture instructions.',
        'exhibit_refs': [], 'layout': layout, 'key': key, 'scoring_model': model, 'scoring_unit': unit,
        'max_points': mx, 'ui_constraints': ui,
        'rationale_overall': 'Fixture overall rationale.',
        'rationale_by_option': {i: f'Fixture rationale for {i}.' for i in rationale_ids},
        'teaching_point': 'Fixture teaching point.', 'references': copy.deepcopy(REF), 'number_sources': [],
        'status': 'draft', 'author_id': 'claude', 'checked_by': '', 'checked_date': '', 'guideline_flags': [],
    }
    it.update(over)
    return it


def every_type(exam='RN', start=1):
    """One valid standalone item of each non-NGN type, numbered from start (bow-tie and trend are NGN IDs)."""
    o6, o5, o4 = opts('o', 6), opts('o', 5), opts('o', 4)
    sl = {'s1': opts('a', 3), 's2': opts('b', 4)}
    sl_ids = [o['id'] for v in sl.values() for o in v]
    tok = opts('t', 5)
    segs = [{'text': 'Client reports'}] + [{'id': f'h{i}', 'text': f'finding {i}'} for i in range(1, 7)]
    rows = opts('r', 4)
    cols = opts('c', 3)
    specs = [
        ('mc', {'options': o4}, {'correct': 'o2'}, 'zero_one', 'item', 1, {'select': 1}, ['o1', 'o2', 'o3', 'o4']),
        ('sata', {'options': o5}, {'correct': ['o1', 'o3', 'o4']}, 'plus_minus', 'item', 3, {'min_select': 1},
         [o['id'] for o in o5]),
        ('select_n', {'options': o6, 'select': 2}, {'correct': ['o2', 'o5']}, 'zero_one', 'option', 2,
         {'select': 2}, [o['id'] for o in o6]),
        ('mr_grouping', {'groups': [{'id': 'g1', 'label': 'System 1', 'options': opts('x', 3)},
                                    {'id': 'g2', 'label': 'System 2', 'options': opts('y', 3)}]},
         {'correct': {'g1': ['x1'], 'g2': ['y2', 'y3']}}, 'plus_minus', 'group', 3, {'min_per_group': 1},
         ['x1', 'x2', 'x3', 'y1', 'y2', 'y3']),
        ('matrix_mc', {'rows': rows, 'columns': cols}, {'correct': {'r1': 'c1', 'r2': 'c2', 'r3': 'c3', 'r4': 'c1'}},
         'zero_one', 'row', 4, {'one_per_row': True}, ['r1', 'r2', 'r3', 'r4']),
        ('matrix_mr', {'rows': rows, 'columns': cols}, {'correct': {'c1': ['r1'], 'c2': ['r2', 'r3'], 'c3': ['r4']}},
         'plus_minus', 'column', 4, {'min_per_column': 1}, ['r1', 'r2', 'r3', 'r4']),
        ('dropdown_cloze', {'text': 'The client is at risk for {s1} because of {s2}.', 'slots': sl},
         {'correct': {'s1': 'a1', 's2': 'b3'}}, 'zero_one', 'slot', 2, {'fill_all': True}, sl_ids),
        ('dropdown_table', {'table': {'columns': ['Finding', 'Meaning'], 'rows': [['Pulse', '{s1}'], ['Skin', '{s2}']]},
                            'slots': sl}, {'correct': {'s1': 'a2', 's2': 'b1'}}, 'zero_one', 'slot', 2,
         {'fill_all': True}, sl_ids),
        ('dropdown_rationale', {'text': 'The client is at risk for {s1} as evidenced by {s2}.', 'slots': sl},
         {'correct': {'s1': 'a1', 's2': 'b2'}, 'pairs': [['s1', 's2']]}, 'rationale', 'pair', 1,
         {'fill_all': True}, sl_ids),
        ('dnd_cloze', {'text': 'First {s1}, then {s2}.', 'tokens': tok}, {'correct': {'s1': 't1', 's2': 't4'}},
         'zero_one', 'slot', 2, {'fill_all': True}, [t['id'] for t in tok]),
        ('dnd_rationale', {'text': 'Risk of {s1} as shown by {s2}.', 'tokens': tok},
         {'correct': {'s1': 't1', 's2': 't2'}, 'pairs': [['s1', 's2']]}, 'rationale',
         'pair', 1, {'fill_all': True}, [t['id'] for t in tok]),
        ('highlight_text', {'segments': segs}, {'correct': ['h2', 'h4']}, 'plus_minus', 'item', 2, {'min_select': 1},
         ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']),
        ('highlight_table', {'columns': ['Time', 'Finding'], 'rows': [{'id': f'r{i}', 'cells': ['0800', f'F{i}']}
                                                                     for i in range(1, 7)]},
         {'correct': ['r3']}, 'zero_one', 'item', 1, {'min_select': 1}, [f'r{i}' for i in range(1, 7)]),
        ('ordered_response', {'options': o4}, {'sequence': ['o3', 'o1', 'o4', 'o2']}, 'dichotomous', 'item', 1,
         {'order_all': True}, ['o1', 'o2', 'o3', 'o4']),
        ('calc_fib', {'units': 'mL/hr', 'rounding': 'whole'}, {'answer': 125, 'tolerance': 0}, 'dichotomous',
         'item', 1, {'numeric': True}, []),
        ('hotspot_image', {'image': 'fixture-chest.svg', 'alt': 'Fixture chest outline', 'regions': [
            {'id': 'p1', 'label': 'Area 1', 'shape': 'circle', 'coords': [10, 10, 5]},
            {'id': 'p2', 'label': 'Area 2', 'shape': 'rect', 'coords': [0, 0, 5, 5]},
            {'id': 'p3', 'label': 'Area 3', 'shape': 'poly', 'coords': [0, 0, 4, 0, 2, 3]}]}, {'correct': 'p2'}, 'dichotomous', 'item', 1,
         {'select': 1}, ['p1', 'p2', 'p3']),
    ]
    return [item(f'{exam}-{start + i:04d}', t, lay, key, m, u, mx, ui, rids, exam=exam)
            for i, (t, lay, key, m, u, mx, ui, rids) in enumerate(specs)]


def trend_table():
    return {'tabs': [{'tab': 'Vital Signs', 'version': 1, 'entries': [
        {'time': '0800', 'table': {'columns': ['Time', 'Pulse'], 'rows': [['0800', '88'], ['1200', '104'],
                                                                         ['1600', '118']]}}]}]}


def ngn_items_for(exam='RN', start=1):
    cond, acts, pars = opts('k', 4), opts('a', 5), opts('m', 5)
    bow = item(f'{exam}-NGN-{start:04d}', 'bowtie', {'condition': cond, 'actions': acts, 'parameters': pars},
               {'condition': 'k1', 'actions': ['a1', 'a3'], 'parameters': ['m2', 'm5']}, 'zero_one', 'target', 5,
               {'condition': 1, 'actions': 2, 'parameters': 2},
               [o['id'] for o in cond + acts + pars], exam=exam, ncjmm_function='take_action')
    trend = item(f'{exam}-NGN-{start + 1:04d}', 'sata', {'options': opts('o', 5)}, {'correct': ['o1']}, 'plus_minus',
                 'item', 1, {'min_select': 1}, [f'o{i}' for i in range(1, 6)], exam=exam,
                 ncjmm_function='evaluate_outcomes', is_trend=True, exhibit=trend_table())
    return [bow, trend]


def case(exam='RN', n=1):
    cid = f'{exam}-CS-{n:03d}'
    c = {'case_id': cid, 'exam': exam, 'title': f'Fixture case {n}', 'setting': 'Medical-surgical unit',
         'client_summary': f'A fixture client number {n} with fixture findings for case {n}.',
         'client_need_tags': ['PA'], 'item_ids': [f'{cid}-{s}' for s in range(1, 7)],
         'tabs': [{'tab': "Nurses' Notes", 'version': 1, 'entries': [{'time': '1330', 'text': 'Fixture note 1.'}]},
                  {'tab': "Nurses' Notes", 'version': 2, 'entries': [{'time': '1330', 'text': 'Fixture note 1.'},
                                                                      {'time': '1500', 'text': 'Fixture note 2.'}]},
                  {'tab': 'Laboratory Results', 'version': 1, 'entries': [
                      {'table': {'columns': ['Test', 'Result'], 'rows': [['Fixture', '1.0']]}}]}],
         'references': copy.deepcopy(REF), 'status': 'draft', 'author_id': 'claude', 'checked_by': '',
         'checked_date': '', 'guideline_flags': []}
    base = every_type(exam)
    pick = [base[11], base[5], base[8], base[4], base[1], base[4]]  # highlight, matrix MR, rationale, matrix MC x2, SATA
    items = []
    for step, b in enumerate(pick, 1):
        it = copy.deepcopy(b)
        it.update(item_id=f'{cid}-{step}', case_id=cid, case_step=step, ncjmm_function=ngn.FUNCTIONS[step - 1],
                  exhibit_refs=[{'tab': "Nurses' Notes", 'version': 1 if step < 4 else 2}])
        it['stem'] = f'Fixture case {n} step {step}?'
        items.append(it)
    return c, items


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n')


class Tmp(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        os.chdir(self._tmp.name)
        for d in ('incoming', 'question-bank', 'site/data'):
            os.makedirs(d)
        nclex.write_bank([], [])
        os.makedirs('site/src/q-img')
        Path('site/src/q-img/fixture-chest.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')

    def tearDown(self):
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def errs(self, items, cases=()):
        return ngn.check_bank(list(items), list(cases))[0]

    def file_errs(self, name, data):
        write(f'incoming/{name}', data)
        return nclex.validate_file(f'incoming/{name}')[0]


class Schema(Tmp):
    def test_every_type_is_valid(self):
        items = every_type() + ngn_items_for()
        items[0]['guideline_flags'] = ['DAILYMED:furosemide', 'CDC_ISOLATION']
        self.assertEqual(len({i['item_type'] for i in items}), len(ngn.TYPES))
        self.assertEqual(self.errs(items), [])

    def test_case_study_is_valid(self):
        c, items = case()
        self.assertEqual(self.errs(items, [c]), [])

    def test_scoring_and_ui_must_match_the_layout(self):
        sata = every_type()[1]
        for change, needle in ((dict(max_points=5), 'max_points must be 3'),
                               (dict(scoring_model='zero_one'), 'scoring_model for sata must be plus_minus'),
                               (dict(scoring_unit='option'), 'scoring_unit for sata is item'),
                               (dict(ui_constraints={'select': 1}), 'ui_constraints must be')):
            bad = dict(copy.deepcopy(sata), **change)
            self.assertTrue(any(needle in e for e in self.errs([bad])), (change, self.errs([bad])))

    def test_every_option_needs_a_rationale(self):
        bad = every_type()[0]
        del bad['rationale_by_option']['o3']
        self.assertTrue(any('rationale_by_option needs' in e for e in self.errs([bad])))

    def test_type_rules(self):
        t = every_type()
        cases = []
        x = copy.deepcopy(t[2]); x['layout']['select'] = 3; cases.append((x, 'select_n needs'))
        x = copy.deepcopy(t[5]); x['key']['correct']['c3'] = []; cases.append((x, 'at least one per column'))
        x = copy.deepcopy(t[8]); x['key']['pairs'] = [['s2', 's1'], ['s1', 's2']]; cases.append((x, 'key.pairs'))
        x = copy.deepcopy(t[9]); x['layout']['tokens'] = opts('t', 4)[:2]; cases.append((x, 'tokens needs 4-10'))
        x = copy.deepcopy(t[14]); x['key']['answer'] = 12.5; cases.append((x, 'already rounded'))
        x = copy.deepcopy(t[13]); x['key']['sequence'] = ['o1', 'o2']; cases.append((x, 'key.sequence'))
        x = copy.deepcopy(t[11]); x['key']['correct'] = [f'h{i}' for i in range(1, 7)]; cases.append((x, 'highlight needs'))
        x = copy.deepcopy(t[11]); x['layout']['segments'] = x['layout']['segments'][:5]; x['key']['correct'] = ['h1']
        x['rationale_by_option'] = {f'h{i}': 'r' for i in range(1, 5)}; cases.append((x, 'highlight needs 6-15'))
        x = copy.deepcopy(t[0]); x['layout']['options'] = opts('o', 5); cases.append((x, 'layout.options needs 4-4'))
        x = copy.deepcopy(t[10]); x['layout']['text'] = 'Risk of {s1} as shown by {s2} and {s3}.'
        cases.append((x, 'needs 2-2 distinct'))
        bow = ngn_items_for()[0]
        x = copy.deepcopy(bow); x['key']['actions'] = ['a1', 'a1']; cases.append((x, 'two distinct actions'))
        for bad, needle in cases:
            self.assertTrue(any(needle in e for e in self.errs([bad])), (bad['item_type'], needle, self.errs([bad])))

    def test_common_rules(self):
        mc = every_type()[0]
        for change, needle in ((dict(stem='Smart “quotes”?'), 'plain ASCII'),
                               (dict(client_need='MOC', exam='PN', item_id='PN-0001'), 'client_need must be one of'),
                               (dict(bloom_level='remember'), 'bloom_level'),
                               (dict(item_id='RN-001'), 'item_id must look like'),
                               (dict(extra='x'), 'unknown keys'),
                               (dict(status='published'), 'needs checked_by and checked_date'),
                               (dict(checked_by='Muse'), 'a draft has empty checked_by'),
                               (dict(guideline_flags=['AHA2020']), 'guideline_flags'),
                               (dict(guideline_flags=['DAILYMED:Lasix']), 'guideline_flags'),
                               (dict(references=[{'source': 'X', 'url': 'http://x'}]), 'each reference'),
                               (dict(integrated_process=['Nursing Process'], exam='PN', item_id='PN-0001',
                                     client_need='CC'), 'integrated_process'),
                               (dict(body_system='heart'), 'body_system')):
            bad = dict(copy.deepcopy(mc), **change)
            self.assertTrue(any(needle in e for e in self.errs([bad])), (change, self.errs([bad])))
        self.assertEqual(self.errs([dict(copy.deepcopy(mc), body_system='cardiovascular')]), [], 'body_system is optional')

    def test_ngn_ids_and_trend(self):
        bow, trend = ngn_items_for()
        self.assertTrue(any('use the RN-NGN-0001 IDs' in e for e in self.errs([dict(bow, item_id='RN-0001')])))
        short = copy.deepcopy(trend)
        short['exhibit']['tabs'][0]['entries'][0]['table']['rows'].pop()
        self.assertTrue(any('at least 3 time points' in e for e in self.errs([short])))
        no_ex = copy.deepcopy(trend)
        del no_ex['exhibit']
        self.assertTrue(any('trend item needs an exhibit' in e for e in self.errs([no_ex])))
        self.assertTrue(any('name their ncjmm_function' in e for e in self.errs([dict(bow, ncjmm_function=None)])))
        in_case = dict(copy.deepcopy(bow), case_id='RN-CS-001')
        self.assertTrue(any('standalone item' in e for e in self.errs([in_case])))

    def test_numbers_need_sources(self):
        mc = every_type()[0]
        mc['rationale_overall'] = 'Normal potassium is 3.5 to 5.0 mEq/L, so give it within 1 hour.'
        e = self.errs([mc])
        self.assertTrue(any('"3.5 to 5.0 mEq/L"' in x for x in e) and any('"1 hour"' in x for x in e), e)
        mc['number_sources'] = [{'value': '3.5 to 5.0 mEq/L', 'refs': [0]}, {'value': 'within 1 hour', 'refs': [0]}]
        self.assertEqual(self.errs([mc]), [])
        mc['stem'] = 'The client weighs 70 kg. Which action?'
        mc['rationale_overall'] = 'At 70 kg the dose is right.'  # scenario data the item shows
        mc['number_sources'] = []
        self.assertEqual(self.errs([mc]), [])
        mc['number_sources'] = [{'value': '70 kg', 'refs': [3]}]
        self.assertTrue(any('number_sources is a list' in x for x in self.errs([mc])))

    def test_case_rules(self):
        c, items = case()
        bad = copy.deepcopy(items)
        bad[2]['ncjmm_function'] = 'take_action'
        self.assertTrue(any('step 3 of a case study is prioritize_hypotheses' in e for e in self.errs(bad, [c])))
        bad = copy.deepcopy(items)
        bad[4]['exhibit_refs'] = [{'tab': "Nurses' Notes", 'version': 1}]
        self.assertTrue(any('goes back to v1' in e for e in self.errs(bad, [c])))
        bad = copy.deepcopy(items)
        bad[0]['exhibit_refs'] = [{'tab': 'Imaging', 'version': 1}]
        self.assertTrue(any('not in RN-CS-001' in e for e in self.errs(bad, [c])))
        self.assertTrue(any('item RN-CS-001-6 is missing' in e for e in self.errs(items[:5], [c])))
        c2 = dict(copy.deepcopy(c), tabs=c['tabs'] + [{'tab': 'Imaging', 'version': 2, 'entries': [{'text': 'x'}]}])
        self.assertTrue(any('versions must count up from 1' in e for e in self.errs(items, [c2])))
        pub = dict(copy.deepcopy(c), status='published', checked_by='Muse', checked_date='2026-12-20')
        self.assertTrue(any('published case study needs all six items published' in e for e in self.errs(items, [pub])))

    def test_pn_scope_warning(self):
        mc = every_type('PN')[0]
        mc['client_need'] = 'CC'
        mc['layout']['options'][1]['text'] = 'Assess the client lung sounds'
        e, w = ngn.check_item(mc)
        self.assertEqual(e, [])
        self.assertTrue(any('"assess"' in x for x in w), w)


class CardDecks(unittest.TestCase):
    """NCLEX flashcards (#1599): one deck per exam, topics are the client needs."""
    def test_card_files_and_topics(self):
        import banks
        import cards
        self.assertTrue(cards.NAME_GENERAL.match('FC_RN_1.csv'))
        self.assertTrue(cards.NAME_GENERAL.match('FC_PN_12.csv'))
        self.assertFalse(cards.NAME_GENERAL.match('FC_NCLEX_1.csv'))
        rn = cards.allowed_topics('RN', 'general')
        pn = cards.allowed_topics('PN', 'general')
        self.assertEqual(rn, {'NCLEX-RN': set(ngn.CLIENT_NEEDS['RN'].values())})
        self.assertEqual(pn, {'NCLEX-PN': set(ngn.CLIENT_NEEDS['PN'].values())})
        self.assertIn('Coordinated Care', pn['NCLEX-PN'])
        self.assertNotIn('Coordinated Care', rn['NCLEX-RN'])
        for deck in ('RN', 'PN'):
            for p in banks.card_bank_paths(deck, 'general'):
                self.assertTrue(os.path.exists(os.path.join(ROOT, p)) or os.path.exists(p), p)


class Files(Tmp):
    def test_names_and_blocks(self):
        self.assertEqual(self.file_errs('NCLEX_RN_1.json', {'items': every_type()}), [])
        self.assertEqual(self.file_errs('NCLEX_RN_3.json', {'items': every_type(start=201)}), [])
        e = self.file_errs('NCLEX_RN_2.json', {'items': every_type(start=1)})
        self.assertTrue(any('IDs must run RN-0101' in x for x in e), e)
        self.assertTrue(any('NCLEX files are named' in x for x in self.file_errs('NCLEX_XX_1.json', {'items': []})))
        self.assertTrue(any('NCLEX files are named' in x for x in self.file_errs('NCLEX_NGN_CS_1.json', {'items': []})))
        e = self.file_errs('NCLEX_PN_1.json', {'items': every_type()})
        self.assertTrue(any('every item in an PN file is exam PN' in x for x in e), e)
        self.assertEqual(self.file_errs('NCLEX_NGN_2.json', {'items': ngn_items_for('PN', 101)}), [])
        c, items = case('PN', 21)
        self.assertEqual(self.file_errs('NCLEX_PN_CS_2.json', {'cases': [c], 'items': items}), [])
        e = self.file_errs('NCLEX_PN_CS_1.json', {'cases': [c], 'items': items})
        self.assertTrue(any('IDs must run PN-CS-001' in x for x in e), e)
        e = self.file_errs('NCLEX_RN_1.json', {'items': every_type(), 'cases': []})
        self.assertTrue(any('must be exactly {"items": [...]}' in x for x in e), e)

    def test_new_items_are_never_published(self):
        items = every_type()
        items[0].update(status='published', checked_by='Muse', checked_date='2026-12-20')
        e = self.file_errs('NCLEX_RN_1.json', {'items': items})
        self.assertTrue(any('publishing is a later step' in x for x in e), e)

    def test_pipeline_validate_merge_duplicates(self):
        c, citems = case('RN', 1)
        same = every_type()
        for i, it in enumerate(same):
            it['item_id'] = f'RN-{101 + i:04d}'
        write('incoming/NCLEX_RN_2.json', {'items': same})
        write('incoming/NCLEX_RN_1.json', {'items': every_type()})
        write('incoming/NCLEX_RN_CS_1.json', {'cases': [c], 'items': citems})
        write('incoming/NCLEX_NGN_1.json', {'items': ngn_items_for()})
        self.assertEqual(validate_wave.main(), 0)
        # batch 2 repeats batch 1 word for word: exact duplicates the scan must catch
        self.assertEqual(check_duplicates.main(), 1)
        b2 = every_type(start=101)
        for it in b2:
            it['stem'] += ' Batch two wording.'
            for v in it['layout'].values():
                for o in (v if isinstance(v, list) else []):
                    if isinstance(o, dict) and 'text' in o:
                        o['text'] += ' b2'
        write('incoming/NCLEX_RN_2.json', {'items': b2})
        self.assertEqual(check_duplicates.main(), 0)
        self.assertEqual(merge_wave.main(), 0)  # batch 2 is merged by itself before batch 1 is fine
        items, cases = nclex.read_bank()
        self.assertEqual(len(items), 16 + 16 + 6 + 2)
        self.assertEqual([c['case_id'] for c in cases], ['RN-CS-001'])
        self.assertEqual(nclex.read_bank('site/data'), (items, cases))
        self.assertEqual(sorted(os.listdir('question-bank/waves-archive')),
                         ['NCLEX_NGN_1.json', 'NCLEX_RN_1.json', 'NCLEX_RN_2.json', 'NCLEX_RN_CS_1.json'])
        self.assertEqual(os.listdir('incoming'), [])
        # the same batch again is refused (its IDs are taken)
        write('incoming/NCLEX_RN_1.json', {'items': every_type()})
        self.assertEqual(validate_wave.main(), 1)
        self.assertEqual(merge_wave.main(), 1)
        self.assertTrue(os.path.exists('incoming/NCLEX_RN_1.json'))

    def test_bank_copies_must_match(self):
        items = every_type()
        nclex.write_bank(items, [])
        nclex.write_json('site/data/' + nclex.ITEMS, {'items': items[:3]})
        self.assertTrue(any('copies differ' in e for e in nclex.validate_all()[0]))

    def test_stray_json_in_incoming(self):
        write('incoming/notes.json', {})
        self.assertTrue(any('only JSON files in incoming' in e for e in nclex.validate_all()[0]))


class Status(Tmp):
    def test_check_publish_reopen(self):
        c, citems = case('RN', 1)
        items = every_type() + citems
        items[0]['guideline_flags'] = ['AHA2025']
        citems[2]['guideline_flags'] = ['SSC2026']
        nclex.write_bank(items, [c])
        self.assertEqual(nclex.main(['publish', '--by', 'Trevor']), 0)  # nothing fact-checked: nothing changes
        self.assertTrue(all(it['status'] == 'draft' for it in nclex.read_bank()[0]))
        nclex.main(['mark-checked', 'bank', '--by', 'Muse', '--date', '2026-12-20', '--ids', 'RN-0001', 'RN-0002',
                    'RN-CS-001', 'RN-CS-001-1'])
        self.assertEqual(nclex.main(['publish', '--by', 'Trevor']), 0)
        items, cases = nclex.read_bank()
        st = {it['item_id']: it['status'] for it in items}
        self.assertEqual((st['RN-0001'], st['RN-0002'], st['RN-0003'], st['RN-CS-001-1']),
                         ('published', 'published', 'draft', 'published'))
        self.assertEqual(cases[0]['status'], 'fact_checked')  # held back: five of its items are drafts
        nclex.main(['mark-checked', 'bank', '--by', 'Muse', '--date', '2026-12-21'])
        nclex.main(['publish', '--by', 'Trevor'])
        items, cases = nclex.read_bank()
        self.assertTrue(all(o['status'] == 'published' for o in items + cases))
        self.assertEqual(nclex.read_bank('site/data'), (items, cases))
        nclex.main(['reopen', 'SSC2026'])
        items, cases = nclex.read_bank()
        st = {it['item_id']: it['status'] for it in items}
        self.assertEqual((st['RN-CS-001-3'], st['RN-0001'], cases[0]['status']), ('draft', 'published', 'draft'))
        self.assertEqual(ngn.check_bank(items, cases)[0], [])

    def test_mark_checked_incoming_file(self):
        write('incoming/NCLEX_RN_1.json', {'items': every_type()})
        nclex.main(['mark-checked', 'incoming/NCLEX_RN_1.json', '--by', 'Muse', '--date', '2026-12-20'])
        data = json.loads(Path('incoming/NCLEX_RN_1.json').read_text())
        self.assertTrue(all(it['status'] == 'fact_checked' and it['checked_by'] == 'Muse' for it in data['items']))
        self.assertEqual(nclex.validate_file('incoming/NCLEX_RN_1.json')[0], [])


class Scoring(Tmp):
    """The JS scoring library (#1564) agrees with the schema: a perfect response to every fixture scores the
    item's max_points, and an empty one scores 0."""
    JS = r"""
const S = require(process.argv[1]);
const items = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));
const perfect = it => {
  const k = it.key;
  if (it.item_type === 'bowtie') return {condition: k.condition, actions: k.actions, parameters: k.parameters};
  if (it.item_type === 'ordered_response') return k.sequence;
  if (it.item_type === 'calc_fib') return String(k.answer);
  return k.correct;
};
console.log(JSON.stringify(items.map(it => [it.item_id, S.score(it, perfect(it)).points, S.maxPoints(it),
                                            S.score(it, null).points, S.ready(it, perfect(it)).ok])));
"""

    def test_perfect_scores_match_max_points(self):
        import shutil
        import subprocess
        if not shutil.which('node'):
            self.skipTest('node is not installed')
        c, citems = case()
        items = every_type() + ngn_items_for() + citems + every_type('PN', 101)
        self.assertEqual(self.errs(items, [c]), [])
        write('items.json', items)
        out = subprocess.run(['node', '-e', self.JS, str(ROOT / 'site' / 'src' / 'ngn-score.js'), 'items.json'],
                             capture_output=True, text=True, check=True).stdout
        got = {iid: (p, mx, empty, ready) for iid, p, mx, empty, ready in json.loads(out)}
        for it in items:
            self.assertEqual(got[it['item_id']], (it['max_points'], it['max_points'], 0, True), it['item_type'])


class Registry(Tmp):
    def load(self, data_dir='site/data', edit=None):
        """The real registry cut down to the two NCLEX exams (the others need their own banks and images)."""
        content = Path('content')
        content.mkdir(exist_ok=True)
        reg = json.loads((ROOT / 'site' / 'content' / 'fields.json').read_text())
        reg['exams'] = [x for x in reg['exams'] if x.get('engine') == 'ngn']
        reg['families'] = []
        for x in reg['exams']:  # fixtures start hidden; both exams are live in production since #1605/#1606
            x['live'] = False
        if edit:
            edit(reg)
        (content / 'fields.json').write_text(json.dumps(reg))
        return fields.load(str(content), data_dir, CRED)

    def test_hidden_exams_load_only_published(self):
        c, citems = case('RN', 1)
        items = every_type() + every_type('PN') + citems
        for it in items[:3] + citems:
            it.update(status='published', checked_by='Muse', checked_date='2026-12-20')
        c.update(status='published', checked_by='Muse', checked_date='2026-12-20')
        nclex.write_bank(items, [c])
        fl, ex = self.load()
        by = {x['slug']: x for x in ex}
        rn, pnx = by['nclex-rn'], by['nclex-pn']
        self.assertFalse(rn['live'] or pnx['live'])
        self.assertEqual((rn['qs'], rn['states']), ([], {}))
        self.assertEqual(sorted(i['item_id'] for i in rn['ngn']['items']),
                         ['RN-0001', 'RN-0002', 'RN-0003'] + [f'RN-CS-001-{s}' for s in range(1, 7)])
        self.assertEqual([c['case_id'] for c in rn['ngn']['cases']], ['RN-CS-001'])
        self.assertEqual(pnx['ngn'], {'items': [], 'cases': []})
        hc = next(f for f in fl if f['slug'] == 'healthcare')
        self.assertIn('nclex-rn', [x['slug'] for x in hc['exams']])
        self.assertEqual(sum(s['count'] for s in rn['functions'].values()), 52)

    def test_live_needs_a_full_form(self):
        # Launch gate (#1604/#1605): live only once the published bank fills the 85-item form.
        mc, pub = every_type()[0], dict(status='published', checked_by='Muse', checked_date='2026-12-20')
        counts = {'MOC': 9, 'SIPC': 7, 'HPM': 5, 'PSY': 5, 'BCC': 5, 'PPT': 8, 'RRP': 6, 'PA': 7 + 15}
        items, cases, n = [], [], 1
        for code, k in counts.items():
            for _ in range(k):
                items.append(dict(copy.deepcopy(mc), item_id=f'RN-{n:04d}', client_need=code,
                                  stem=f'{mc["stem"]} ({n})', **pub))
                n += 1
        for i in range(1, 4):
            c, citems = case('RN', i)
            for it in citems: it.update(pub)
            c.update(pub)
            cases.append(c)
            items += citems
        live = lambda r: next(x for x in r['exams'] if x['slug'] == 'nclex-rn').update(live=True)
        nclex.write_bank(items, cases)
        _, ex = self.load(edit=live)
        rn = next(x for x in ex if x['slug'] == 'nclex-rn')
        self.assertTrue(rn['live'])
        self.assertEqual(len(rn['ngn']['cases']), 3)
        nclex.write_bank([it for it in items if it['item_id'] != 'RN-0001'], cases)  # one Management of Care short
        with self.assertRaises(fields.RegistryError) as cm:
            self.load(edit=live)
        self.assertIn('short: MOC 8 of 9', str(cm.exception))
        nclex.write_bank(items, cases[:2] + [dict(cases[2], status='draft', checked_by='', checked_date='')])
        with self.assertRaises(fields.RegistryError) as cm:
            self.load(edit=live)
        self.assertIn('2 case studies', str(cm.exception))

    def test_registry_refuses_bad_setup(self):

        def ex(reg, slug):
            return next(x for x in reg['exams'] if x['slug'] == slug)
        for edit, needle in ((lambda r: ex(r, 'nclex-rn').update(live=True), 'cannot go live'),
                             (lambda r: ex(r, 'nclex-pn')['sections'].pop('CC'), 'client needs in order'),
                             (lambda r: ex(r, 'nclex-rn')['facts'].update(pretest=10), 'must equal facts.questions'),
                             (lambda r: ex(r, 'nclex-rn').update(engine='cat'), 'engine must be'),
                             (lambda r: ex(r, 'nclex-pn').update(prefix='RN'), 'share a prefix')):
            with self.assertRaises(fields.RegistryError) as cm:
                self.load(edit=edit)
            self.assertIn(needle, str(cm.exception))
        bad = every_type()
        bad[0]['max_points'] = 9
        nclex.write_bank(bad, [])
        with self.assertRaises(fields.RegistryError) as cm:
            self.load()
        self.assertIn('max_points', str(cm.exception))

    def test_real_banks_pass(self):
        os.chdir(ROOT)
        errs, _, _ = nclex.validate_all()
        self.assertEqual([e for e in errs if 'NCLEX bank' in e or 'copies differ' in e], [])


if __name__ == '__main__':
    unittest.main()
