"""Value of a load-side cue in a finite action menu. See POSITION.md."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from policy import XY, choose, limit, validate
from run import FAULTS, KEYS, load, observe, require

TABLE = Path(__file__).with_suffix(".tsv")
HEADER = "checkpoint\tbias\tleft\tright"
ARMS = {"O": None, "C": 0, "L": -30, "R": 30, "A": -15, "B": 15}
MENUS = ("OCLR", "OCLRAB")
EXAMPLE = ("d-04-stiffness/1/base", "guide+")
FORCE = 0.45  # N, downward


def commands(obs):
    """Generate all options without access to the physical intervention."""
    start = validate(choose(obs, "relative"), obs.position)
    moves = {"O": start}
    for label, dx in ARMS.items():
        if dx is None:
            continue
        delta = []
        for u, pos, (x, _) in zip(start, obs.position, XY):
            share = FORCE / 3 * (1 + 2*x*dx / 60**2)
            delta.append(limit(u + share * (1/2 + 1/10), pos))
        moves[label] = validate(delta, obs.position)
    return moves


def encode(winners):
    return "".join(label for label in ARMS if label in winners) or "-"


def decode(token):
    if token == "-":
        return set()
    winners = set(token)
    require(winners and winners <= ARMS.keys() and encode(winners) == token, "invalid pass set")
    return winners


def read(path=TABLE):
    """A missing, duplicated or malformed observation must never improve the denominator."""
    rows = {}
    with path.open(encoding="utf-8") as src:
        require(next(src, "").rstrip("\r\n") == HEADER, "wrong table header")
        for line in src:
            case, bias, left, right = line.rstrip("\r\n").split("\t")
            key = (case, bias)
            require(key not in rows, "duplicate pair")
            rows[key] = decode(left), decode(right)
    require(rows.keys() == set(product(KEYS, FAULTS)), "incomplete pairing")
    return rows


def compare(left, right, menu):
    """The upper bounds let an evaluator inspect outcomes. A controller cannot do this."""
    l, r = left.intersection(menu), right.intersection(menu)
    aware = int(bool(l)) + int(bool(r))
    common = bool(l & r)
    blind = max(int(a in l) + int(a in r) for a in menu)
    split = bool(l and r and not common)
    require(aware - blind == int(split), "inconsistent bounds")
    return dict(pairs=1, common=int(common), split=int(split), blind=blind, aware=aware,
                centre=int("C" in l) + int("C" in r),
                sign=int("L" in l) + int("R" in r),
                reversed=int("R" in l) + int("L" in r),
                gained=int("L" in l and "C" not in l) + int("R" in r and "C" not in r),
                lost=int("C" in l and "L" not in l) + int("C" in r and "R" not in r))


def summarize(rows):
    totals = defaultdict(Counter)
    for (key, _), (left, right) in rows.items():
        _, rate, condition = key.split("/")
        for menu in MENUS:
            totals[rate, condition, menu].update(compare(left, right, menu))
    return totals


def load_at(rig, checkpoint, offset_mm):
    """Restore the complete original state, then add only a world-frame wrench."""
    import mujoco as mj
    import numpy as np
    from physics import STATE
    model = rig.m
    d = mj.MjData(model)
    state = np.array(checkpoint["state"], dtype=float)
    mj.mj_setState(model, d, state, STATE)
    require(not d.xfrc_applied.any(), "unexpected initial wrench")
    # x times a downward force produces positive y torque when x is positive.
    wrench = d.xfrc_applied[model.body("plate").id]
    wrench[2] = -FORCE
    wrench[4] = FORCE * (offset_mm / 1000)
    mj.mj_getState(model, d, state, STATE)
    rig.c = dict(checkpoint, state=state)


def replay(only=None):
    from physics import Rig
    raw, physical = load("sensors"), load("physics")
    for key in KEYS:
        if only and key != only[0]:
            continue
        name, rate, _ = key.split("/")
        checkpoint = physical["worlds"][key]
        rig = Rig(physical["xml"][name], checkpoint, int(rate))
        observations = {f: observe(raw[key], f) for f in FAULTS if not only or only[1] == f}
        choices = {f: commands(o) for f, o in observations.items()}
        results = {f: [] for f in choices}
        for dx in (-30, 30):
            load_at(rig, checkpoint, dx)
            cache = {}
            for bias, options in choices.items():
                outcome = {}
                for letter, move in options.items():
                    if move not in cache:
                        cache[move] = rig.run(observations[bias].position, move)
                    outcome[letter] = cache[move]
                results[bias].append(outcome)
        for bias, actions in choices.items():
            yield (key, bias), actions, results[bias]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--spot", action="store_true", help="replay the worked example with MuJoCo")
    modes.add_argument("--replay", action="store_true", help="check every pass set with MuJoCo")
    modes.add_argument("--generate", action="store_true", help="regenerate the TSV on stdout with MuJoCo")
    args = parser.parse_args()
    if args.generate:
        print(HEADER)
        rows = {}
    else:
        rows = read()
    if args.replay or args.spot or args.generate:
        count = 0
        for key, moves, scores in replay(EXAMPLE if args.spot else None):
            winners = tuple({m for m, s in row.items() if s["ok"]} for row in scores)
            if args.generate:
                print(*key, *map(encode, winners), sep="\t")
            else:
                require(rows[key] == winners, f"pass sets differ at {key}: {winners} vs {rows[key]}")
            if args.spot:
                print(*key, "errors in mm, left / right")
                for m in ARMS:
                    print(m, *(f"{row[m]['error']:.6f}" for row in scores))
            count += 1
        require(count == (1 if args.spot else len(KEYS)*len(FAULTS)), "incomplete replay")
        if args.generate:
            return
        print("Matched pairs:", count)
    print("rate condition menu pairs common split blind aware centre sign reversed gained lost")
    for key, counts in sorted(summarize(rows).items()):
        print(*key, *counts.values())


if __name__ == "__main__":
    main()
