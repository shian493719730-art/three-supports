"""Standard-library tests. No external data, network, GUI or MuJoCo required."""
import contextlib
import io
import math
from pathlib import Path
import tempfile
import unittest

from intervals import allowed, intervals
from policy import HOLD, RULES, choose, level, validate
from run import FAULTS, KEYS, load, observe, run


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sensors = load('sensors')
        cls.row = cls.sensors[KEYS[0]]

    def test_complete_paired_panel(self):
        self.assertEqual(set(self.sensors),set(KEYS))
        self.assertEqual(len(KEYS),384)
        self.assertEqual(len({k.split('/')[0] for k in KEYS}),96)
        with contextlib.redirect_stdout(io.StringIO()):
            result = run()
        for scale in ('1','2'):
            group = (scale,'three')
            self.assertEqual([result[group,m] for m in RULES],[175,175,168,176])
            self.assertEqual((result[group,'rescued'],result[group,'lost']),(70,62))
            self.assertEqual(result[(scale,'base'),'relative'],384)

    def test_reversals_and_privacy(self):
        low,high,left,right=(observe(self.row,f) for f in FAULTS)
        self.assertEqual(set(vars(low)),{'before','travel','raw','angles','z','position'})
        self.assertEqual(left.raw,right.raw)
        self.assertEqual(high.z,low.z)
        for h,l in zip(level(high),level(low)):
            self.assertAlmostEqual(h-l,.5)
        with self.assertRaises(TypeError):
            left.raw[0][0][0] = -1

    def test_malformed_sensor_input(self):
        for bad in (dict(self.row,world='three'),dict(self.row,raw=[]),
                    dict(self.row,z=[math.nan]*20),dict(self.row,angles=[[0.]]*20)):
            with self.assertRaises(ValueError):
                observe(bad,'guide+')

    def test_malformed_correction(self):
        pos=(.006,)*3
        for d in ((0,0),(.41,0,0),(math.inf,0,0),(False,0,0)):
            with self.assertRaises(ValueError):
                validate(d,pos)
        with self.assertRaises(ValueError):
            validate((.1,0,0),(.012,.005,.005))
        self.assertEqual(validate(HOLD,pos),HOLD)

    def test_tamper_rejected_before_parsing(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            (root/'data').mkdir()
            (root/'data/sensors.json.gz').write_bytes(b'not trusted')
            (root/'DATA.sha256').write_text('0'*64+'  data/sensors.json.gz')
            with self.assertRaisesRegex(ValueError,'checksum'):
                load('sensors',root)

    def test_feasibility_boundaries(self):
        self.assertEqual(allowed((5.,5.31),6.,30.)[0],'disjoint')
        self.assertEqual(allowed((5.,5.30),6.,30.)[0],'fits')
        self.assertEqual(allowed((4.2,4.3),6.,30.)[0],'limited')
        self.assertEqual(allowed((4.6,4.7),12.,30.)[0],'limited')
        self.assertEqual(allowed((5.3,5.4),6.,.001)[0],'limited')
        self.assertEqual(intervals(observe(self.row,'local-'))[0],'fits')

    def test_incomplete_entry_fails_closed(self):
        from compare import compare
        import json
        row=json.dumps(dict(case=KEYS[0],fault=FAULTS[0],rule='candidate',ok=False,
                            path=20.,error=.2,peak=.2,delta_mm=HOLD))
        with self.assertRaisesRegex(ValueError,'duplicate'):
            compare([row,row])
        with self.assertRaisesRegex(ValueError,'incomplete'):
            compare([row])

    def test_policy_is_order_independent(self):
        obs=observe(self.row,'local+')
        a={m:choose(obs,m) for m in RULES}
        b={m:choose(obs,m) for m in reversed(RULES)}
        self.assertEqual(a,b)


if __name__=='__main__':
    unittest.main()
