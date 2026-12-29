# Can the best move lose a case we already solved?

[中文解读](#中文解读) · [Count the outcomes](preserve.py) · [Try another move](#try-another-move)

A plate rests on three spring-loaded supports. The robot gets **one correction**. After it commits, a fixture may press on the left, press on the right, or leave the plate alone. Each possibility counts once. A move passes if it meets the [height, tilt and contact checks](PROTOCOL.md#scoring).

Imagine you are replacing a controller. Its current move C works when the fixture presses on the right. You want to cover as many of the three futures as you can **without losing that success**. Can you do both?

## One case you can solve by hand

Each cell gives the largest final height error in mm. Bold means the simulation passed. The limit is 0.15 mm. The robot sees the same sensor history in all three columns.

| Move | Left | Right | No extra force |
|---|---:|---:|---:|
| O · original correction | 0.173272 | 0.162339 | **0.081477** |
| C · allow for a central push | 0.207605 | **0.072339** | 0.171476 |
| L · allow for a left push | **0.119717** | 0.160177 | **0.142912** |
| R · allow for a right push | 0.295511 | **0.039265** | 0.259459 |

L is the only move that gets two passes. It loses the right push. Keeping that one success limits you to C or R, each with one pass.

Now add the two half-offset corrections from the [load position experiment](POSITION.md).

| Move | Left | Right | No extra force |
|---|---:|---:|---:|
| A · assume 15 mm left | 0.163659 | **0.116261** | **0.127492** |
| B · assume 15 mm right | 0.251556 | **0.030621** | 0.215465 |

A keeps the right push and adds the unforced case. **The best score is still two. What changed is which successes you can keep.** See `d-10-stiffness/1/base`, `guide+`. The second integration step size gives the same pass sets.

## Why two futures hid the problem

For a fixed history, let P(a) contain the futures where move a passes. Choose a baseline b from the same menu. We count three quantities in hindsight.

- **S**, the largest number of passes for a move that also passes every case in P(b).
- **B**, the largest number of passes for any one move.
- **U**, the number of futures with at least one passing move, allowing a different move for each future.

Then S ≤ B ≤ U. The gap B − S is the cost, in passes, of protecting all previous successes. U − B measures what choosing separately could add. A simulator can compute these bounds after seeing the answers. A robot still has to choose.

With **two equally counted futures** and binary outcomes, S always equals B. If a move covers both futures, choose it. Otherwise at most one pass is possible. A baseline with one pass already attains it. A baseline with zero puts no restrictions on the choice.

Three futures are enough to break the tie. A conflict requires a baseline with one success and a best move with two, where every two-pass move loses the baseline success. A different baseline, unequal costs or a different menu can change the answer.

## What happened across all groups?

C is the baseline here. Each row contains 384 groups of three futures, so the largest possible total is 1,152. The same counts and pass sets appeared at both 0.25 and 0.125 ms. Each step size checks the same scenarios.

| Springs | Moves | C passes | S | B | U | Groups with B > S |
|---|---|---:|---:|---:|---:|---:|
| No new wear | OCLR | 968 | 1,016 | 1,020 | 1,128 | 4 |
| No new wear | OCLRAB | 968 | 1,072 | 1,072 | 1,128 | 0 |
| Softer | OCLR | 310 | 370 | 372 | 400 | 2 |
| Softer | OCLRAB | 310 | 386 | 387 | 406 | 1 |

Four of the six original conflicts come from four sensor interventions on the **same assembly and starting condition**. The six groups span three assemblies out of 48. With O as baseline there are no conflicts in either menu. The script reports every baseline. These examples were selected after inspection. They show that a conflict can occur. Its prevalence outside this panel is unknown.

## Try another move

One case survived the expanded menu. Find `e2-11-stiffness/1/three` with `local-`. C, L and A pass only on the left. R and B pass on the right and without the extra force. O passes only without the extra force.

**Can one legal command keep the left push and add either other success?** An answer would remove this conflict for that baseline. One command found by inspecting results is a counterexample to a claim about a menu. A general controller would need its own test.

From the unpacked preview, standard Python can check the counts and the small finite examples.

```sh
python3 -B -S preserve.py
python3 -B -S -m unittest -v test_preserve
```

With the [physics dependencies](README.md#replay-the-physics), replay the worked examples or supply three actuator corrections in mm. The last command tries zero additional actuator motion. Replace the numbers to test another command. All commands are simulated.

```sh
python -B preserve.py --spot
python -B preserve.py --try-move 0 0 0
```

To [report an observation](https://github.com/shian493719730-art/three-supports/issues/new?template=observation.md), include the three numbers, checkpoint and bias, all three outcomes at both step sizes, commit, and whether you inspected the results first. A failed attempt with its limiting error is useful too.

## Where the data come from

[Left and right](position.tsv) add 0.45 N at −30 and +30 mm relative to the centre of mass. [No extra force](no_force.tsv) leaves the saved external wrench at zero. Gravity, the plate and its weight remain. In each group the physical checkpoint, observation, measurement intervention and available moves match across all three futures. The six letters name candidate compensations. The robot commits before learning what the fixture will do.

```sh
python -B position.py --replay
python -B preserve.py --replay
```

The first checks both loaded columns. The second checks the third. To generate the third table separately, use `python -B preserve.py --generate > new.tsv`. The unforced replay reuses a stored outcome only for the exact same command at the same checkpoint. It also caches identical commands across sensor interventions within that checkpoint. On our CPython 3.12 run, 9,216 entries required 4,232 new integrations and 4,984 cache hits. The count of identical commands can depend on the interpreter. Compare the pass sets. Both runs use public synthetic checkpoints. External reproduction and hardware behaviour remain open.

## 中文解读

三根支点托着同一块板。机器人只能调一次。等它选完，外部装置才可能左压、右压，或者不额外施力。三种情况各算一分。没有额外施力时，板的自重和重力仍然存在。

看第一张表。旧动作 C 能保住右压。四个动作里，只有 L 能拿两分，代价是丢掉右压。如果右压必须保住，最高只能得一分。再加上两个折中动作，A 可以同时保住右压和不加压。**最高分仍然是两分，但现在可以保住旧成绩。**

为什么之前只有两种情况时看不出来？只要有一个动作两边都能过，选它就够了。否则最高一分。旧动作能拿一分就已经并列最好，拿零分又没有需要保住的成功。这个推理依赖等权和二元判定。

表中 S 是保住全部旧成功时的最高分，B 是允许丢掉旧成功时选一个动作的最高分，U 是知道每种结果后分别选动作的上限。三个数都由事后答案计算。真实控制器需要在结果揭晓前做决定。

以 C 为基准，四个动作时有六组冲突，其中四组是同一套装配、同一起始状态的不同测量干预。加上两个折中动作后还剩一组。改用 O 作基准后，两套菜单都没有冲突。两档积分是在检查同一批条件，不能重复计数。

**可以亲自挑战最后一组。** 在 `e2-11-stiffness/1/three`、`local-` 中，现有六个动作都无法保住左压的同时再多过一种情况。按上面的 `--try-move` 命令输入三个推杆的修正量，单位毫米。请在两档精度下都核对三种结果，并注明是否事先看过答案。这里只讨论给定动作集合的限制，未证明其他合法动作也无法解决。
