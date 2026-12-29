"""Set bounds, without a physics dependency."""
from itertools import product
from pathlib import Path
import tempfile
import unittest

from preserve import STILL, bounds, groups, totals
from position import MENUS, compare


class PreservationTests(unittest.TestCase):
    def test_two_future_identity(self):
        for menu in MENUS:
            cases = [{a for a, bit in zip(menu, bits) if bit}
                     for bits in product((0, 1), repeat=len(menu))]
            for pair in product(cases, repeat=2):
                old = compare(*pair, menu)
                for base in menu:
                    result = bounds(pair, menu, base)
                    self.assertEqual(result["best"], old["blind"])
                    self.assertEqual(result["separate"], old["aware"])
                    self.assertEqual(result["retained"], result["best"])
                    self.assertEqual(result["min_lost"], 0)

    def test_four_futures_and_three_moves(self):
        for bits in product((0, 1), repeat=12):
            cases = [{a for a in range(3) if bits[a*4+i]} for i in range(4)]
            result = bounds(cases, range(3), 0)
            scores = [sum(bits[i:i+4]) for i in (0, 4, 8)]
            losses = [sum(old > new for old, new in zip(bits[:4], bits[i:i+4])) for i in (0, 4, 8)]
            self.assertEqual(result["retained"], max(s for s, t in zip(scores, losses) if t == 0))
            self.assertEqual(result["min_lost"], min(t for s, t in zip(scores, losses) if s == max(scores)))
            self.assertEqual(result["separate"], sum(max(bits[i::4]) for i in range(4)))

    def test_three_futures(self):
        # A baseline wins once, a rival twice, a third action removes the conflict.
        cases = ("OC", "LC", "L")
        first = bounds(cases, "OL", "O")
        self.assertEqual((first["retained"], first["best"], first["separate"]), (1, 2, 3))
        self.assertEqual(first["min_lost"], 1)
        richer = bounds(cases, "OLC", "O")
        self.assertEqual((richer["retained"], richer["best"], richer["min_lost"]), (2, 2, 0))

    def test_either_no_conflict_or_one_lost_success(self):
        for masks in product(range(8), repeat=3):
            cases = [{i for i, mask in enumerate(masks) if mask & (1 << t)} for t in range(3)]
            result = bounds(cases, range(3), 0)
            conflict = sum(0 in w for w in cases) == 1 and any(
                sum(m in w for w in cases) == 2 for m in range(3)
            ) and all(sum(m in w for w in cases) == 1 for w in cases if 0 in w for m in w)
            self.assertEqual(result["conflicts"], int(conflict))
            self.assertEqual(result["min_lost"], int(conflict))

    def test_panel_and_witnesses(self):
        rows = groups()
        self.assertEqual(len(rows), 1536)
        for (key, f), v in rows.items():
            if "/1/" in key:
                self.assertEqual(rows[key.replace("/1/", "/2/"), f], v)
        table = totals(rows)
        for rate in ("1", "2"):
            d = rows[f"d-10-stiffness/{rate}/base", "guide+"]
            e = rows[f"e2-11-stiffness/{rate}/three", "local-"]
            self.assertEqual(d, (set("L"), set("CRAB"), set("OLA")))
            self.assertEqual(e, (set("CLA"), set("RB"), set("ORB")))
            for wear, numbers in (("base", ((1016, 1020, 1128, 4), (1072, 1072, 1128, 0))),
                                  ("three", ((370, 372, 400, 2), (386, 387, 406, 1)))):
                for menu, expected in zip(MENUS, numbers):
                    line = table[rate, wear, menu, "C"]
                    self.assertEqual(line["groups"], 384)
                    self.assertEqual(tuple(line[k] for k in ("retained", "best", "separate", "conflicts")),
                                     expected)
                    self.assertEqual(table[rate, wear, menu, "O"]["conflicts"], 0)

    def test_invalid_inputs(self):
        for seq, menu, base in [([], "OC", "O"), (["O"], "", "O"), (["C"], "C", "O")]:
            with self.assertRaises(ValueError):
                bounds(seq, menu, base)
        lines = STILL.read_text().splitlines()
        bad = lines[1].rsplit("\t", 1)[0] + "\t?"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "small.tsv"
            for wrong in (lines[:-1], lines + [lines[1]], ["bad"] + lines[1:],
                          lines[:1] + [bad] + lines[2:]):
                path.write_text("\n".join(wrong) + "\n")
                with self.assertRaises(ValueError):
                    groups(path)


if __name__ == "__main__":
    unittest.main()
