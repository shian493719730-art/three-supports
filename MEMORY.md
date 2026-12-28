# Can a short memory make a robot less reliable?

[中文解读](#中文解读) · [Try it offline](https://github.com/shian493719730-art/three-supports/archive/refs/heads/main.zip) · [Reproduce all counts](CONTRIBUTING.md#test-a-motion-rule) · [Protocol](PROTOCOL.md)

A plate is already in the air. The local sensors and the centre gauge disagree. A fleeting movement could be the only sign that the springs have softened. Or the reading itself might be wrong. Before seeing the scores, decide how many consecutive readings you would require to change the last correction.

Unzip the download and open `memory.html` in a browser. Start with one extra pulse. Look at a recovered case, switch the mechanics to softer springs, then look at a lost case. Now change the pulse to two samples. Does the same rule still protect the plate?

## The trade-off

One extra ±20 μm reading, 0.125 ms integration step. Each row uses the same 48 simulated assemblies. Counts are paired against the one-sample rule. Mean path includes the initial motion and all failures.

| Mechanics | One sample | Two in a row | Recovered | Lost | Mean total travel, mm |
|---|---:|---:|---:|---:|---:|
| No new wear | 19,420 | 38,400 | 18,980 | 0 | 21.0566 → 20.7179 |
| All springs 20% softer | 33,352 | 28,912 | 2 | 4,442 | 21.6560 → 21.5905 |

A two-sample rule filtered every false trigger in the first row. In the second row it also suppressed useful switches. The recoveries in the first row involve 48 assemblies. The losses in the second involve 42. A shorter mean path can accompany more failures.

## One assembly under a microscope

Use `d-01-healthy`, at 0.125 ms, with a −20 μm pulse at 725 ms. The longest run beyond the threshold was one sample in both traces. Each cell below reports the **largest final height error in mm**. The limit is 0.15 mm.

| Final local bias | No new wear, 1 → 2 | Softer springs, 1 → 2 |
|---|---:|---:|
| −0.25 mm | **0.254303 → 0.018150** | 0.034013 → 0.093556 |
| +0.25 mm | 0.018150 → 0.018150 | **0.034013 → 0.376056** |

The two bold cells come from **different bias signs**. Take the first row alone. The local reading is low and, without new wear, trusting it makes the robot lift too far. With softer springs, the same comparison changes the error but both moves pass. In the second row, conservative levelling misses the necessary lift with softer springs. A strict win on one side and a strict loss on the other never occur on the same row.

### Does that hold throughout the archive?

We asked this **after** seeing the aggregate scores. [The paired check](paired_bias.py) matches the assembly, initial setting, pulse time and sign, and final bias source and sign. It compares the two mechanical conditions at each integration step separately. A strict reversal requires that changing the rule turn a failure into a pass in one condition and a pass into a failure in the other.

| Final intervention | Matched pairs | No new wear, recovered / lost | Softer, recovered / lost | Strict reversals |
|---|---:|---:|---:|---:|
| Local − | 9,600 | 9,490 / 0 | 1 / 0 | 0 |
| Local + | 9,600 | 0 / 0 | 0 / 2,221 | 0 |
| Gauge − | 9,600 | 9,490 / 0 | 1 / 0 | 0 |
| Gauge + | 9,600 | 0 / 0 | 0 / 2,221 | 0 |

Thus the group averages move in opposite directions while **none of the 38,400 pairs** exhibits that strict reversal. Bias direction is hidden from the controller. The table is a diagnostic, never a routing rule.

## How the robot chooses

1. Average the three slider readings in each sample. Subtract the reference mean from the first ten settled samples. The next 70 readings are 5 ms apart. A positive or negative excursion must exceed the same threshold in the same direction for N consecutive readings. Returning inside the band or changing sign breaks the run. The exact threshold is [BOUND](policy.py), about 12.24 μm.
2. The last decision sees a single yes/no result. Computing that flag still requires a reference, direction and counter. All data are available at 1.02 s. Requiring two readings adds no waiting time in this replay.
3. With the flag off, use the existing relative policy. During disagreement it levels the plate and requires agreement before making a common lift. With the flag on, test a fixed physical hypothesis. Compare the mean local height and the centre gauge against the height predicted if **all springs had softened by 20%**. Trust the closer reading using the existing body or fuse policy. A tie keeps the relative policy.

Why this estimate? Suppose the plate started at 5 mm, mean drive position is x mm and the load stays constant. Approximate initial compression by x − 5. Reducing stiffness to 0.8 of its original value would multiply compression by 1/0.8. Predicted height is therefore **5 − (1/0.8 − 1)(x − 5)**. We approximate x by the mean over the final 20 samples. This deliberately uses a known design value in every condition, even when no wear occurred. It cannot identify an unknown spring constant.

The [scorer](memory.py) verifies both available actions against the public archive within 10⁻⁹ mm. A pulse perturbs observations of all three drives during the intermediate window only. Neither proposed correction uses those intermediate samples, so only the choice may change. We reuse the corresponding outcome. A rule that invents a new action or perturbs the dynamics would need fresh simulation.

## Look beyond the default

Pass counts below match at both integration steps. Keep the steps separate. “Always” consults the fixed estimate each time. “Never” always uses relative levelling. All groups include a final sensor bias.

| Mechanics | Pulse samples | Combinations | Always | 1 | 2 | 3 | 4 | 5 | Never |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No new wear | 0 | 384 | 194 | 384 | 384 | 384 | 384 | 384 | 384 |
| Softer | 0 | 384 | 334 | 330 | 290 | 222 | 170 | 168 | 168 |
| No new wear | 1 | 38,400 | 19,400 | 19,420 | 38,400 | 38,400 | 38,400 | 38,400 | 38,400 |
| Softer | 1 | 38,400 | 33,400 | 33,352 | 28,912 | 22,194 | 17,098 | 16,804 | 16,800 |
| No new wear | 2 | 37,632 | 19,012 | 19,012 | 19,052 | 37,632 | 37,632 | 37,632 | 37,632 |
| Softer | 2 | 37,632 | 32,732 | 32,638 | 32,208 | 21,952 | 17,024 | 16,578 | 16,464 |

Each condition uses 48 assemblies × 2 starting states × 4 final readout interventions. We enumerate both signs and every valid starting position in the 50 middle samples, giving 100 one-sample and 98 two-sample perturbations per observation. These are correlated rescoring combinations on a visible development set. Distributions in deployment could differ. No generalisation, real-time or hardware claim follows.

## What would change your mind?

Can information available **before the last correction** distinguish a brief mechanical signal from a bad reading? Predict a gain and a possible cost for your rule before evaluating it. [Describe a test in English or Chinese](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md). Specify which measurements would justify the switch. The case name, fault labels and scores are unavailable to a controller.

This question sits alongside [Bongard, Zykov and Lipson’s work on self-modelling](https://pubmed.ncbi.nlm.nih.gov/17110570/) and [Cully and colleagues’ experiments on adaptation after damage](https://pubmed.ncbi.nlm.nih.gov/26017452/). Here the body and possible responses are fixed. [Mozannar and Sontag](https://proceedings.mlr.press/v119/mozannar20b.html) study how to learn whether to defer to an expert. Our switching rule is hand specified. We make no claim of learning the body, learning to defer or outperforming those methods.

## 中文解读

机器人托着一块板，滑座读数跳了一下又恢复。它需要判断这次跳动值不值得改变最后一个动作。下载后解压，用浏览器打开 `memory.html`。先看单帧干扰下两帧规则挽回的例子，再切到三簧变软组，看它错过了什么。最后把干扰延长到两帧。

**怎么选动作？** 先取最初 10 帧的滑座平均位置作参照，再检查后面的 70 帧，每帧相隔 5 毫秒。连续 N 帧同向超出约 12.24 微米才触发。没触发时按相对高度调平。触发后，假设三簧刚度都降到原来的 80%，比较局部高度与中央读数，看哪个更靠近预测值。两者一样接近就维持原方案。最后一步只读一个“是或否”，前面仍要记住参照、方向和连续帧数。发令时间始终是 1.02 秒。

**估计从哪来？** 假设原板高为 5 毫米，滑座均值为 x 毫米，压缩量约为 x − 5。在相同载荷下，刚度降到原来的 0.8，压缩量就要乘 1/0.8。于是预测板高为 **5 − (1/0.8 − 1)(x − 5)**。这里用末段 20 帧估计 x。无论弹簧实际是否变软，算法都试同一个假设。它事先知道设计中的变软幅度。

**结果能说明什么？** 在 0.125 毫秒积分步长、单帧干扰下，改用连续两帧，无新增磨损组通过数从 19,420 升到 38,400。三簧变软组从 33,352 降到 28,912，其中挽回 2 项、丢失 4,442 项。两组平均全程路程都缩短了，路程包括失败和固定前段。把干扰改成两帧，无新增磨损组的通过数只剩 19,052 / 37,632。不能据此把两帧当作通用设置。

**为什么要拆开偏差看？** 上面第二张表固定了同一台装配、同一个初态和 725 毫秒处的负向干扰。左边获救时，局部高度偏低 0.25 毫米。右边失手时，局部高度偏高 0.25 毫米。这两个粗体结果并不在同一行。看到总分后我们追加了配对检查。把装配、初态、干扰位置和方向、末段偏差的来源和方向全部对齐，每档 38,400 对中，严格胜负反转 **0 对**。控制器看不到偏差标签。

**怎样反驳？** 只用发令前可见的观测，写出你愿意切换动作的条件，再说一项它可能挽回的错误和一项它可能造成的损失。可以[用中文写下想法](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md)。[复核命令](CONTRIBUTING.md#test-a-motion-rule)只需 Python 标准库。

所有结果都来自 48 台模拟装配上已有动作的反复计分。两档积分步长和多种干扰不能当作独立样本。这里没有重新训练模型、增加物理轨迹、做未知装配盲测或开展实机验证。
