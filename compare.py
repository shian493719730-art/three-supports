"""Run a trusted local entry through the same physics, then read the paired reference."""
import argparse
import json
import math
import statistics
import subprocess
import sys
import shutil
import tempfile
from pathlib import Path

from intervals import intervals
from policy import RULES, validate
from run import ROOT, KEYS, FAULTS, load, observe, require


def compare(stream):
    expected, sensors = load('expected'), load('sensors')
    rows = {}
    for line in stream:
        trial=json.loads(line)
        k,f=trial['case'],trial['fault']
        require(trial['rule']=='candidate' and k in sensors and f in FAULTS, 'unexpected result')
        require((k,f) not in rows, 'duplicate result')
        require(type(trial['ok']) is bool,'bad status')
        require(all(math.isfinite(trial[m]) and trial[m]>=0 for m in ('path','error','peak')),
                'invalid measurement')
        require(not trial['ok'] or (trial['error']<=.15 and trial['peak']<=.8), 'invalid pass')
        o=observe(sensors[k],f)
        validate(trial['delta_mm'],o.position)
        rows[k,f]=trial,intervals(o)[0]=='fits',expected[k][f]
    require(set(rows)=={(k,f) for k in KEYS for f in FAULTS}, 'incomplete run')
    result={}
    for scale in ('1','2'):
        for world in ('base','three'):
            groups={}
            for name in ('total',)+FAULTS:
                jobs=[v for (k,f),v in rows.items() if k.endswith('/'+scale+'/'+world)
                      and name in ('total',f)]
                groups[name]=dict(n=len(jobs),passed=sum(r['ok'] for r,_,_ in jobs),
                    path_mm=statistics.mean(r['path'] for r,_,_ in jobs),
                    axes=sum(abs(d)>1e-12 for r,_,_ in jobs for d in r['delta_mm']),
                    fits_but_failed=sum(fits and not r['ok'] for r,fits,_ in jobs),
                    passed_outside=sum(not fits and r['ok'] for r,fits,_ in jobs),
                    vs={m:dict(rescued=sum(r['ok'] and not old[m]['ok'] for r,_,old in jobs),
                               lost=sum(not r['ok'] and old[m]['ok'] for r,_,old in jobs))
                        for m in RULES})
            result[scale+'/'+world]=groups
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--example',action='store_true',help='use least_motion.py in place of candidate.py')
    args=parser.parse_args()
    # Keep the reference labels out of the working copy. This is not a sandbox.
    with tempfile.TemporaryDirectory(prefix='support-eval-') as temp:
        work=Path(temp)
        (work/'data').mkdir()
        for name in ('run.py','policy.py','physics.py','intervals.py','DATA.sha256',
                     'data/sensors.json.gz','data/physics.json.gz'):
            shutil.copyfile(ROOT/name,work/name)
        entry='least_motion.py' if args.example else 'candidate.py'
        shutil.copyfile(ROOT/entry,work/'candidate.py')
        argv=[sys.executable,'-B','run.py','candidate','--verbose']
        child=subprocess.run(argv,cwd=work,capture_output=True,text=True)
    if child.returncode:
        raise SystemExit(child.stderr[-1200:])
    print(json.dumps(compare(child.stderr.splitlines()),allow_nan=False,indent=2))


if __name__=='__main__':
    main()
