"""Count exact replay cache entries on this interpreter without running a simulation."""
import platform

from policy import RULES, choose, validate
from position import commands
from run import FAULTS, KEYS, load, observe, require


def counts_for_checkpoint(observations):
    """Return (comparisons, cache misses) for each experiment at one saved state."""
    baseline, loaded = set(), set()
    base_n = load_n = 0
    for obs in observations:
        for rule in RULES:
            baseline.add(validate(choose(obs, rule), obs.position))
            base_n += 1
        options = commands(obs)
        loaded.update(options.values())
        load_n += len(options)
    # Equal commands cannot share a trajectory across the two physical load sides.
    return (base_n, len(baseline)), (2 * load_n, 2 * len(loaded))


def count_all():
    sensors = load("sensors")
    require(sensors.keys() == set(KEYS), "incomplete sensor table")
    rows = [counts_for_checkpoint(observe(sensors[k], fault) for fault in FAULTS)
            for k in KEYS]
    return tuple(tuple(map(sum, zip(*panel))) for panel in zip(*rows))


if __name__ == "__main__":
    print(platform.python_implementation(), platform.python_version())
    print("Dry run only. No physics simulated.")
    for name, (total, distinct) in zip(("run.py simulate", "position.py --replay"), count_all()):
        print(f"{name}: {total} comparisons, {distinct} expected integrations")
