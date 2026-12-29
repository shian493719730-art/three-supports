"""Does a single best move preserve every baseline success? See PRESERVE.md."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from policy import validate
from position import MENUS, commands, decode, encode, load_at, read
from run import FAULTS, KEYS, load, observe, require

STILL = Path(__file__).with_name("no_force.tsv")
HEADER = "checkpoint\tbias\tno_extra_force"


def bounds(futures, menu, baseline):
    """One group of indistinguishable, equally weighted futures. Scores are hindsight bounds."""
    futures, menu = tuple(futures), tuple(menu)
    require(futures and menu and baseline in menu, "empty group or invalid menu")
    passed = {a: {i for i, winners in enumerate(futures) if a in winners} for a in menu}
    keep = passed[baseline]
    best = max(map(len, passed.values()))
    retained = max(len(s) for s in passed.values() if s >= keep)
    separate = len(set().union(*passed.values()))
    lost = min(len(keep - s) for s in passed.values() if len(s) == best)
    return dict(groups=1, baseline=len(keep), retained=retained, best=best,
                separate=separate, conflicts=int(retained < best), min_lost=lost)


def groups(path=STILL):
    sides = read()
    no_force = {}
    with path.open(encoding="utf-8") as src:
        require(next(src, "").rstrip("\r\n") == HEADER, "wrong header")
        for line in src:
            key, bias, moves = line.rstrip("\r\n").split("\t")
            case = key, bias
            require(case not in no_force, "duplicate no-force case")
            no_force[case] = decode(moves)
    require(no_force.keys() == sides.keys(), "mismatched cases")
    return {k: (*v, no_force[k]) for k, v in sides.items()}


def totals(rows):
    out = defaultdict(Counter)
    for (key, _), cases in rows.items():
        _, rate, wear = key.split("/")
        for menu in MENUS:
            for base in menu:
                out[rate, wear, menu, base].update(bounds(cases, menu, base))
    return out


def integrate():
    """Use the unmodified checkpoint, one exact command cache per physical state."""
    from physics import Rig, STATE
    import mujoco as mj
    import numpy as np
    raw, physical, saved = load("sensors"), load("physics"), load("expected")
    result = {}
    count = reused = 0
    for key in KEYS:
        name, rate, _ = key.split("/")
        c = physical["worlds"][key]
        rig = Rig(physical["xml"][name], c, int(rate))
        d = mj.MjData(rig.m)
        mj.mj_setState(rig.m, d, np.array(c["state"]), STATE)
        require(not d.xfrc_applied.any(), "unexpected initial force")
        cache = {}
        for bias in FAULTS:
            for record in saved[key][bias].values():
                move, ok = tuple(record["delta"]), record["ok"]
                require(cache.setdefault(move, ok) == ok, "inconsistent archived outcome")
        for bias in FAULTS:
            obs = observe(raw[key], bias)
            winners = set()
            for label, move in commands(obs).items():
                if move in cache:
                    reused += 1
                else:
                    cache[move] = rig.run(obs.position, move)["ok"]
                    count += 1
                if cache[move]:
                    winners.add(label)
            result[key, bias] = winners
    return result, count, reused


def spot(move=None):
    """Re-run both witnesses and both step sizes. Never choose a move after seeing the load."""
    from physics import Rig
    saved = groups()
    raw, physical = load("sensors"), load("physics")
    for name, wear, bias in (("d-10-stiffness", "base", "guide+"),
                             ("e2-11-stiffness", "three", "local-")):
        for rate in ("1", "2"):
            key = "/".join((name, rate, wear))
            obs = observe(raw[key], bias)
            options = commands(obs) if move is None else {"custom": validate(move, obs.position)}
            checkpoint = physical["worlds"][key]
            rig = Rig(physical["xml"][name], checkpoint, int(rate))
            print(key, bias, "left / right / no extra force")
            for letter, action in options.items():
                reports = []
                for i, offset in enumerate((-30, 30, None)):
                    if offset is None:
                        rig.c = checkpoint
                    else:
                        load_at(rig, checkpoint, offset)
                    event = rig.run(obs.position, action)
                    if move is None:
                        require(event["ok"] == (letter in saved[key, bias][i]),
                                f"pass mismatch: {key} {bias} {letter} {offset}")
                    verdict = "pass" if event["ok"] else "fail"
                    reports.append(f"{event['error']:.6f} mm, {event['peak']:.6f} deg, {verdict}")
                print(letter, " / ".join(reports))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--generate", action="store_true", help="write the third column table to stdout")
    action.add_argument("--replay", action="store_true", help="check the no-extra-force simulation")
    action.add_argument("--spot", action="store_true", help="replay both examples at both step sizes")
    action.add_argument("--try-move", nargs=3, type=float, metavar=("U1", "U2", "U3"),
                        help="try three actuator corrections in mm on both examples")
    args = parser.parse_args()
    if args.spot or args.try_move is not None:
        spot(args.try_move)
        return
    if args.generate or args.replay:
        fresh, count, reused = integrate()
        if args.generate:
            print(HEADER)
            for (key, bias), winners in fresh.items():
                print(key, bias, encode(winners), sep="\t")
            return
        require(fresh == {k: v[2] for k, v in groups().items()}, "no-force mismatch")
        print("verified", len(fresh), "cases,", count, "new integrations,", reused, "cache hits")
        return
    print("step condition menu base groups base_pass retained best separate conflicts min_lost")
    for key, t in sorted(totals(groups()).items()):
        print(*key, *[t[field] for field in ("groups", "baseline", "retained", "best", "separate",
                                             "conflicts", "min_lost")])


if __name__ == "__main__":
    main()
