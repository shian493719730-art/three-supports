# Three Supports

[中文答题](README.zh-CN.md) · [Reproduce the experiment](CONTRIBUTING.md) · [Protocol](PROTOCOL.md) · [Use and provenance](NOTICE.md)

**Research preview 0.1.6** · Synthetic observations · Offline MuJoCo replay

## When should a robot trust a change in its own body?

**[Can a better score cost a previous success?](PRESERVE.md)** One move passes two of three possible loads but loses the case our baseline could handle. A fifth move keeps that success. [Can you keep the left-hand pass and add a second?](PRESERVE.md#try-another-move).

**[How much is one bit worth?](POSITION.md)** A fixture will press on the left or the right. With four moves, 88 pairs required different choices. Two extra moves reduced that to 28 in the no-new-wear group. [Try to break the bound by adding a move](CONTRIBUTING.md#test-one-bit).

Three springs support a plate. A motion sensor jumps for 5 ms. It could be a bad reading. It could also be the only useful trace of a spring giving way. The robot has one move left.

**[Download the experiment](https://github.com/shian493719730-art/three-supports/archive/refs/heads/main.zip)** · Unzip and open `memory.html` in a browser. It works offline in English and Chinese. No Python required. Or [choose a move below](#pick-a-move) without downloading anything.

![One versus two consecutive readings. With a single pulse, passes rise from 50.57% to 100% without new wear and fall from 86.85% to 75.29% with softer springs.](memory.svg)

Requiring two consecutive readings recovered **18,980** decisions without new wear. With softer springs it recovered **2** and lost **4,442**. Each group reuses 48 simulated assemblies across 38,400 scoring combinations.

**What the totals hide.** The gains occurred under negative final sensor bias and the losses under positive bias. When we matched the assembly, starting condition, pulse and bias, **zero** pairs flipped from a strict win to a strict loss across the two mechanical conditions. [Explore the evidence](MEMORY.md) · [Propose a test](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md)

**[Try the order puzzle](ORDER.md)** · Only two readings cross the threshold. Reverse the middle window and the robot still passes. Shuffle the same readings and it passes in just 4% of orders. Can you work out why?

## Pick a move

Three spring-loaded supports hold a plate. You have **one correction** left. Each support point must finish within **0.15 mm of 5.00 mm**. The plate also has to stay level within 0.8° and keep contact.

The supports report the same heights in both cases. Only the centre gauge reading changes. Which move would you choose each time? You can play without installing anything.

| Height (mm) | Case 1 | Case 2 |
|---|---:|---:|
| Support 1 | 4.7365 | 4.7365 |
| Support 2 | 4.8489 | 4.8489 |
| Support 3 | 4.6527 | 4.6527 |
| Centre gauge | **4.98** | **4.48** |

The three supports average **4.746 mm**. Both moves try to level the plate.

- **A · Wait for agreement.** Add a shared lift only if the average and the gauge are both below 4.85 mm. Use the smaller of the two requested lifts.
- **B · Split the difference.** Estimate the height halfway between the average and the gauge. Use that estimate to lift towards 5.00 mm.

These descriptions cover the two cases shown. Each actuator can move at most 0.4 mm.

<details>
<summary>Reveal both outcomes and the reason they differ</summary>

**B passes Case 1. A passes Case 2.** The table shows the largest absolute height error across the three support points. The limit is 0.15 mm.

| Rule | Case 1 (mm) | Case 2 (mm) |
|---|---:|---:|
| A · relative | 0.278637 fail | 0.027353 pass |
| B · symmetric | 0.141653 pass | 0.159943 fail |

In Case 1 the gauge looks close enough to the target. A levels the plate without adding a shared lift. B requests about 0.137 mm of shared lift and passes.

In Case 2 both readings indicate that the plate is low. A requests about 0.254 mm of shared lift. B requests about 0.387 mm before the individual corrections are limited. One actuator hits its 0.4 mm cap and the final error exceeds tolerance. This comparison alone cannot isolate the effect of the cap.

The physical state was identical. We changed the gauge bias from +0.25 to −0.25 mm. The controller cannot see these labels. We picked this example because the winning rule reverses. That happened in 5 of the 96 softer-spring states at each integration step size.

[Check these numbers with Python](CONTRIBUTING.md#check-the-opening-puzzle). The full policies also account for tilt, earlier motion and actuator limits.

</details>

**[Share your choices and one reason](https://github.com/shian493719730-art/three-supports/issues/new?template=observation.md)** · [Report a replay result](https://github.com/shian493719730-art/three-supports/issues/new?template=replication.md)

What might change your answer if all three local sensors shared the same bias? One sentence is enough. English and Chinese are both welcome.

## What changed in our runs

Each entry counts passes out of 384 paired interventions. The two integration step sizes, 0.25 ms and 0.125 ms, gave the same counts. Every condition includes a sensor bias.

| Rule | No new wear | Softer springs |
|---|---:|---:|
| Local heights · body | 193 | 175 |
| Centre on conflict · fuse | 193 | 175 |
| A · relative | 384 | 168 |
| B · symmetric | 384 | 176 |

With all three springs 20% softer, switching from A to B recovered **70** cases and lost **62** per step size. The net gain of eight hides the trade-off. B beat each one-sided rule by just one case.

We used 48 simulated assemblies with two starting conditions each. The paired cases and step sizes are correlated. All reference outcomes are visible. Generalisation to new assemblies and performance on hardware remain untested.

## Check the archive with Python alone

Run from the directory containing this file. The first command recomputes all 6,144 reference actions and counts the recorded outcomes. Expect `physical rollouts: 0`. The second tests whether two static interpretations can share a correction. The third runs the consistency tests.

```sh
python3 -B run.py audit
python3 -B intervals.py
python3 -B -m unittest test_replay
```

**Can two runs agree and both be wrong?** A shared height offset survives a rotation check. Run `python3 -B -S -m unittest -v test_height` for the absolute and rotation checks. The ray test skips without the physics packages. [What the checks measure](PROTOCOL.md#height-calibration).

## Replay the physics

We tested a fresh CPython 3.12 environment on macOS arm64. Installation needs access to the packages. Replay runs offline and requires no display. On macOS keep `/usr/sbin` on the executable search path.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B -m unittest -v test_height
python -B run.py simulate --smoke
python -B run.py simulate
```

Smoke mode compares 128 actions. The full run starts at the saved 1.02 s state, simulates to 2.12 s and compares pass/fail, height error, peak tilt and drive travel. The earlier motion and sensor samples are fixed. Identical actions from the same checkpoint share a rollout. Our CPython 3.12 run required 2,624 integrations for the 6,144 comparisons. To check your expected count without installing MuJoCo, run `python3 -B -S count_replays.py`. [Why the count can vary](POSITION.md#counting-replays). The [protocol](PROTOCOL.md) gives the tolerances.

## What is still open

A correction that works for both static height estimates can fail once springs and the plate move together. Try `python -B compare.py --example` in the physics environment. This policy passed only 165 of the 384 softer-spring interventions per step size. We kept the negative result for inspection.

The most useful next check is an independent replay on a second machine. [How to report a mismatch](CONTRIBUTING.md). The comparison script executes local Python code without a sandbox. Only run code you have reviewed. Do not connect this simulation to actuators.
