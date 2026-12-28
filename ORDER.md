# Would the robot notice if we played the readings backwards?

[中文解读](#中文解读) · [The original experiment](MEMORY.md) · [Check the numbers](#reproduce)

A plate rests on three springs. The robot has one move left. It will reconsider its usual levelling move if **two consecutive readings** cross the same threshold, either both high or both low.

Here is a real trace from the simulator. Of the 50 middle samples, only two cross the threshold of about +12.24 μm. The 20 samples that follow are all inside the band. There is no added pulse. We deliberately picked a case where the choice matters.

| Time, ms | 720 | 725 | 730 | 735 |
|---|---:|---:|---:|---:|
| Change from reference | Inside | **+12.93 μm** | **+14.93 μm** | Inside |

The two readings make the robot switch to the centre gauge. The largest final height error is **0.034013 mm**. Staying with relative levelling gives **0.376056 mm**. The limit is **0.15 mm**.

**Keep every value. Change only the order of those 50 samples.** What happens if you reverse them? If all orders are equally likely, what fraction pass?

<details>
<summary>See the answer and a boundary case</summary>

Reversal keeps the two high readings together. The robot still passes.

There are 50 × 49 / 2 = 1,225 pairs of positions for the two readings. Exactly 49 pairs are neighbours. The chance of a pass is **49 / 1,225 = 4%**. This is a fraction of possible orderings, not a probability of mechanical failure.

The boundary matters. Suppose the final two middle samples were [inside, high] and the fixed tail started [high, inside]. The original sequence has two adjacent highs at the join. Reverse the middle window alone and that pair disappears if the earlier samples were inside. Reversal can change a decision even though it preserves every internal adjacency.

</details>

The record is `d-01-healthy/2/three`, `local+`. Here `healthy` describes the initial setup. All three springs later soften. The final local readings have a positive offset. Those labels are for the reader only. [The regression test](test_order.py) checks the times, values, action and outcomes against the public data.

## Which part of the history matters?

We keep the first ten reference readings and the final twenty readings fixed. We inject any sensor error **before** reordering. The three alternatives to the original two-sample rule are as follows.

- **Reverse** the middle window, preserving internal neighbours.
- **Even first** uses zero-based indices 0, 2, …, 48, then 1, 3, …, 49. This separates adjacent readings but also creates new neighbours.
- **Uniform** gives every permutation of the 50 labelled middle samples equal weight. The column reports an exact expectation rounded for display. No sampling seed is needed.

| Mechanics | Pulse length | Combinations | Original | Reverse | Even first | Uniform, expected |
|---|---:|---:|---:|---:|---:|---:|
| No new wear | 0 | 384 | 384 | 384 | 384 | 384.00 |
| No new wear | 1 | 38,400 | 38,400 | 38,400 | 38,400 | 38,400.00 |
| No new wear | 2 | 37,632 | 19,052 | 19,052 | 37,632 | 36,888.80 |
| Softer springs | 0 | 384 | 290 | 290 | 224 | 178.19 |
| Softer springs | 1 | 38,400 | 28,912 | 28,912 | 22,684 | 18,466.36 |
| Softer springs | 2 | 37,632 | 32,208 | 32,208 | 22,378 | 19,206.65 |

Counts agree at 0.25 and 0.125 ms integration steps, shown once. The comparison reuses 48 assemblies. Each combination is a rescoring of previously verified commands. The middle samples affect the trigger only. We did not make the springs move backwards or run new trajectories.

**Why totals can mislead.** With a two-sample pulse, even-first recovered 18,580 outcomes without new wear and lost none. With softer springs, it recovered 14 and lost 9,844. Even without an added pulse, it lost 66 successes on the softer assemblies. Reversal changed zero flags throughout the archive. The one-sample rule is invariant to every permutation by construction.

The evidence shows that *adjacency* can change which correction works. This hand-written rule detects a pair on the same side of a threshold. There is no evidence here that it learned the direction of time. Artificial permutations can generate implausible sensor histories. These numbers cannot establish real-world performance.

## How the exact expectation works

Mark samples as high, low or inside. Count orders **without** an adjacent high pair or low pair. Start at the right edge of the middle window, keeping the first fixed tail sign as its neighbour. At each step choose any allowed sign, multiply by the number of remaining samples with that sign and recurse on one fewer sample. Reuse the count for each combination of remaining category sizes and right neighbour.

If the tail already contains a qualifying pair, every ordering triggers. Otherwise the fraction triggering is one minus the number of non-triggering orders divided by 50 factorial. The numerator for each outcome uses its two archived pass indicators. The calculation in [order.py](order.py) uses integer counts through aggregation. Travel is reported separately as a floating-point mean over the full task, including failures.

## Reproduce

From the unzipped [research preview](https://github.com/shian493719730-art/three-supports/archive/refs/heads/main.zip) use Python 3.9 or later. These checks work offline with the standard library.

```sh
python3 -B order.py
python3 -B order.py --json
python3 -B -m unittest test_order test_memory test_replay
```

Compare the two-sample rows to `python3 -B memory.py`. The JSON records passes, recoveries, losses, changed flags and mean full travel. A changed flag may produce an identical command. For uniform rows, the integer numerators and denominator are decimal strings, so other tools need not store 50 factorial in a floating-point number.

[Propose a counterexample](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md). Can you give two sequences that contain the same values and the same number of high pairs but call for different actions? Say which additional measurement you would need to judge them. Please use public examples only.

## 中文解读

机器人只剩一次调平机会。连续两帧都超过正阈值，或都低于负阈值，它才会改用另一种办法。案例 `d-01-healthy/2/three` 的末段局部读数偏高，三根弹簧在运行中变软。没有额外加入跳数。中间 50 帧中，只有 725 和 730 毫秒两帧越界，分别为 +12.93 和 +14.93 微米。最后 20 帧都没越界。

**把中间 50 帧倒放，机器人还能通过吗？** 能。两帧仍然相邻，机器人继续改用中央读数，最大终高误差 0.034013 毫米。若没有这次切换，误差为 0.376056 毫米，超过 0.15 毫米的上限。

**随机排列呢？** 两帧可以占据 1,225 对不同位置，其中 49 对相邻。这个例子中能通过的排列占 4%。这个数只描述等可能的排列，不能当作实际机器的成功率。若固定末段的第一帧也越界，中段与末段相接的地方就可能形成新的一对。因此倒放并不保证所有可能的输入都保持原判断。

**放到全部记录里看。** 两档积分各自核对。倒放中段，没有一次改变触发判断。若先读第 0、2、4…48 帧，再读第 1、3、5…49 帧，相邻关系被打破又重组。双帧干扰时，无新增磨损组挽回 18,580 项、丢失 0 项。三簧变软组挽回 14 项、丢失 9,844 项。连没有额外干扰的三簧组也丢失了 66 项。

**结论的边界。** 规则对相邻关系敏感。仅凭这些结果，不能说机器人理解了运动方向。这里固定初末两段，只改变中段读数呈现的顺序，没有重做物理轨迹。全部计分来自反复使用的 48 台模拟装配。上表最后一列把所有排列等权处理，用整数计数求出期望值，比随机抽几次顺序更容易复核。

[用 Python 核对](#reproduce) · [用中文提出反例](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md)
