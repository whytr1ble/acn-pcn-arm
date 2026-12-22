import unittest, tempfile, json
from pathlib import Path
from service import Service
from domain import evaluate, PASS, FAIL, UNKNOWN

class Explanation(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'db'
        self.s=Service(self.path)
        self.addCleanup(self.s.close)
        self.s.login('expert','Expert2026')

    def test_examples(self):
        for plane,mass,status,ids,part in [
            (1,'140000',PASS,'12345','34,8 ≤ PCN 59'),
            (3,'800000',FAIL,'12345','59,3 > PCN 59'),
            (1,'139999',UNKNOWN,'125','Нет такой табличной массы')]:
            r=self.s.preview(1,plane,mass,'lb')
            self.assertEqual(r['status'],status)
            self.assertEqual(''.join(x[1] for x in r['trace']),ids)
            self.assertIn(part,' '.join(r['trace']))
            self.assertIn(status,r['trace'][-1])
            self.s.save()
        self.assertEqual(len(self.s.history()),3)

    def test_missing_and_unlimited(self):
        row=dict(self.s.catalog('acn_rows')[1],pressure=None)
        for cat,status in [('X',UNKNOWN),('W',PASS)]:
            r=evaluate(f'59/F/B/{cat}/U',1,'140000','lb',[row])
            self.assertEqual(r['status'],status)
            self.assertTrue(r['trace'][-2].startswith('R4'))

    def test_source_and_input(self):
        row=dict(self.s.catalog('acn_rows')[1],url='')
        for code,step in [('bad','R1'),('59/F/B/X/U','R2')]:
            r=evaluate(code,1,'140000','lb',[row])
            self.assertEqual(r['status'],UNKNOWN)
            self.assertTrue(r['trace'][-2].startswith(step))

    def test_snapshot(self):
        r=self.s.preview(1,1,'140000','lb')
        expected=list(r['trace'])
        r['trace'].clear()
        self.s.save()
        self.s.put('sections',dict(r['section'],pcn='10/R/A/Y/U'),1)
        self.s.close()
        db=Service(self.path)
        self.addCleanup(db.close)
        db.login('viewer','Viewer2026')
        self.assertEqual(db.history()[0]['trace'],expected)
