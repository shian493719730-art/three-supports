"""Auditable paired comparison. Run with --help for supported modes."""
import argparse
import gzip
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import sys

from policy import RULES, Observation, choose, validate

ROOT = Path(__file__).resolve().parent
FAULTS = ('local-', 'local+', 'guide-', 'guide+')
SHAPES = dict(before=(10,3), travel=(50,3), raw=(20,3,2), angles=(20,2), z=(20,), position=(3,))
KEYS = [f'{group}-{n:02}-{kind}/{scale}/{world}' for group in ('d','e2')
        for n in range(1,25) for kind in ('healthy','stiffness')
        for scale in (1,2) for world in ('base','three')]


def require(condition, context):
    if not condition:
        raise ValueError(context)


def load(name, root=ROOT):
    rel = 'data/' + name + '.json.gz'
    hashes = {path: value for value, path in (line.split() for line in
              (root/'DATA.sha256').read_text().splitlines())}
    blob = (root/rel).read_bytes()
    require(hashlib.sha256(blob).hexdigest() == hashes[rel], 'checksum mismatch: ' + rel)
    return json.loads(gzip.decompress(blob))


def freeze(x, dims):
    if not dims:
        require(type(x) in (int,float) and math.isfinite(x), 'invalid reading')
        return x
    require(type(x) is list and len(x) == dims[0], 'wrong frame count or dimensions')
    return tuple(freeze(v, dims[1:]) for v in x)


def observe(row, fault):
    require(set(row) == set(SHAPES) and fault in FAULTS, 'invalid observation schema')
    y = {k:freeze(row[k], dims) for k, dims in SHAPES.items()}
    bias = .25 if fault.endswith('+') else -.25
    if fault.startswith('guide'):
        y['z'] = tuple(x+bias for x in y['z'])
    else:
        y['raw'] = tuple(tuple((drive, compression-bias) for drive, compression in frame)
                         for frame in y['raw'])
    return Observation(**y)


def run(mode='audit', smoke=False, verbose=False):
    sensors = load('sensors')
    require(set(sensors) == set(KEYS), 'incomplete panel')
    scores, calls = Counter(), Counter()
    max_delta = max_metric = 0.
    if mode != 'audit':
        from physics import Rig
        sim = load('physics')
        require(set(sim['worlds']) == set(KEYS), 'incomplete physics')
    if mode == 'candidate':
        from candidate import decide
        rules = ('candidate',)
    else:
        rules = RULES
        expected = load('expected')
        require(set(expected) == set(KEYS), 'incomplete reference')
    for key in KEYS:
        specimen, scale, world = key.split('/')
        if smoke and specimen not in ('d-01-healthy','e2-06-stiffness'):
            continue
        if mode != 'audit':
            rig = Rig(sim['xml'][specimen], sim['worlds'][key], int(scale))
        cache = {}
        group = (scale,world)
        for fault in FAULTS:
            obs = observe(sensors[key], fault)
            calls[group] += 1
            passed = {}
            for rule in rules:
                delta = validate(decide(obs) if mode == 'candidate' else choose(obs,rule), obs.position)
                where = key + '/' + fault + '/' + rule
                if mode != 'candidate':
                    old = expected[key][fault][rule]
                    error = max(abs(a-b) for a,b in zip(delta,old['delta']))
                    require(error <= 1e-9, 'action mismatch ' + where + ' ' + str(error))
                    max_delta = max(max_delta,error)
                if mode == 'audit':
                    result = old
                    require(result['ok'] == (result['error'] <= .15 and result['peak'] <= .8),
                            'unexpected archived safety failure ' + where)
                else:
                    if delta not in cache:
                        cache[delta] = rig.run(obs.position,delta)
                        scores['integrations'] += 1
                    result = cache[delta]
                    if mode == 'simulate':
                        require(result['ok']==old['ok'], 'outcome mismatch ' + where)
                        for metric in ('error','peak','path'):
                            diff = abs(result[metric]-old[metric])
                            require(diff<=1e-6, f'{metric} mismatch {where} ({diff})')
                            max_metric = max(max_metric,diff)
                passed[rule] = result['ok']
                scores[group,rule] += int(result['ok'])
                scores[group,fault,rule] += int(result['ok'])
                if verbose:
                    print(json.dumps(dict(case=key,fault=fault,rule=rule,delta_mm=delta,**result),
                                     allow_nan=False),file=sys.stderr)
            if mode != 'candidate':
                scores[group,'rescued'] += int(passed['symmetric'] and not passed['relative'])
                scores[group,'lost'] += int(passed['relative'] and not passed['symmetric'])
    for group,n in sorted(calls.items()):
        print('step=' + str(.25/int(group[0])) + 'ms',group[1], 'n='+str(n),
              *(f'{m}={scores[group,m]}' for m in rules))
        for fault in FAULTS:
            print(' ',fault,*(f'{m}={scores[group,fault,m]}' for m in rules))
        if mode != 'candidate':
            print('  symmetric vs relative: rescued',scores[group,'rescued'],'lost',scores[group,'lost'])
    print('mode:',mode,'smoke' if smoke else 'full','actions:',sum(calls.values())*len(rules),
          'physical rollouts:',scores['integrations'])
    if mode!='candidate':
        print('max action deviation (mm):',max_delta)
    if mode=='simulate':
        print('max numerical deviation across mm and degrees:',max_metric)
    return scores


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('audit','simulate','candidate'),default='audit',nargs='?')
    parser.add_argument('--smoke',action='store_true',help='two fixed examples, both integration rates')
    parser.add_argument('--verbose',action='store_true',help='write per-action JSON lines to stderr')
    args=parser.parse_args()
    try:
        run(args.mode,args.smoke,args.verbose)
    except (ValueError,RuntimeError,KeyError,ImportError,OSError) as exc:
        raise SystemExit(f'FAILED: {exc}') from exc
