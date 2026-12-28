"""Recompute the offline memory experiment with public data and Python only."""
import argparse
from collections import Counter
import json
from math import fsum
from pathlib import Path

from policy import BOUND, average, choose, level, validate
from run import FAULTS, KEYS, load, observe, require

TICKS_PER_MM = 15000  # a 0.002 mm reading, divided by three supports and ten frames
PULSE = 300            # 0.020 mm in those ticks
CRITERIA = ('always', '1', '2', '3', '4', '5', 'relative')
PAGE = Path(__file__).with_name('memory.html')
START = '<script type="application/json" id="archive">'
END = '</script>'


def trace(obs):
    start = average([x for row in obs.before for x in row])
    late = tuple(tuple(v[0] for v in row) for row in obs.raw)
    ticks = [(average(frame) - start) * TICKS_PER_MM for frame in obs.travel + late]
    require(len(ticks) == 70 and all(abs(x - round(x)) < 1e-7 for x in ticks), 'drive resolution')
    return [round(x) for x in ticks]


def active(obs):
    """Only the final readout. Use a public, fixed stiffness hypothesis for every case."""
    local = level(obs)
    drive = average([p[0] for row in obs.raw for p in row])
    estimate = 5 - (1 / .8 - 1) * (drive - 5)
    if local is None:
        return 'relative', estimate
    gap = abs(average(local) - estimate) - abs(average(obs.z) - estimate)
    if abs(gap) <= 1e-12:
        return 'relative', estimate
    return ('body' if gap < 0 else 'fuse'), estimate


def longest(samples, start=0, width=0, sign=0):
    """Longest same-sign run beyond the existing five-noise-unit threshold."""
    previous = count = best = 0
    cutoff = BOUND * TICKS_PER_MM
    for i, value in enumerate(samples):
        if start <= i < start + width:
            value += sign * PULSE
        direction = 1 if value > cutoff else (-1 if value < -cutoff else 0)
        count = (count + 1 if direction == previous else 1) if direction else 0
        previous = direction
        best = max(best, count)
    return best


def perturbations(width):
    if not width:
        return [(0, 0)]
    return [(start, sign) for start in range(51 - width) for sign in (-1, 1)]


def archive():
    sensors, expected = load('sensors'), load('expected')
    require(set(KEYS) == set(sensors) == set(expected), 'incomplete archive')
    exported = {}
    for key in KEYS:
        choices = []
        for f in FAULTS:
            obs = observe(sensors[key], f)
            method, estimate = active(obs)
            ticks = trace(obs)
            if not choices:
                original = ticks
            require(ticks == original, 'inconsistent drive trace')
            # Only these two commands are considered. Neither consults intermediate samples.
            def result(rule):
                row = expected[key][f][rule]
                cmd = validate(choose(obs, rule), obs.position)
                require(max(abs(x-y) for x,y in zip(cmd,row['delta'])) <= 1e-9, 'changed action')
                require(row['ok'] == (row['error'] <= .15 and row['peak'] <= .8), 'score mismatch')
                return [row['ok'], row['error'], row['path']]
            require(level(obs) is not None, 'ambiguous tilt in archived example')
            # Python versions accumulate floats differently. Canonicalise only
            # the three displayed summaries, after selecting and checking actions.
            choices.append([f, round(average(level(obs)), 10), round(average(obs.z), 10), method,
                            result('relative'), result(method)])
        exported[key] = [original, round(estimate, 10), choices]
    return dict(ticks=TICKS_PER_MM, threshold=BOUND, pulse=PULSE, cases=exported)


def use_active(rule, length):
    return rule == 'always' or (rule != 'relative' and length >= int(rule))


def panel(data, scale, condition, width):
    rules = {r: Counter() for r in CRITERIA}
    distances = {r: [] for r in CRITERIA}
    recovered = {r: set() for r in CRITERIA}
    harmed = {r: set() for r in CRITERIA}
    for key, (samples, _, records) in data['cases'].items():
        specimen, rate, world = key.split('/')
        if (rate, world) != (scale, condition):
            continue
        unit = specimen.rsplit('-', 1)[0]
        # Signs and locations sharing a run length make identical decisions.
        frequencies = Counter(longest(samples, i, width, sign) for i, sign in perturbations(width))
        for length, freq in frequencies.items():
            for f, _, _, method, relative, action in records:
                reference = (action if length >= 1 else relative)[0]
                for rule, total in rules.items():
                    on = use_active(rule, length)
                    ok, _, path = action if on else relative
                    total['n'] += freq
                    total['passed'] += freq * ok
                    total['active'] += freq * (on and method != 'relative')
                    total['saved'] += freq * (ok and not reference)
                    total['lost'] += freq * (reference and not ok)
                    if ok != reference:
                        (recovered if ok else harmed)[rule].add(unit)
                    distances[rule].append(freq * path)
    for rule, t in rules.items():
        require(t['n'] == 384 * len(perturbations(width)), 'wrong panel size')
        require(t['passed'] == rules['1']['passed'] + t['saved'] - t['lost'], 'pair mismatch')
        t.update(mean_path_mm=fsum(distances[rule])/t['n'],
                 units_saved=len(recovered[rule]), units_lost=len(harmed[rule]))
    return rules


def report(data):
    return {f'{scale}/{world}/{width}': panel(data, scale, world, width)
            for scale in ('1', '2') for world in ('base', 'three') for width in range(3)}


def sync_page(data, write=False):
    text = PAGE.read_text(encoding='utf-8')
    require(text.count(START) == 1, 'missing or duplicated archive marker')
    before, rest = text.split(START)
    raw, sep, after = rest.partition(END)
    require(sep, 'unterminated archive marker')
    encoded = json.dumps(data, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    if write:
        PAGE.write_text(before + START + encoded + END + after, encoding='utf-8')
    else:
        require(json.loads(raw) == data, 'embedded records differ from the public archive')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--json', action='store_true', help='all paired counts, methods and paths')
    mode.add_argument('--check', action='store_true', help='check the offline page against the archive')
    mode.add_argument('--refresh', action='store_true', help='replace the data in memory.html')
    args = parser.parse_args()
    data = archive()
    if args.check or args.refresh:
        sync_page(data, args.refresh)
        print('Offline records refreshed.' if args.refresh else 'Offline records match 384 checkpoints.')
        return
    tables = report(data)
    if args.json:
        print(json.dumps(tables, allow_nan=False, indent=2))
        return
    print('Paired archive scores. Physical rollouts: 0. Saved/lost vs one sample.')
    print(' step ms  condition  pulse  rule         pass/n      saved   lost    mean mm')
    for key, table in tables.items():
        scale, world, width = key.split('/')
        for name, t in table.items():
            print(f"{.25/int(scale):8.3f}  {world:9}  {width:>5}  {name:8} "
                  f"{t['passed']:6}/{t['n']:<6} {t['saved']:6} {t['lost']:6} {t['mean_path_mm']:10.6f}")


if __name__ == '__main__':
    main()
