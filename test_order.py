"""Small exhaustive checks plus the full public archive, using standard Python."""
from itertools import permutations
from math import factorial, isclose
import unittest

from memory import archive
from order import active_orders, flags, report


class OrderTests(unittest.TestCase):
    def test_short_sequences_exhaustively(self):
        # All category counts. Permutations with repeated signs count labelled samples.
        for length in range(7):
            for up in range(length+1):
                for down in range(length-up+1):
                    middle = [1]*up + [-1]*down + [0]*(length-up-down)
                    for tail in ([], [0], [1], [-1], [0, -1, -1]):
                        def fires(p):
                            x = list(p) + tail
                            return any(x[i]*x[i+1]==1 for i in range(len(x)-1))
                        count = sum(fires(p) for p in permutations(middle))
                        self.assertEqual(active_orders(middle, tail), (count, factorial(length)))

    def test_seam_and_opposite_signs(self):
        # Reversal can change the decision through the boundary alone.
        self.assertEqual(flags([0, 1], [1, 0]), (2, 2, 0, 2, 1))
        self.assertEqual(flags([1, -1], [0]), (2, 0, 0, 0, 0))
        self.assertEqual(active_orders([0]*48+[1,1],[0]*20)[0],2*factorial(49))
        self.assertEqual(active_orders([0]*50,[-1,-1])[0],factorial(50))

    def test_example(self):
        data = archive()
        samples, _, readings = data['cases']['d-01-healthy/2/three']
        bound = data['threshold'] * data['ticks']
        signs = [(v>bound)-(v< -bound) for v in samples]
        self.assertEqual([(i,v) for i,v in enumerate(signs) if v], [(11,1),(12,1)])
        self.assertEqual([round(samples[i]*1000/data['ticks'],2) for i in (11,12)], [12.93,14.93])
        _,_,_,route,off,on = next(r for r in readings if r[0]=='local+')
        self.assertEqual((route, on[0], off[0]),('fuse', True, False))
        self.assertEqual((round(on[1],6), round(off[1],6)),(.034013,.376056))
        self.assertEqual(flags(signs[:50],signs[50:]),
                         (factorial(50),)*3 + (0,2*factorial(49)))

    def test_archive(self):
        panels = report(archive())
        self.assertEqual(len(panels),12)
        expected = {
            'base/0': (384, 384, 384), 'base/1': (19420, 38400, 38400),
            'base/2': (19012, 19052, 37632), 'three/0': (330, 290, 224),
            'three/1': (33352, 28912, 22684), 'three/2': (32638, 32208, 22378),
        }
        for key,counts in panels.items():
            self.assertEqual(tuple(counts[x]['pass'] for x in ('one','two','even_first')),
                             expected[key.split('/',1)[1]])
            self.assertEqual(counts['reverse']['flag_changes'],0)
            t = counts['uniform']
            self.assertEqual(int(t['pass_numerator']),counts['two']['pass']*factorial(50)+
                             int(t['saved_numerator'])-int(t['lost_numerator']))
            self.assertTrue(isclose(t['pass'],int(t['pass_numerator'])/int(t['denominator'])))
            self.assertTrue(0 <= t['pass'] <= t['n'])
