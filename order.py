"""Keep all readings, change the order. Standard Python, offline, no new rollouts."""
import argparse
from collections import Counter
from functools import lru_cache
import json
from math import factorial, fsum
from memory import archive, perturbations, longest
from run import require

MODES = ('one', 'two', 'reverse', 'even_first', 'uniform')


def triggered(signs):
    return any(a and a == b for a, b in zip(signs, signs[1:]))


@lru_cache(maxsize=None)
def avoiding(up, down, inside, right):
    """Count labelled orderings with no adjacent equal nonzero signs.

    Append each possible final item to a shorter prefix. Its neighbour on the
    right is already fixed. Multiplicities count distinct original sample IDs.
    """
    if up + down + inside == 0:
        return 1
    total = 0
    if inside:
        total += inside * avoiding(up, down, inside - 1, 0)
    if up and right != 1:
        total += up * avoiding(up - 1, down, inside, 1)
    if down and right != -1:
        total += down * avoiding(up, down - 1, inside, -1)
    return total


def active_orders(middle, tail):
    """Return integer counts for the two-in-a-row rule, including the seam."""
    n = factorial(len(middle))
    if triggered(tail):
        return n, n
    missed = avoiding(middle.count(1), middle.count(-1), middle.count(0),
                      tail[0] if tail else 0)
    return n - missed, n


def flags(middle, tail):
    seq = middle + tail
    rev = middle[::-1] + tail
    even_first = middle[::2] + middle[1::2] + tail
    require(any(seq) == any(rev) == any(even_first), 'one-sample rule changed')
    original, reverse = triggered(seq), triggered(rev)
    if original != reverse:
        require(not triggered(middle) and not triggered(tail), 'non-boundary reversal')
    active, n = active_orders(middle, tail)
    return (n * any(seq), n * original, n * reverse, n * triggered(even_first), active)


def compare(data, scale, condition, width):
    cutoff = data['threshold'] * data['ticks']
    positions = perturbations(width)
    counts = {name: Counter() for name in MODES}
    distances = {name: [] for name in MODES}
    affected = {name: set() for name in MODES}
    denom = factorial(50)
    for key, (samples, _, records) in data['cases'].items():
        if not key.endswith(f'/{scale}/{condition}'):
            continue
        require(len(samples) == 70, 'unexpected trace length')
        # Group equal decisions on one physical trace. No outcome selects a flag.
        groups = Counter()
        for start, sign in positions:
            x = list(samples)
            for j in range(start, start+width):
                x[j] += sign * data['pulse']
            d = [1 if v > cutoff else -1 if v < -cutoff else 0 for v in x]
            gates = flags(d[:50], d[50:])
            length = longest(samples, start, width, sign)
            require(gates[:2] == (denom * (length >= 1), denom * (length >= 2)),
                    'reference mismatch')
            groups[gates] += 1
        for gates, freq in groups.items():
            for _, _, _, _, off, on in records:
                ref = on[0] if gates[1] else off[0]
                for mode, active in zip(MODES, gates):
                    hits = (denom - active) * off[0] + active * on[0]
                    change = hits - denom * ref
                    t = counts[mode]
                    t['n'] += freq
                    t['pass'] += freq * hits
                    t['saved'] += freq * max(change, 0)
                    t['lost'] += freq * max(-change, 0)
                    t['flag_changes'] += freq * abs(active - gates[1])
                    if active != gates[1]:
                        affected[mode].add(key.split('/')[0].rsplit('-',1)[0])
                    distances[mode].append(freq * ((1-active/denom)*off[2]+active/denom*on[2]))
    baseline = counts['two']['pass']
    for mode, t in counts.items():
        require(t['n'] == len(positions) * 384, 'panel size')
        require(t['pass'] == baseline + t['saved'] - t['lost'], 'pairing')
        for field in ('pass', 'saved', 'lost', 'flag_changes'):
            num = t[field]
            if mode == 'uniform':
                t[field + '_numerator'] = str(num)
                t[field] = num/denom
            else:
                require(num % denom == 0, 'fractional deterministic count')
                t[field] = num//denom
        if mode == 'uniform':
            t['denominator'] = str(denom)
        t['mean_path_mm'] = fsum(distances[mode])/t['n']
        t['assemblies_with_possible_flag_change'] = len(affected[mode])
    return counts


def report(data):
    return {f'{scale}/{world}/{width}': compare(data, scale, world, width)
            for scale in ('1','2') for world in ('base','three') for width in range(3)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='include exact uniform count fractions')
    args = parser.parse_args()
    table = report(archive())
    if args.json:
        print(json.dumps(table, indent=2, allow_nan=False))
    else:
        print('All gains/losses vs original order, two consecutive samples.')
        print('Uniform rows are expectations. Physical rollouts: 0.')
        print('step ms world pulse rule            pass        n     saved     lost   changes   mean mm')
        for key, results in table.items():
            scale, world, width = key.split('/')
            for name, t in results.items():
                print(f"{.25/int(scale):7.3f} {world:5} {width:>5} {name:11} {t['pass']:9.2f} "
                      f"{t['n']:6} {t['saved']:9.2f} {t['lost']:8.2f} {t['flag_changes']:9.2f} "
                      f"{t['mean_path_mm']:9.5f}")
