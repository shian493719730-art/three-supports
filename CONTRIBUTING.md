# Reproducing Three Supports

The first question is whether another machine produces the same outcomes. A report of a mismatch is as useful as a match. Please start with the unchanged files. See [use and provenance](NOTICE.md).

## A short replication report

Use the [README](README.md) to run the standard-library checks. With MuJoCo installed, run the smoke test before the full simulation. If you want to share a result, open a GitHub issue with the following information.

- Commit or archive version, OS family, CPU architecture, Python, NumPy and MuJoCo versions.
- The command you ran and the first stage that failed, if any.
- The four pass counts for each mechanical condition at both step sizes. Include recoveries and losses of `symmetric` against `relative`.
- For a mismatch, the first case, bias direction, policy and differing value. Remove local paths, account names, credentials and unrelated log lines.

There is no upload of test results. Please keep reports to observations and analysis. The project is not accepting executable submissions in this preview.

## Two opposite outcomes

At the 0.125 ms step, check the maximum absolute height error in these two archived trials. The limit is 0.15 mm.

| Case | Bias | Relative error, mm | Symmetric error, mm |
|---|---|---:|---:|
| d-01-stiffness/2/three | guide+ | 0.300106 | 0.129646 |
| d-03-stiffness/2/three | guide- | 0.040453 | 0.152295 |

To inspect the records without installing anything, run this in the package directory.

```sh
python3 -B - <<'PY'
from run import load
table = load("expected")
for key, bias in [("d-01-stiffness/2/three", "guide+"),
                  ("d-03-stiffness/2/three", "guide-")]:
    for rule in ("relative", "symmetric"):
        row = table[key][bias][rule]
        print(key, bias, rule, round(row["error"], 6), row["ok"])
PY
```

For a physics check, use `python -B run.py simulate --verbose`. It prints each simulated result as a JSON line on standard error. Check the same two rows against the archive. The prefix and sampling history are frozen, so the test cannot detect faults in the original data collection.

## Understanding the comparison script

The observation contains ten earlier drive samples, 50 intermediate samples, 20 final drive/compression pairs per axis, tilt, centre readings and current setpoints. The policy returns three finite corrections in millimetres. Each magnitude must be at most 0.4 mm. Setpoints must stay in 0–12 mm and meet the rate bound in `policy.validate`. See the [protocol](PROTOCOL.md).

- `python -B compare.py` runs the unchanged hold-position policy in `candidate.py`.
- `python -B compare.py --example` runs the static rule in `least_motion.py`. For each axis it selects the smallest feasible correction when two interpretations agree on a range. Otherwise it requests a bounded midpoint correction. It preserves the hold command when the tilt check is ambiguous.
- In the JSON report, `1/three` and `2/three` refer to 0.25 ms and 0.125 ms with added wear. Each group includes four bias directions, travel, nonzero axes, and paired recoveries and losses against each baseline.

Only run trusted local code. The subprocess runs in a temporary directory without the answer file, but has the permissions of the local user. The observations are the intended policy input. The public case IDs, checkpoints and expected results would invalidate a blind test if used to choose actions.
