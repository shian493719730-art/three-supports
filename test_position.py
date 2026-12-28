"""Run without simulator packages with python3 -B -S -m unittest test_position."""
from itertools import product
import unittest

from try_move import get_trial, verdict
from position import (ARMS, EXAMPLE, MENUS, commands, compare, decode, encode,
                      load, observe, read, summarize)


class LoadPositionTests(unittest.TestCase):
    def test_all_pairs_of_pass_sets(self):
        for menu in MENUS:
            sets = [{m for m, present in zip(menu, flags) if present}
                    for flags in product((False, True), repeat=len(menu))]
            for left, right in product(sets, repeat=2):
                t = compare(left, right, menu)
                outcomes = [(int(l in left), int(r in right)) for l, r in product(menu, repeat=2)]
                self.assertEqual(t["aware"], max(x+y for x, y in outcomes))
                self.assertEqual(t["blind"], 2 if left & right else int(bool(left | right)))
                self.assertEqual(t["sign"], t["centre"] + t["gained"] - t["lost"])
                self.assertEqual(decode(encode(left)), left)

    def test_canonical_pass_sets(self):
        for value in ("", "LL", "LR?", "RL", "-O", "0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                decode(value)

    def test_worked_example(self):
        key, f = EXAMPLE
        row = read()[EXAMPLE]
        self.assertEqual(compare(*row, MENUS[0])["split"], 1)
        self.assertEqual(row[0] & row[1], {"A"})
        obs = observe(load("sensors")[key], f)
        options = commands(obs)
        self.assertEqual(options.keys(), ARMS.keys())
        for left, right in zip(options["A"], (-.0341, .1570, .1471)):
            self.assertAlmostEqual(left, right, places=10)

    def test_both_resolutions_separately(self):
        rows = read()
        t = summarize(rows)
        self.assertEqual(len(rows), 1536)
        for step in ("1", "2"):
            for condition, expected in (
                ("base", ((88, 656), (28, 716), 744, 740, 604, 184, 136, 0)),
                ("three", ((19, 209), (16, 212), 228, 227, 175, 95, 53, 1)),
            ):
                for j, menu in enumerate(MENUS):
                    counts = t[step, condition, menu]
                    self.assertEqual(counts["pairs"], 384)
                    self.assertEqual((counts["split"], counts["blind"]), expected[j])
                    self.assertEqual(tuple(counts[k] for k in
                                           ("aware", "sign", "centre", "reversed", "gained", "lost")),
                                     expected[2:])

    def test_custom_commands(self):
        _, ok = get_trial(*EXAMPLE, (0., 0., 0.))
        self.assertEqual(ok, (0., 0., 0.))
        for bad in [(0., 0.), (.401, 0., 0.), (0., float("nan"), 0.)]:
            with self.assertRaises(ValueError):
                get_trial(*EXAMPLE, bad)
        with self.assertRaises(ValueError):
            get_trial("unknown", "guide+", ok)
        self.assertEqual(verdict(dict(ok=False, error=.150001, peak=.8)), "FAIL height")
        self.assertEqual(verdict(dict(ok=False, error=.15, peak=.8)), "FAIL mechanical check")

    def test_rich_menu_can_change_the_question(self):
        rows = read()
        for step in ("1", "2"):
            for condition, expected in (("base", 60), ("three", 3)):
                pairs = [pair for (k, _), pair in rows.items() if k.endswith(f"/{step}/{condition}")]
                flags = [[compare(*pair, menu) for menu in MENUS] for pair in pairs]
                self.assertEqual(sum(x["split"] and y["common"] for x, y in flags), expected)
                self.assertFalse(any(y["split"] and not x["split"] for x, y in flags))


if __name__ == "__main__":
    unittest.main()
