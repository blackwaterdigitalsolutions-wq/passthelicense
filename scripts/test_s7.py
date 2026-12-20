"""Series 7 setup gates; synthetic questions never enter production banks."""
import csv
import json
import os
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
from test_securities import ROOT, rows, write_csv
sys.path.insert(0, str(ROOT / 'site'))
import securities

SECTIONS = [('F1', 9), ('F2', 11), ('F3', 91), ('F4', 14)]


class Series7(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)
        self.path = Path('incoming/S7_Batch_1.csv')

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def sample(self):
        return rows('S7', 'Series 7', SECTIONS)

    def validate(self, sample):
        write_csv(self.path, sample, reviewed=True)
        validator.errors = []
        validator.validate(str(self.path))
        return validator.errors

    def test_pipeline_and_sources(self):
        self.assertEqual(self.validate(self.sample()), [])
        ok, info = merge_wave.merge_one(str(self.path))
        self.assertTrue(ok, info)
        self.assertEqual(Path('question-bank/S7_Bank.csv').read_bytes(), Path('site/data/S7_Bank.csv').read_bytes())
        self.assertTrue(Path('question-bank/waves-archive/S7_Batch_1.csv').exists())
        with Path('question-bank/S7_Bank.csv').open() as fh:
            self.assertEqual(list(csv.DictReader(fh)), self.sample())
        self.assertEqual(validator.load_bank('S7', 'general')[1], {'S7': 125})
        self.assertFalse(Path('question-bank/LH_General_Bank.csv').exists())
        self.assertTrue(self.validate(self.sample()))

    def test_invalid_fields_and_unknown_prefix_fail_closed(self):
        for col, value in [('Section', '1'), ('Section', 'F5'), ('ID', 'S6-001'),
                           ('Line', 'SIE'), ('Batch', '2'), ('Source', ''),
                           ('Source URL', 'http://bad'), ('Reviewed', 'yes')]:
            with self.subTest(col=col):
                sample = self.sample(); sample[0][col] = value
                self.assertTrue(self.validate(sample))
        self.validate(self.sample())
        unknown = Path('incoming/S77_Batch_1.csv')
        self.path.rename(unknown)
        ok, errors = merge_wave.merge_one(str(unknown))
        self.assertFalse(ok)
        self.assertIn('Unknown question file prefix', str(errors))
        self.assertFalse(Path('question-bank').exists())
        self.assertTrue(unknown.exists())
        self.assertEqual(banks.exam_for_file('Wave_30_WV.csv'), 'LH')
        self.assertEqual(banks.exam_for_file('PC_General_1.csv'), 'PC')

    def test_numeric_batch_order(self):
        paths = ['incoming/S7_Batch_10.csv', 'incoming/S7_Batch_2.csv', 'incoming/S7_Batch_1.csv']
        self.assertEqual(sorted(paths, key=cards.file_order), [paths[2], paths[1], paths[0]])

    def test_strict_tags_and_reuse(self):
        sample = {'ID':'FC-SEC-001','Exams':'S6=F3; SIE=2; S7=F3','Term':'Fixture term',
                  'Definition':'A temporary definition.','Also Known As':'Alias','Related':'',
                  'Source':'Official fixture','Source URL':'https://www.finra.org','Source Type':'Official guidance'}
        for p in banks.card_bank_paths('SEC', 'general'):
            path=Path(p);path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=banks.CARD_SEC_HEADERS);w.writeheader();w.writerow(sample)
        qb,data=map(Path,banks.card_bank_paths('SEC','general')); before=qb.read_bytes()
        retag_cards.retag(['FC-SEC-001'],'S7','F4')
        self.assertEqual(qb.read_bytes(),before)
        retag_cards.retag(['FC-SEC-001'],'S7','F4',write=True)
        self.assertEqual(qb.read_bytes(),data.read_bytes())
        with qb.open() as fh: changed=next(csv.DictReader(fh))
        self.assertEqual(changed.pop('Exams'),'S6=F3; SIE=2; S7=F4')
        self.assertEqual(changed,{k:v for k,v in sample.items() if k!='Exams'})
        for section in ['1','F5']:
            with self.assertRaises(ValueError):retag_cards.retag(['FC-SEC-001'],'S7',section,write=True)
        path=Path('incoming/FC_SEC_11.csv');path.parent.mkdir(parents=True)
        for section in ['1','F5','F1','F2','F3','F4']:
            sample['ID']='FC-SEC-002';sample['Term']='Different fixture';sample['Also Known As']='';sample['Exams']='S7='+section
            with path.open('w',newline='') as fh:
                w=csv.DictWriter(fh,fieldnames=banks.CARD_SEC_HEADERS);w.writeheader();w.writerow(sample)
            cards.reset_validation();cards.validate(str(path))
            self.assertEqual(not cards.errors,section in dict(SECTIONS),cards.errors)

    def test_hidden_build_and_coupled_card_gate(self):
        target=Path('fixture')
        shutil.copytree(ROOT/'site',target/'site',ignore=shutil.ignore_patterns('dist','__pycache__'))
        config=target/'site/content/exams.json'; data=json.loads(config.read_text())
        definition=next(d for d in data['securities_defs'] if d['prefix']=='S7')
        # Production flags must stay coupled (launch #654); force the hidden state here to exercise the rollback path.
        self.assertEqual(definition['live'],definition['flashcards_live'])
        definition['live']=definition['flashcards_live']=False
        write_csv(target/'site/data/S7_Bank.csv',self.sample())
        sample=self.sample();sample[-1]['Source Type']='Secondary - fixture'
        write_csv(Path('S7_Bank.csv'),sample)
        self.assertEqual(len(securities.load_bank('.',definition)),124)
        for practice, flashcards in [(False,False),(False,True),(True,False)]:
            definition['live'],definition['flashcards_live']=practice,flashcards
            config.write_text(json.dumps(data))
            subprocess.run([sys.executable,str(target/'site/build.py')],check=True,stdout=subprocess.DEVNULL)
            dist=target/'site/dist'
            self.assertFalse((dist/'series-7-practice-test.html').exists())
            self.assertFalse((dist/'assets/q-series-7.js').exists())
            self.assertFalse(list((dist/'topics').glob('series-7-*')))
            for filename in ['sitemap-all.xml','assets/q-resume-index.js','index.html','exams.html','topics.html','progress.html','flashcards/index.html']:
                html=(dist/filename).read_text()
                self.assertNotIn('series-7-practice-test',html)
                self.assertNotIn('href="/flashcards/series-7"',html)
            glossary=(dist/'glossary/securities.html').read_text()
            self.assertNotIn('&quot;t&quot;:&quot;S7&quot;',glossary)
            self.assertFalse((dist/'flashcards/series-7.html').exists())
            self.assertFalse((dist/'assets/q-fc-series-7.js').exists())
            for slug in ['sie','series-6']:
                self.assertTrue((dist/(slug+'-practice-test.html')).exists())

    def assert_bank_contract(self, root):
        qb=root/'question-bank/S7_Bank.csv'; data=root/'site/data/S7_Bank.csv'
        self.assertEqual(qb.read_bytes(),data.read_bytes())
        with qb.open() as fh:
            r=csv.DictReader(fh)
            self.assertEqual(r.fieldnames,banks.SECURITIES_HEADERS)
            sample=list(r)
        definition=next(d for d in json.loads((ROOT/'site/content/exams.json').read_text())['securities_defs'] if d['prefix']=='S7')
        loaded=securities.load_bank(root/'site/data',definition)
        self.assertEqual([q['id'] for q in loaded],
                         [q['ID'] for q in sample if not q['Source Type'].startswith('Secondary')])

    def test_production_mirrors_schema_and_existing_tags(self):
        # Canonical banks may be empty at setup or populated after a reviewed import.
        self.assert_bank_contract(ROOT)
        with (ROOT/'question-bank/SEC_Cards.csv').open() as fh:
            for row in csv.DictReader(fh):
                for exam,section in cards.parse_exams(row['Exams']):
                    if exam=='S7':self.assertIn(section,dict(SECTIONS),row['ID'])

    def test_bank_contract_before_and_after_import(self):
        root=Path.cwd()
        for path in [root/'question-bank/S7_Bank.csv',root/'site/data/S7_Bank.csv']:
            write_csv(path,[])
        self.assert_bank_contract(root)
        sample=self.sample()
        sample[-1]['Source Type']='Secondary - fixture gap'
        write_csv(self.path,sample,reviewed=True)
        ok,info=merge_wave.merge_one(str(self.path))
        self.assertTrue(ok,info)
        self.assert_bank_contract(root)
        # Validation still rejects malformed processed content.
        sample[0]['Section']='F5'
        for path in [root/'question-bank/S7_Bank.csv',root/'site/data/S7_Bank.csv']:
            write_csv(path,sample)
        with self.assertRaises(ValueError):self.assert_bank_contract(root)


if __name__=='__main__':unittest.main()
