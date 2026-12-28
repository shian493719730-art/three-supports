"""Test the very same three-axis correction under two possible loads. Simulation only."""
import argparse

from policy import validate
from position import EXAMPLE, load_at
from run import FAULTS, KEYS, load


def get_trial(key, bias, command):
    if key not in KEYS or bias not in FAULTS:
        raise ValueError("unknown checkpoint or bias")
    position = load("sensors")[key]["position"]
    return position, validate(command, position)


def check_both(key, position, command):
    from physics import Rig
    world = load("physics")
    name, scale, _ = key.split("/")
    initial = world["worlds"][key]
    rig = Rig(world["xml"][name], initial, int(scale))
    for side, dx in (("left", -30), ("right", 30)):
        load_at(rig, initial, dx)
        yield side, rig.run(position, command)


def verdict(score):
    if score["ok"]:
        return "PASS"
    flags = []
    if score["error"] > .15:
        flags.append("height")
    if score["peak"] > .8:
        flags.append("tilt")
    return "FAIL " + (", ".join(flags) if flags else "mechanical check")


def sweep(command, rows):
    """Test one constant alternative on every checkpoint. Biases share physical results."""
    from physics import Rig
    world, raw = load("physics"), load("sensors")
    # Fail clearly before scoring if the fixed command is not legal everywhere.
    for key in KEYS:
        validate(command, raw[key]["position"])
    for key in KEYS:
        name, scale, _ = key.split("/")
        initial = world["worlds"][key]
        rig = Rig(world["xml"][name], initial, int(scale))
        result = []
        for dx in (-30, 30):
            load_at(rig, initial, dx)
            result.append(rig.run(raw[key]["position"], command))
        for f in FAULTS:
            left, right = rows[key, f]
            split = bool(left and right and not (left & right))
            yield key, f, split, result


def report(command):
    from collections import Counter, defaultdict
    from position import read
    counts = defaultdict(Counter)
    units = defaultdict(set)
    for key, _, split, pair in sweep(command, read()):
        name, scale, condition = key.split("/")
        tag = scale, condition
        both = all(r["ok"] for r in pair)
        if split and both:
            units[tag].add(name.rsplit("-", 1)[0])
        counts[tag].update(pairs=1, split=int(split), shared=int(both),
                           resolved=int(split and both), passed=sum(r["ok"] for r in pair),
                           travel=sum(r["path"] for r in pair))
    print("rate condition pairs split shared resolved assemblies passes mean_path_mm")
    for tag, totals in sorted(counts.items()):
        print(*tag, totals["pairs"], totals["split"], totals["shared"], totals["resolved"],
              len(units[tag]), totals["passed"], f"{totals['travel']/(2*totals['pairs']):.6f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mm", nargs=3, type=float, metavar="mm",
                   help="three corrections in millimetres, bounded to +/-0.4 mm per drive")
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--case", help="checkpoint from position.tsv")
    modes.add_argument("--all", action="store_true", help="one constant command on every pair")
    p.add_argument("--bias", choices=FAULTS,
                   help="observation tag for reporting only, never changes the physical state")
    args = p.parse_args()
    try:
        if args.all:
            if args.bias:
                p.error("--all includes every bias")
            report(tuple(args.mm))
            return
        args.case = args.case or EXAMPLE[0]
        args.bias = args.bias or EXAMPLE[1]
        pos, delta = get_trial(args.case, args.bias, args.mm)
    except ValueError as exc:
        p.error(str(exc))
    print(args.case, args.bias, "command mm", delta)
    for side, score in check_both(args.case, pos, delta):
        print(f"{side:5} {verdict(score):22} error {score['error']:.9f} mm   "
              f"peak {score['peak']:.6f} deg   path {score['path']:.6f} mm")


if __name__ == "__main__":
    main()
