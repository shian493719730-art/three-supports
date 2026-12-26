"""Ideal static feasibility, separate from MuJoCo scoring. Uses observations only."""
from collections import Counter
import math

from policy import TOL, average, level
from run import FAULTS, KEYS, load, observe


def allowed(estimates, start, cap):
    """One axis, in mm. Each proposed true height must admit the SAME correction."""
    left = max(5 - TOL - h for h in estimates)
    right = min(5 + TOL - h for h in estimates)
    rate = 4000 * .5 * math.sin(math.pi / 800)
    bound = min(.4, cap / rate)
    low = max(left, -bound, -start)
    high = min(right, bound, 12 - start)
    if left > right + 1e-12:
        return 'disjoint', low, high
    if low > high + 1e-12:
        return 'limited', low, high
    return 'fits', low, high


def intervals(o):
    h = level(o)
    if h is None:
        return 'ambiguous', ()
    difference = average(o.z) - average(h)
    cap = 2000 * math.sin(math.pi / 1200) * max(o.position) * 1000
    axes = [allowed((height, height+difference), 1000*p, cap)
            for height, p in zip(h, o.position)]
    for name in ('disjoint','limited'):
        if any(item[0]==name for item in axes):
            return name, axes
    return 'fits', axes


def evaluate():
    sensors = load('sensors')
    counts = Counter()
    for key in KEYS:
        _, scale, world = key.split('/')
        for fault in FAULTS:
            kind,_ = intervals(observe(sensors[key], fault))
            counts[scale, world, fault, kind] += 1
    for scale in ('1','2'):
        for world in ('base','three'):
            for fault in FAULTS:
                print(.25/int(scale), world, fault,
                      *(f'{k}={counts[scale,world,fault,k]}'
                        for k in ('fits','limited','disjoint','ambiguous')))
    return counts


if __name__=='__main__':
    evaluate()
