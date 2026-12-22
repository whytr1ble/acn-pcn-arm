"""Синтетические граничные условия и проверки на временной базе."""
import unittest
import tempfile
from pathlib import Path
from domain import evaluate, PASS, FAIL, UNKNOWN
from service import Service

class Rules(unittest.TestCase):
    def result_for(self, code="59/F/B/X/U", **changes):
        row = dict(aircraft_id=1,mass="140000",mass_unit="lb",surface="F",
                   base="B",acn="59",pressure="1.75",pressure_unit="МПа",
                   url="https://example.org",note="Синтетический тест")
        row.update(changes)
        return evaluate(code,1,"140000","lb",[row])

    def test_equal_both(self):
        r=self.result_for()
        self.assertEqual((r["delta"],r["status"],r["pressure_ok"]),("0",PASS,True))

    def test_below(self):
        self.assertEqual(self.result_for(acn="58.99")["status"],PASS)

    def test_above(self):
        self.assertEqual(self.result_for(acn="59.01")["status"],FAIL)

    def test_pressure_rounding(self):
        self.assertEqual(self.result_for(pressure="1.750001")["status"],FAIL)

    def test_limits_kpa(self):
        for letter,n in [('X',1750),('Y',1250),('Z',500)]:
            for add,state in [(0,PASS),(1,FAIL)]:
                with self.subTest(category=letter,add=add):
                    r=self.result_for(f'59/F/B/{letter}/T',pressure=str(n+add),pressure_unit='кПа')
                    self.assertEqual(r["status"],state)

    def test_missing_pressure(self):
        self.assertEqual(self.result_for(pressure=None)["status"],UNKNOWN)
        self.assertEqual(self.result_for("59/F/B/W/T",pressure=None)["status"],PASS)

    def test_unavailable(self):
        for key,value in [('surface','R'),('base','A'),('mass','139999'),('aircraft_id',2),
                          ('url',''),('acn',''),('note',''),('pressure_unit','bar')]:
            with self.subTest(key=key):
                r=self.result_for(**{key:value})
                self.assertEqual(r["status"],UNKNOWN)
                self.assertTrue(r['reason'])

    def test_invalid_code(self):
        for s in ('','0/F/B/X/T','59/F/B/X','59/S/A/X/T','59/F/B/X/K','59/F/B/Х/U'):
            self.assertEqual(self.result_for(s)["status"],UNKNOWN)

class Database(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=Path(t.name)/'db'
        self.s=Service(self.path)
        self.addCleanup(self.s.close)

    def test_admin_role_change(self):
        self.s.login('admin','Admin2026')
        self.s.set_user('trial','viewer',1,'Test_2026')
        key=next(u['id'] for u in self.s.users() if u['login']=='trial')
        self.s.set_user('trial','expert',1,key=key)
        self.assertEqual(self.s.login('trial','Test_2026')['role'],'expert')
        self.s.login('admin','Admin2026')
        self.s.set_user('trial','viewer',0,key=key)
        with self.assertRaises(ValueError):
            self.s.login('trial','Test_2026')

    def test_viewer(self):
        self.s.login('viewer','Viewer2026')
        self.assertEqual(self.s.history(),[])
        with self.assertRaises(PermissionError):
            self.s.put('sections',{})
        with self.assertRaises(PermissionError):
            self.s.save()

    def test_history(self):
        self.s.login('expert','Expert2026')
        r=self.s.preview(1,1,'140000','lb')
        self.assertEqual(r['delta'],'24.2')
        r['delta']='100'
        self.s.save()
        self.s.put('sections',dict(r['section'],pcn='60/R/C/Y/T'),1)
        self.s.close()
        other=Service(self.path)
        self.addCleanup(other.close)
        other.login('viewer','Viewer2026')
        old=other.history()[0]
        self.assertEqual((old['delta'],old['section']['pcn']),('24.2','59/F/B/X/U'))

    def test_duplicate_units(self):
        self.s.login('expert','Expert2026')
        row=self.s.catalog('acn_rows')[1]
        with self.assertRaises(ValueError):
            self.s.put('acn_rows',dict(row,mass='63502.9318',mass_unit='кг'))

if __name__=='__main__':
    unittest.main()
