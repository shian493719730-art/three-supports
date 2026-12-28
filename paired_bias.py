"""Post hoc check. Hold the final sensor bias fixed across the two mechanics."""
from collections import Counter
from memory import archive, longest, perturbations
from run import FAULTS, require


def compare_bias(data, scale):
    result = Counter()
    for key, (x, _, a) in data['cases'].items():
        if not key.endswith(f'/{scale}/base'):
            continue
        y, _, b = data['cases'][key.replace('/base', '/three')]
        for start, sign in perturbations(1):
            # Only a run of exactly one changes the selected gate between N=1 and N=2.
            diff = [longest(z, start, 1, sign) == 1 for z in (x, y)]
            for row, other in zip(a,b):
                f = row[0]
                require(f == other[0], 'misaligned sensor interventions')
                result[f,'n'] += 1
                gain = [int(change)*(int(r[4][0])-int(r[5][0]))
                        for r,change in zip((row,other),diff)]
                for w,g in zip(('base','three'),gain):
                    result[f,w,'saved'] += g > 0
                    result[f,w,'lost'] += g < 0
                result[f,'reversal'] += gain[0]*gain[1] < 0
    require(all(result[f,'n'] == 9600 for f in FAULTS), 'paired sample size')
    return result


if __name__ == '__main__':
    data = archive()
    print('Two consecutive samples vs one. Same assembly, initial setting, pulse and bias.')
    for scale in ('1','2'):
        t = compare_bias(data,scale)
        print(f'\n{.25/int(scale)} ms   pairs   base +/−    softer +/−    opposite signs')
        for f in FAULTS:
            print(f"{f:10} {t[f,'n']:5}   {t[f,'base','saved']:4}/{t[f,'base','lost']:<4}"
                  f"    {t[f,'three','saved']:4}/{t[f,'three','lost']:<4}    {t[f,'reversal']}")
