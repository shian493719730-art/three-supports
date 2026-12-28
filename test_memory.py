"""Regression tests for the public motion-memory exercise."""
from dataclasses import replace
import unittest

from memory import (TICKS_PER_MM, active, archive, longest, panel, perturbations,
                    sync_page, trace)
from policy import BOUND, choose, motion
from paired_bias import compare_bias
from run import FAULTS, KEYS, load, observe


class MemoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = archive()
        cls.sensors = load('sensors')

    def test_all_records_match_the_offline_copy(self):
        sync_page(self.data)
        self.assertEqual(len(self.data['cases']), 384)
        self.assertEqual({len(t[2]) for t in self.data['cases'].values()}, {4})

    def test_run_lengths_and_edges(self):
        a = int(BOUND*TICKS_PER_MM)
        self.assertEqual(longest([a, -a, a]), 0)
        self.assertEqual(longest([a+1, -a-1, -a-2]), 2)
        self.assertEqual(longest([a+1, 0, a+1]), 1)
        self.assertEqual(longest([0]*70, 48, 2, 1), 2)
        self.assertEqual([len(perturbations(i)) for i in range(3)], [1,100,98])
        for width in (1,2):
            self.assertTrue(all(0 <= i and i+width <= 50 for i,s in perturbations(width)))

    def test_gate_reference_and_no_intermediate_leak(self):
        for k in KEYS:
            obs = observe(self.sensors[k],FAULTS[0])
            self.assertEqual(longest(trace(obs)) >= 1, motion(obs) > BOUND)
            # Check that a pulse changes neither available action.
            altered = replace(obs,travel=((0.,0.,0.),)*50)
            method, h = active(obs)
            self.assertEqual(active(altered), (method,h))
            for rule in (method,'relative'):
                self.assertEqual(choose(obs,rule),choose(altered,rule))

    def test_no_strict_reversal_with_matched_bias(self):
        for scale in ('1', '2'):
            t = compare_bias(self.data, scale)
            for f in FAULTS:
                self.assertEqual(t[f, 'reversal'], 0)
                self.assertEqual(t[f, 'n'], 9600)
                self.assertEqual(t[f, 'base', 'saved'], 9490 if f.endswith('-') else 0)
                self.assertEqual(t[f, 'three', 'lost'], 2221 if f.endswith('+') else 0)

    def test_opposite_aggregate_changes(self):
        for world,want in [('base',(38400,18980,0)),('three',(28912,2,4442))]:
            scores = panel(self.data,'2',world,1)
            self.assertEqual(scores['1']['n'],38400)
            self.assertEqual(tuple(scores['2'][k] for k in ('passed','saved','lost')),want)
            self.assertEqual(scores['1']['passed']+want[1]-want[2],want[0])
            self.assertEqual(scores['relative']['passed'],(384 if world=='base' else 168)*100)
