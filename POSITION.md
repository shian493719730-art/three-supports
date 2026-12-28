# When is one bit worth having?

[中文解读](#中文解读) · [Comparison script](position.py) · [Pass sets](position.tsv) · [Original protocol](PROTOCOL.md)

A robot has one correction left. A fixture will push down on the plate, either on the left or on the right. The force is the same. Up to the instant of the push, **every observation is identical** in the two trials. Can the robot pick one move that works in both?

## Try four moves

Each entry is the largest final height error in millimetres. The limit is 0.15 mm. Both trials meet the other mechanical checks for these moves. We selected this public example after comparing the results.

| Move | Assumption about the extra load | Left push | Right push |
|---|---|---:|---:|
| O | No compensation | 0.150688 | 0.160763 |
| C | Directly over the centre | 0.181421 | **0.070764** |
| L | 30 mm left | **0.092973** | 0.159172 |
| R | 30 mm right | 0.269885 | **0.017660** |

Only L passes on the left. C and R pass on the right. A controller limited to these moves can get at most one pass if it has to commit before learning the side. A reliable left/right signal lets it choose L or R and get both.

<details>
<summary>What if the robot could make a compromise?</summary>

We added two moves halfway between the assumed load positions. The physical pushes did not move.

| Move | Assumed position | Left push | Right push |
|---|---|---:|---:|
| A | 15 mm left | **0.137195** | **0.114970** |
| B | 15 mm right | 0.225651 | **0.026554** |

Move A lifts the second and third supports by 0.1570 and 0.1471 mm while lowering the first by 0.0341 mm. The same command passes both trials. The need for a cue in this example depended on which actions we offered the robot.

Find `d-04-stiffness/1/base` with bias `guide+` in [position.tsv](position.tsv). The left set is `LA` and the right set is `CRAB`. Only A is in both. A dash means that none of the six moves passed. Each letter in these columns denotes a passing **move**.

</details>

## How often does the answer change?

Each row uses 384 matched left/right pairs from 48 simulated assemblies, with two initial conditions and four sensor biases. We ran both time steps separately. Counts matched across step sizes. Multiple biases can generate the same command. The original command table required 9,692 integrations across both load sides and step sizes. [Check the count for your interpreter](#counting-replays). The extra two moves were an exploratory follow-up to the four-move result.

| Mechanical condition | Pairs where no move passes both but each side has a solution, four moves | Same test, six moves | Pairs that gained a shared solution |
|---|---:|---:|---:|
| No new wear | 88 | 28 | 60 |
| Three softer springs | 19 | 16 | 3 |

Even with six moves, 238 of the 384 softer-spring pairs have **no passing move on either side**. A perfect side cue alone cannot fix those failures within this menu.

### A bound any reader can check

For each row of the TSV let L and R be the sets of successful moves on each side, restricted to the menu under test.

- If they intersect, a single move can pass twice.
- If only one set is nonempty, the best possible result is one pass with or without the cue.
- If both are empty, neither approach can pass.
- If both are nonempty and disjoint, the cue raises the best possible result from one pass to two.

The **blind bound** lets an evaluator choose the best shared move with hindsight for each pair. The **informed bound** lets it choose separately for each side. Their difference is exactly the disjoint-pair count. A random move independent of the side cannot beat the blind bound in expectation when both sides have equal weight.

| Condition | Blind bound, four | Blind bound, six | Informed bound, either menu | Always C | Follow cue | Reversed cue |
|---|---:|---:|---:|---:|---:|---:|
| No new wear | 656 | 716 | 744 | 604 | 740 | 184 |
| Three softer springs | 209 | 212 | 228 | 175 | 227 | 95 |

The last three columns count actual passes out of 768 per step size. The cue is supplied explicitly before dispatch. Following it selects L for a left push and R for a right push. We did not train a detector or simulate a communication channel.

Following the cue recovered 136 passes and lost none against C without new wear. With softer springs it recovered 53 and lost one. The loss is `d-05-stiffness/1/three`, bias `guide-`, right push. The error was 0.150064 mm, just beyond the threshold. At the finer step it was 0.150030 mm. We retain the failure in both counts. The margin is too small for a confident hardware prediction.

## Counting replays

Run `python3 -B -S count_replays.py` in the unpacked directory. It reads the saved sensor observations, generates all commands and counts the distinct triples at each checkpoint. It does not call the physics engine. The two load sides have separate caches.

| Experiment | Comparisons | Expected integrations on CPython 3.9.6 | Expected integrations on CPython 3.12.16 |
|---|---:|---:|---:|
| Original four policies | 6,144 | 2,920 | 2,624 |
| Six moves, two load sides | 18,432 | 9,692 | 9,248 |

The cache uses exact tuple equality. [Python 3.12 changed how `sum` adds floats](https://docs.python.org/3.12/library/functions.html#sum). A tiny change in a calculated mean can make two commands identical or distinct. Replacing only the mean calculation with sequential addition on 3.12.16 recovered the 3.9.6 counts in our check. Both columns describe the same comparison grid. A lower integration count alone says nothing about controller quality. Report the interpreter version and compare the pass sets with `--replay`. The simulation dependencies were tested with 3.12, not installed for this 3.9 count.

## Reproduce it

From the unpacked directory, with standard Python only,

```sh
python3 -B -S position.py
python3 -B -S -m unittest test_position
```

The first command reads the supplied pass sets. The second checks all possible pairs of pass sets for each menu, the worked example and the panel counts. To integrate the physics, follow the [environment instructions](README.md#replay-the-physics) and run

```sh
python -B position.py --spot
python -B position.py --replay
```

The first command checks the worked example. The second recomputes the table and compares every pass set. It can take several minutes. Use `--generate` instead to write a new TSV to standard output. Keep the supplied table intact for comparison.

**Mechanics.** Each pair starts from the same 1.020 s checkpoint. A downward force of 0.45 N acts until 2.120 s. Its world-frame line of action stays 30 mm to either side of the plate’s centre of mass along x. This is an external wrench with y torque ±0.0135 N m. Mass and inertia stay fixed. The original command comes from `relative`. For an assumed offset d and support coordinate xᵢ in mm, we add the nominal static correction

```text
Fᵢ = (0.45 / 3) × (1 + 2 xᵢ d / 60²)  N
Δhᵢ = Fᵢ × (1/2 + 1/10)  mm
```

The two terms represent nominal spring and servo compliance. Each command keeps the original limits. See the [MuJoCo state description](https://mujoco.readthedocs.io/en/3.4.0/programming/simulation.html#state) and the [local implementation](position.py). No control rule gets the true stiffness, the stored score or the case ID.

## Try your own move

With the same simulation dependencies, send three corrections in millimetres to the simulator. The first command replays move A from the example. The second tries a constant command outside the six-move menu. The third applies that same command to every row.

```sh
python -B try_move.py -0.0341 0.1570 0.1471
python -B try_move.py 0.1125 0.07875 0.07875 --case d-01-healthy/1/base --bias guide+
python -B try_move.py 0.1125 0.07875 0.07875 --all
```

The bias labels describe the observations. Once you specify a fixed command, the bias has no effect on the physics. The `--all` check integrates each mechanical checkpoint twice, once per side, then reuses the two results across its four bias labels. A command outside the original limits is rejected.

We tried the second command **after** looking at a pair with no shared solution in the six-move menu. It passes both sides for that pair, with errors of 0.132344 and 0.138881 mm. Across the no-new-wear panel it resolves 8 of the remaining 28 split pairs, all on just two assemblies. As a constant action it passes 592/768 without new wear and **0/768 with softer springs** at each step size. The original tables above remain unchanged.

**Can one constant command resolve more split pairs?** In the sweep, `shared` counts all pairs your move passes on both sides. `resolved` counts only pairs that previously had two nonempty, disjoint pass sets. Report both wear conditions, including losses. [Share a check or counterexample](CONTRIBUTING.md#test-one-bit).

## 中文解读

**回放次数为什么不同？** 用 `python3 -B -S count_replays.py` 可只读传感记录，核对本机预计需要积分几次。原始四策略共比较 6,144 次，左右加载的六个动作共比较 18,432 次。同一起点、同一加载位置，三轴指令逐项完全相等时才共用一次积分。Python 3.12 改动了浮点求和方式，均值的末位差异可能改变共用次数。本机用 CPython 3.9.6 计算指令，预计分别积分 2,920 和 9,692 次。用 3.12.16 则是 2,624 和 9,248 次。核对成败仍要看完整回放，不能把少算几次当成控制能力提高。

机器人只能再调一次高度。夹具即将以同样的力向下压板，压在左边还是右边，事先的传感记录完全相同。能否找到一个动作，两边都过关？

本文第一张表给了四个动作。最大高度误差不得超过 0.15 毫米。左边只有 L 能过，右边 C 和 R 都能过。现在多给两个选择，分别假设压力落点在中心往左或往右 15 毫米的位置。实际施力位置仍为左右 30 毫米。试试展开上方折叠表。

在这道题里，动作 A 把第一个支点降低 0.0341 毫米，另外两点分别升高 0.1570 和 0.1471 毫米。左压和右压的误差分别为 0.137195 和 0.114970 毫米。**之前看似缺了一条消息，增加一个合适的动作就能解决。**

每个积分档分开计。无新增磨损时，384 对中原有 88 对需要根据左右选不同动作。增加两个折中选项后剩 28 对。三簧变软时从 19 对降至 16 对。更重要的是，软化后有 238 对在两边都没有一个合格选项。只把位置判断做得更准，也救不回它们。

上表的盲选上界允许事后知道两边的成绩，但要求同一对用同一个动作。知情上界允许两边分别选。它们的差值正是两边各有解、却没有共同解的对数。只在给定动作集合下成立。实际按预告选动作时，无新增磨损组通过 740/768，三簧变软组通过 227/768。若接反方向，只剩 184 和 95。预告是试验额外给的输入，机器人还没有自行识别施力方向。两档来自同一批 48 台仿真装配。

不装模拟器即可运行 `python3 -B -S position.py` 核对统计。装好依赖后，`python -B position.py --spot` 重跑例题，`--replay` 重跑两侧全部动作。用上方的 `try_move.py` 可以输入三个毫米数试两边，再加 `--all` 扫过全部起点。我们看过第一轮结果后试了一条固定指令，基础组剩余的 28 对互斥中又有 8 对两边都能通过，但只涉及两台装配。原样用在三簧变软组，768 项全败。欢迎尝试一条能解开更多互斥对的固定指令，附上两组结果。[参与办法](CONTRIBUTING.md#test-one-bit)。
