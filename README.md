# Three Supports

[中文说明](README.zh-CN.md) · [Protocol](PROTOCOL.md) · [Reproduce a result](CONTRIBUTING.md) · [Use and provenance](NOTICE.md)

**Research preview 0.1.0** · Synthetic data · One control decision · Offline MuJoCo replay

Three spring-loaded actuators hold a plate. Their local sensors say the plate has sunk. A gauge at the centre disagrees. All three springs may also have softened. **How much should each actuator move if the controller cannot tell which reading to trust?**

This experiment holds the mechanical state fixed, changes which measurement is biased and in which direction, then scores one correction. It lets you count the failures a rule fixes **and the successes it breaks**. The controller receives only observations and setpoints. All reference outcomes are visible.

## What changed in our runs

Each cell counts passes out of 384 paired interventions at one integration step size. Both 0.25 ms and 0.125 ms produced these counts. Every row includes a sensor bias.

| Mechanical condition | Local heights `body` | Centre on conflict `fuse` | Separate tilt `relative` | Conditional midpoint `symmetric` |
|---|---:|---:|---:|---:|
| No additional spring change | 193 | 193 | 384 | 384 |
| All three springs soften by 20% | 175 | 175 | 168 | 176 |

With softer springs, moving from `relative` to `symmetric` recovered **70** cases and lost **62** per step size. The net gain of eight hides where the two rules fail. The midpoint rule beat each one-sided rule by just one case. [Inspect two opposite outcomes](CONTRIBUTING.md).

There are 48 simulated assemblies with two starting conditions each. Repeated interventions and numerical step sizes are correlated. These development results establish neither generalisation to new assemblies nor performance on hardware.

## Check the archive with Python alone

Run from the directory containing this file. The first command recomputes all 6,144 reference actions and counts the recorded outcomes. Expect `physical rollouts: 0`. The second tests whether two static interpretations can share a correction. The third runs the consistency tests.

```sh
python3 -B run.py audit
python3 -B intervals.py
python3 -B -m unittest test_replay
```

## Replay the physics

We tested a fresh CPython 3.12 environment on macOS arm64. Installation needs access to the packages. Replay runs offline and requires no display. On macOS keep `/usr/sbin` on the executable search path.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B run.py simulate --smoke
python -B run.py simulate
```

Smoke mode compares 128 actions. The full run starts at the saved 1.02 s state, simulates to 2.12 s and compares pass/fail, height error, peak tilt and drive travel. The earlier motion and sensor samples are fixed. Identical actions from the same checkpoint share a rollout. Our clean run required 2,624 integrations for the 6,144 comparisons. The [protocol](PROTOCOL.md) gives the tolerances.

## What is still open

A correction that works for both static height estimates can fail once springs and the plate move together. Try `python -B compare.py --example` in the physics environment. This policy passed only 165 of the 384 softer-spring interventions per step size. We kept the negative result for inspection.

The most useful next check is an independent replay on a second machine. [How to report a mismatch](CONTRIBUTING.md). The comparison script executes local Python code without a sandbox. Only run code you have reviewed. Do not connect this simulation to actuators.
