"""SIE registry, incoming pipeline, hidden build and safe tag reuse regressions."""
import csv
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import banks
import cards
import merge_wave
import retag_cards
import validate_wave as validator
from test_securities import ROOT, disable_cheat_sheets, rows, write_csv
sys.path.insert(0, str(ROOT / 'site'))
import securities

SECTIONS = [('1', 12), ('2', 33), ('3', 23), ('4', 7)]


class SIE(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.path = Path('incoming/SIE_Batch_1.csv')

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def sample(self):
        return rows('SIE', 'SIE', SECTIONS)

    def validate(self, sample):
        write_csv(self.path, sample, reviewed=True)
        validator.errors = []
        validator.validate(str(self.path))
        return validator.errors

    def test_merge_and_sources(self):
        self.assertEqual(self.validate(self.sample()), [])
        ok, info = merge_wave.merge_one(str(self.path))
        self.assertTrue(ok, info)
        self.assertEqual(Path('question-bank/SIE_Bank.csv').read_bytes(), Path('site/data/SIE_Bank.csv').read_bytes())
        self.assertTrue(Path('question-bank/waves-archive/SIE_Batch_1.csv').exists())
        with Path('question-bank/SIE_Bank.csv').open() as fh:
            self.assertEqual(list(csv.DictReader(fh)),self.sample())
        self.assertEqual(validator.load_bank('SIE', 'general')[1], {'SIE': 75})
        self.assertFalse(Path('question-bank/LH_General_Bank.csv').exists())
        self.assertTrue(self.validate(self.sample()))  # duplicate IDs cannot be reimported

    def test_rejects_wrong_section_id_line_batch_source(self):
        for column, value in [('Section', 'F1'), ('Section', '5'), ('ID', 'S6-001'),
                              ('Line', 'Series 6'), ('Batch', '2'), ('Source', ''), ('Source URL', 'http://bad'), ('Reviewed', 'yes')]:
            sample = self.sample()
            sample[0][column] = value
            self.assertTrue(self.validate(sample), (column, value))

    def test_secondary_hidden_and_strict_card_sections(self):
        sample = self.sample()
        sample[0]['Source Type'] = 'Secondary - not verified'
        self.assertEqual(self.validate(sample), [])
        definition = next(d for d in json.loads((ROOT/'site/content/exams.json').read_text())['securities_defs'] if d['prefix']=='SIE')
        write_csv(Path('SIE_Bank.csv'), sample)
        self.assertEqual(len(securities.load_bank('.', definition)), 74)
        self.assertEqual(banks.EXAMS['SIE']['sections'], ('1','2','3','4'))
        # #584: practice, flashcards and glossary launch and roll back together, so the two flags must always match
        self.assertEqual(bool(definition['live']), bool(definition['flashcards_live']))

    def test_retag_preview_preserves_other_fields_and_mirrors(self):
        sample = {'ID':'FC-SEC-001','Exams':'S6=F3; S7=F3','Term':'Fixture term','Definition':'A temporary definition.',
                  'Also Known As':'Alias','Related':'','Source':'Official fixture','Source URL':'https://www.finra.org','Source Type':'Official guidance'}
        for p in banks.card_bank_paths('SEC','general'):
            path=Path(p);path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=banks.CARD_SEC_HEADERS);w.writeheader();w.writerow(sample)
        qb,data=map(Path,banks.card_bank_paths('SEC','general'));before=qb.read_bytes()
        self.assertEqual(len(retag_cards.retag(['FC-SEC-001'],'SIE','2')),1)
        self.assertEqual(qb.read_bytes(),before)
        retag_cards.retag(['FC-SEC-001'],'SIE','2',write=True)
        self.assertEqual(qb.read_bytes(),data.read_bytes())
        with qb.open() as fh:
            changed=next(csv.DictReader(fh))
        self.assertEqual(changed.pop('Exams'),'S6=F3; S7=F3; SIE=2')
        self.assertEqual(changed,{k:v for k,v in sample.items() if k!='Exams'})
        self.assertEqual(retag_cards.retag(['FC-SEC-001'],'SIE','2',write=True),[])
        retag_cards.retag(['FC-SEC-001'],'SIE','1',write=True)
        stable=qb.read_bytes()
        for ids,section in [(['FC-SEC-999'],'1'),(['FC-SEC-001'],'F1')]:
            with self.assertRaises(ValueError):retag_cards.retag(ids,'SIE',section,write=True)
            self.assertEqual(qb.read_bytes(),stable)
        data.write_text('mismatch')
        with self.assertRaises(ValueError):retag_cards.retag(['FC-SEC-001'],'SIE','2',write=True)
        self.assertEqual(qb.read_bytes(),stable)

    def test_card_section_validation(self):
        path=Path('incoming/FC_SEC_6.csv');path.parent.mkdir(parents=True)
        row=['FC-SEC-001','SIE=F1','Fixture term','A temporary definition.','','',
             'Official fixture','https://www.finra.org','Official guidance']
        for tag, valid in [('SIE=F1',False),('SIE=5',False),('SIE=2',True)]:
            row[1]=tag
            with path.open('w',newline='') as fh:
                w=csv.writer(fh);w.writerow(banks.CARD_SEC_HEADERS);w.writerow(row)
            cards.reset_validation();cards.validate(str(path))
            self.assertEqual(not cards.errors,valid,cards.errors)

    def _fixture_with_flags(self, name, value):
        target=Path(name)
        shutil.copytree(ROOT/'site',target/'site',ignore=shutil.ignore_patterns('dist','__pycache__'))
        disable_cheat_sheets(target)
        config=target/'site/content/exams.json'
        data=json.loads(config.read_text())
        for d in data['securities_defs']:
            if d['prefix']=='SIE': d['live']=value; d['flashcards_live']=value
        config.write_text(json.dumps(data, indent=1))
        write_csv(target/'site/data/SIE_Bank.csv',self.sample())
        return target

    def test_hidden_setup_build_has_no_public_sie_quiz(self):
        # Pre-launch state and the #584 rollback path: both flags off hides every public SIE surface.
        target=self._fixture_with_flags('fixture', False)
        subprocess.run([sys.executable,str(target/'site/build.py')],check=True,stdout=subprocess.DEVNULL)
        dist=target/'site/dist'
        self.assertFalse((dist/'sie-practice-test.html').exists())
        self.assertFalse((dist/'assets/q-sie.js').exists())
        self.assertNotIn('sie-practice-test',(dist/'sitemap-all.xml').read_text())
        self.assertNotIn('"sie"',(dist/'assets/q-resume-index.js').read_text())
        gl=(dist/'glossary/securities.html').read_text()  # no SIE tag or filter; a live card's text may still name the SIE (#1220)
        self.assertNotIn('<span>SIE</span>',gl)
        self.assertIsNone(re.search(r'data-exams="[^"]*\bSIE\b',gl))
        preview=dist/'flashcards/sie.html'
        self.assertIn('noindex',preview.read_text())
        self.assertNotIn('/flashcards/sie<',(dist/'sitemap-all.xml').read_text())

    def test_live_flags_publish_sie_practice_cards_and_glossary(self):
        # #584 launch state: both flags on publishes the hub, sitemap entries, the glossary filter and an indexable deck.
        target=self._fixture_with_flags('live', True)
        subprocess.run([sys.executable,str(target/'site/build.py')],check=True,stdout=subprocess.DEVNULL)
        dist=target/'site/dist'
        hub=(dist/'sie-practice-test.html').read_text()
        self.assertNotIn('noindex',hub)
        sitemap=(dist/'sitemap-all.xml').read_text()
        self.assertIn('sie-practice-test',sitemap)
        self.assertIn('/flashcards/sie',sitemap)
        self.assertNotIn('noindex',(dist/'flashcards/sie.html').read_text())
        self.assertIn('SIE',(dist/'glossary/securities.html').read_text())

    def test_section_pages_and_verified_row_threshold(self):
        target = Path('sections')
        shutil.copytree(ROOT/'site', target/'site', ignore=shutil.ignore_patterns('dist','__pycache__'))
        disable_cheat_sheets(target)
        config = target/'site/content/exams.json'
        data = json.loads(config.read_text())
        sie = next(d for d in data['securities_defs'] if d['prefix'] == 'SIE')
        sie['live'] = True
        config.write_text(json.dumps(data))
        sample = self.sample()
        write_csv(target/'site/data/SIE_Bank.csv', sample)
        def build():
            subprocess.run([sys.executable, str(target/'site/build.py')], check=True, stdout=subprocess.DEVNULL)
            return target/'site/dist'
        dist = build()
        routes = {}
        for key, count in SECTIONS:
            name = sie['functions'][key]['name']
            route = 'topics/sie-' + re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') + '.html'
            routes[key] = route
            html = (dist/route).read_text()
            self.assertIn(f'<h1>SIE section {key}: {name}</h1>', html)
            self.assertIn(f'data-sec="{key}"', html)
            self.assertIn(f'This section is {count} of the 75', html)
            self.assertIn(sie['functions'][key]['blurb'], html)
            self.assertIn('<noscript>', html)
            self.assertEqual(html.count('FINRA fixture citation'), count)
            questions = re.findall(r'Test fixture (\d+)\?', html)
            self.assertEqual(set(questions), {str(int(q['ID'][4:])) for q in sample if q['Section'] == key})
            self.assertIn(route[:-5], (dist/'sie-practice-test.html').read_text())
            self.assertIn(route[:-5], (dist/'topics.html').read_text())
            self.assertIn(route[:-5], (dist/'sitemap-all.xml').read_text())
            self.assertIn(route, (dist/'assets/q-resume-index.js').read_text())
        # One unverified row makes section 4 thin; no empty route or dangling links.
        sample[-1]['Source Type'] = 'Secondary - fixture gap'
        write_csv(target/'site/data/SIE_Bank.csv', sample)
        dist = build()
        self.assertFalse((dist/routes['4']).exists())
        for filename in ['sie-practice-test.html','topics.html','sitemap-all.xml','assets/q-resume-index.js',routes['3']]:
            self.assertNotIn(routes['4'][:-5], (dist/filename).read_text())
        self.assertIn(routes['1'][:-5], (dist/routes['3']).read_text())
        # Hidden launch state removes every SIE question route even with enough content.
        sie['live'] = False
        config.write_text(json.dumps(data))
        dist = build()
        for route in routes.values():
            self.assertFalse((dist/route).exists())

    def test_discovery_cards_glossary_and_resume_launch_matrix(self):
        target = Path('wiring')
        shutil.copytree(ROOT/'site', target/'site', ignore=shutil.ignore_patterns('dist','__pycache__'))
        disable_cheat_sheets(target)
        config = target/'site/content/exams.json'
        data = json.loads(config.read_text())
        sie = next(d for d in data['securities_defs'] if d['prefix'] == 'SIE')
        s6 = next(d for d in data['securities_defs'] if d['prefix'] == 'S6')
        write_csv(target/'site/data/SIE_Bank.csv', self.sample())
        write_csv(target/'site/data/S6_Bank.csv', rows())
        # Shared and SIE-only cards keep their stable global IDs; section keys are numeric.
        with (target/'site/data/SEC_Cards.csv').open('w', newline='') as fh:
            writer = csv.DictWriter(fh, fieldnames=banks.CARD_SEC_HEADERS)
            writer.writeheader()
            for n in range(1, 5):
                writer.writerow({'ID': f'FC-SEC-{n:03d}', 'Exams': f'SIE={n}' + ('; S6=F1' if n == 1 else ''),
                                 'Term': f'Wiring term {n}', 'Definition': f'Synthetic definition {n}.',
                                 'Also Known As': f'Wiring alias {n}', 'Related': '',
                                 'Source': 'FINRA fixture', 'Source URL': 'https://www.finra.org',
                                 'Source Type': 'Official guidance'})
        for practice, cards_live, other_live in [(False,False,True),(False,True,True),
                                                (True,False,True),(True,True,True),(True,True,False)]:
            with self.subTest(practice=practice, cards=cards_live, other=other_live):
                sie['live'], sie['flashcards_live'] = practice, cards_live
                s6['live'] = s6['flashcards_live'] = other_live
                config.write_text(json.dumps(data))
                subprocess.run([sys.executable, str(target/'site/build.py')], check=True, stdout=subprocess.DEVNULL)
                dist = target/'site/dist'
                published = practice and cards_live
                sitemap = (dist/'sitemap-all.xml').read_text()
                for filename in ['index.html','exams.html','topics.html','progress.html','flashcards/index.html']:
                    html = (dist/filename).read_text()
                    if not practice:
                        self.assertNotIn('href="/sie-practice-test"', html)
                    if not published:
                        self.assertNotIn('href="/flashcards/sie"', html)
                        self.assertNotIn('data-fc-deck="sie"', html)
                self.assertEqual('/sie-practice-test<' in sitemap, practice)
                self.assertEqual('/flashcards/sie<' in sitemap, published)
                self.assertEqual('noindex' in (dist/'flashcards/sie.html').read_text(), not published)
                glossary = (dist/'glossary/securities.html').read_text()
                self.assertEqual('&quot;t&quot;:&quot;SIE&quot;' in glossary, published)
                if not published:
                    self.assertNotIn('Wiring term 2', glossary)
                else:
                    self.assertIn('Wiring term 2', glossary)
                    self.assertIn('/flashcards/sie#card=FC-SEC-002', glossary)
                if other_live:
                    self.assertIn('Wiring term 1', glossary)
                    preferred = 'sie' if published else 'series-6'
                    self.assertIn('/flashcards/' + preferred + '#card=FC-SEC-001', glossary)
                    self.assertIn('FC-SEC-001', (dist/'assets/q-fc-series-6.js').read_text())
                index = (dist/'assets/q-resume-index.js').read_text()
                payload = json.loads(index.split('=', 1)[1].rstrip(';\n'))
                self.assertEqual('SIE-001' in payload['ids'], practice)
                self.assertIn('L-001', payload['ids'])
                self.assertEqual('S6-001' in payload['ids'], other_live)
                if practice:
                    for filename in ['sie-practice-test.html'] + [p.relative_to(dist).as_posix() for p in (dist/'topics').glob('sie-*.html')]:
                        html = (dist/filename).read_text()
                        self.assertEqual('window.PTL_TERMS_CFG=' in html, published)
                        self.assertEqual('Securities glossary</a>' in html, published)
                        if filename.startswith('topics/') and published:
                            section = re.search(r'data-sec="(\d)"', html).group(1)
                            self.assertIn('/flashcards/sie#topic=' + section, html)
                subprocess.run([sys.executable, str(ROOT/'scripts/check_links.py'), str(dist)],
                               check=True, stdout=subprocess.DEVNULL)


if __name__ == '__main__':
    unittest.main()
