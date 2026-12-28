# Ways to help

**One sentence.** Try [the two cases](README.md#pick-a-move) or [中文题目](README.zh-CN.md). [Share a choice or counterexample](https://github.com/shian493719730-art/three-supports/issues/new?template=observation.md). Which reading would make you change your mind? No download is needed.

**One independent check.** Use the [replay instructions](README.md#replay-the-physics) on an unchanged copy. [Report a match, mismatch or installation problem](https://github.com/shian493719730-art/three-supports/issues/new?template=replication.md). Partial results help too.

Issues are public. Only post observations and analysis. Please omit credentials, personal details and machine paths. We do not accept executable submissions in this preview. See [use and provenance](NOTICE.md).

## Test one bit

Try [one load pair](POSITION.md) on paper, or run `python3 -B -S position.py` for a count check. For a physical replay, use the simulation dependencies and `python -B position.py --spot`. Try `python -B try_move.py 0.1125 0.07875 0.07875 --all` to check the same command on every pair. For the open question you may report a different single, bounded command as three numbers in mm, with both simulated errors, peak tilt, pass flags, bias, checkpoint, step size and commit. Please disclose if you picked it after inspecting results. A successful counterexample is useful even without a general policy. Use the [existing observation form](https://github.com/shian493719730-art/three-supports/issues/new?template=observation.md). Please send no executable files or private paths.

[中文题目](POSITION.md#中文解读)可以先手算。若找到同一个动作能让左右都过关，请附三轴指令、两边的高度误差、倾角峰值、判定、偏差条件、状态编号、积分步长及提交号。请说明是否看过结果后才挑选动作。公开反馈只需文字和数字。

## Test a motion rule

Open `memory.html` from the unzipped download. Try changing **one** setting and look at a lost case. Try to predict what will change before switching from a one-sample to a two-sample pulse. [Describe a rule or mismatch](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md) with the condition, rule, pulse, step size and example ID. A proposal can use the [available observations](PROTOCOL.md), including tilt. The fault, case name and outcomes are hidden from a controller.

To reproduce the numbers without a browser or MuJoCo, run in the project directory with Python 3.9 or later.

```sh
python3 -B memory.py --check
python3 -B memory.py
python3 -B paired_bias.py
python3 -B -m unittest test_replay test_memory
```

The first command rebuilds the embedded records in memory and checks them against the file. The second prints 84 scores. Add `--json` for counts by rule and assembly coverage. The third checks whether a strict win turns into a strict loss when only the mechanics change in the paired design. [Expected results and limits](MEMORY.md). These commands rescore known actions. To run the original dynamics, see [physics replay](README.md#replay-the-physics).

解压后打开 `memory.html`，选一个没有通过的例子。先预测干扰从一帧改为两帧会发生什么，再动手试。上面四条命令依次核对内嵌记录、重算 84 组结果、固定偏差做配对检查、运行测试。欢迎用中文[描述观察或反例](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md)，请只写公开数据和想法，勿贴私有路径或凭据。

## Test the role of order

The [order puzzle](ORDER.md) takes two readings from the public trace. Before running any code, predict the result of reversing the middle window. Then try a boundary case where the first sample of the fixed tail is also above threshold. Explain the change using [the existing observation form](https://github.com/shian493719730-art/three-supports/issues/new?template=memory.md). Please specify which samples you reordered.

```sh
python3 -B order.py
python3 -B -m unittest test_order test_memory test_replay
```

The score table separates rule changes from gains and losses. Run `python3 -B order.py --json` for integer numerators and denominators of the expected counts.

[顺序题](ORDER.md#中文解读)可直接手算。用上面两条命令可以复核全表和测试。若你找到了倒放后改变成败的情况，请写明中段末帧和固定末窗首帧的读数，以及哪些帧被调换了。

## Check the opening puzzle

Run this in the project directory with Python 3.9 or later. It reads the archived outcomes, checks both controller commands and counts the states where the two rules exchange wins as the gauge bias changes sign. It runs no physics.

```sh
python3 -B - <<'PY'
from run import load, observe
from policy import average, choose, level

records, sensors = load("expected"), load("sensors")
for scale in ("1", "2"):
    keys = [k for k in records if k.endswith("/" + scale + "/three")]
    flips = 0
    for key in keys:
        signs = []
        for fault in ("guide+", "guide-"):
            obs = observe(sensors[key], fault)
            row = records[key][fault]
            for rule in ("relative", "symmetric"):
                delta = choose(obs, rule)
                assert max(abs(a-b) for a,b in zip(delta, row[rule]["delta"])) <= 1e-9
            signs.append(int(row["symmetric"]["ok"]) - int(row["relative"]["ok"]))
            if key == "d-13-stiffness/2/three":
                print(fault, "local", level(obs), "gauge", round(average(obs.z), 4))
                for rule in ("relative", "symmetric"):
                    print(rule, round(row[rule]["error"], 6), row[rule]["ok"])
        flips += signs[0] * signs[1] == -1
    print(0.25 / int(scale), "ms", flips, "reversals in", len(keys), "states")
PY
```

Expect five reversals out of 96 states at each step size. The two rates test numerical sensitivity on the same assemblies. The opening example uses 0.125 ms. The printed labels describe the intervention for readers. They are never passed to the decision rule.

## Report a replication

Use the commands in the [README](README.md). An archive audit recomputes actions against stored outcomes. Only `simulate` runs the physics. A successful smoke test checks 128 actions. If you ran the full replay, include the pass counts for each condition at both step sizes, with recoveries and losses against `relative`. If something went wrong, give the first failing command or case and the differing value. [Open a report](https://github.com/shian493719730-art/three-supports/issues/new?template=replication.md).

## Two more examples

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
