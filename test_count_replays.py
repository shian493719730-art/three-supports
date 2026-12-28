"""Validate cache scope and comparison counts without pinning a Python version."""
import unittest

from count_replays import count_all, counts_for_checkpoint
from run import FAULTS, KEYS, load, observe


class ReplayCountTests(unittest.TestCase):
    def test_duplicate_observation_shares_work_only_within_one_load_side(self):
        obs = observe(load("sensors")[KEYS[0]], FAULTS[0])
        one = counts_for_checkpoint([obs])
        twice = counts_for_checkpoint([obs, obs])
        self.assertEqual(one[0][0], 4)
        self.assertEqual(one[1], (12, 12))
        for (total, distinct), pair in zip(one, twice):
            self.assertEqual(pair, (2 * total, distinct))

    def test_comparison_counts_do_not_depend_on_float_ties(self):
        baseline, loaded = count_all()
        self.assertEqual((baseline[0], loaded[0]), (6144, 18432))
        for total, work in (baseline, loaded):
            self.assertLessEqual(work, total)
        self.assertGreaterEqual(baseline[1], len(KEYS))
        self.assertGreaterEqual(loaded[1], 2 * len(KEYS))
        self.assertEqual(loaded[1] % 2, 0)
