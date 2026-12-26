"""Public decision interface. No model file, simulator state, trial IDs or outcomes."""
from dataclasses import dataclass
from math import cos, isfinite, pi, radians, sin, sqrt, tan
from statistics import median

RULES = ('body', 'fuse', 'relative', 'symmetric')
TOL = 0.15
BOUND = 5 * sqrt((0.004**2 + 0.002**2 / 12) * 1.1 / 3)
XY = tuple((60 * cos(i * 2*pi/3), 60 * sin(i * 2*pi/3)) for i in range(3))
HOLD = (0., 0., 0.)


@dataclass(frozen=True)
class Observation:
    """Nested tuples. Distances in mm except position (m), angles in degrees."""
    before: tuple     # 10 x 3, settled drive positions
    travel: tuple     # 50 x 3, intermediate drive positions
    raw: tuple        # 20 x 3 x 2, drive and spring compression
    angles: tuple     # 20 x 2, independent tilt
    z: tuple          # 20, guide displacement
    position: tuple   # 3, current drive setpoints


def average(xs):
    return sum(xs) / len(xs)


def level(o):
    """Use the slope to repair one isolated outlier. Return None on ambiguity."""
    h = [average([r[j][0] - r[j][1] for r in o.raw]) for j in range(3)]
    a, b = [average([tan(radians(v)) for v in column]) for column in zip(*o.angles)]
    center = [v + x*a + y*b for v, (x, y) in zip(h, XY)]
    mid = median(center)
    bad = [i for i, value in enumerate(center) if abs(value - mid) > TOL / 2]
    if len(bad) > 1:
        return None
    if bad:
        i = bad[0]
        h[i] += average([v for j, v in enumerate(center) if i != j]) - center[i]
    return tuple(h)


def motion(o):
    start = average([v for frame in o.before for v in frame])
    late = tuple(tuple(pair[0] for pair in frame) for frame in o.raw)
    return max(abs(average(frame) - start) for frame in o.travel + late)


def limit(x, pos):
    return min(0.4, 12 - pos*1000, max(-0.4, -pos*1000, x))


def choose(o, rule):
    """Return a three-axis correction in mm. The simulator applies the same ramp to all."""
    if rule not in RULES:
        raise ValueError('unknown policy')
    h = level(o)
    if h is None:
        return HOLD
    middle = average(h)
    guide = average(o.z)
    gap = guide - middle
    offset = 0.
    selective = True
    if rule != 'body' and abs(gap) > TOL / 2:
        if rule == 'fuse':
            offset = gap
        elif rule == 'symmetric' and motion(o) > BOUND:
            offset = gap / 2
            selective = False
        else:
            e1, e2 = 5 - middle, 5 - guide
            move = min((e1, e2), key=abs) if e1*e2 > 0 and min(abs(e1), abs(e2)) > TOL else 0.
            tilt = [middle - v for v in h]
            active = max(map(abs, tilt)) > TOL / 2
            delta = [move + (v if active else 0.) for v in tilt]
            ratio = min([1.] + [limit(d, p) / d for d, p in zip(delta, o.position) if d])
            return tuple(ratio*d for d in delta)
    errors = [5 - v - offset for v in h]
    return tuple(limit(e, p) if not selective or abs(e) > TOL else 0.
                 for e, p in zip(errors, o.position))


def validate(delta, pos):
    if not isinstance(delta, (tuple, list)) or len(delta) != 3:
        raise ValueError('return three corrections in mm')
    cap = 2000 * sin(pi / 1200) * max(pos) * 1000
    ramp_rate = 4000 * .5 * sin(pi / 800)
    for value, p in zip(delta, pos):
        if type(value) not in (int, float) or not isfinite(value) or abs(value) > .4 + 1e-12:
            raise ValueError('invalid correction')
        if not -1e-12 <= p + .001*value <= .012 + 1e-12 or abs(value)*ramp_rate > cap + 1e-8:
            raise ValueError('correction outside envelope')
    return tuple(float(v) for v in delta)
