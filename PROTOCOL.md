# Protocol and evidence boundaries

## Scope

Two panels, d and e2, contain 24 simulated assemblies each. Each assembly has a nominal and a different initial stiffness condition. Thus 48 assemblies give 96 initial conditions. Each is paired with two mechanical states, four observation interventions and two integration rates. There are 384 mechanical checkpoints, 1,536 observation trials and 6,144 reference decisions. Treat the assembly as the grouping unit. Neither the rates nor the interventions are independent replications.

- At 120 ms the initial planner has observed the body. The lift lasts 400 ms. Its motion and the ensuing hold up to 1.02 s are fixed. The simulator stores prefix path, peak tilt and minimum lift load. Export requires a valid prefix with no contact loss or limit event.
- In `base` no new spring change occurs. In `three` all stiffnesses drop by 20% at 720, 770 or 820 ms. Two independent simulated ports measure the plate slope and central guide. The latter has a fixed uniform offset within ±0.02 mm, Gaussian noise with standard deviation 0.015 mm and 0.01 mm quantisation. Angle errors use ±0.01°, 0.02° and 0.01° respectively.
- Each trial biases either all three inferred local heights or the guide by ±0.25 mm in the final read window, never both. A positive local height shift is implemented by decreasing the compression observation. The mechanical state is identical across these four trials. No new clean condition is implied by the word base.
- A controller sees ten settled drive samples at 620–665 ms, 50 intermediate samples at 670–915 ms and 20 final drive/compression pairs, tilt samples and guide readings at 920–1015 ms, sampled every 5 ms. The current commanded positions are in metres. All other lengths in the interface are in millimetres.
- At 1.02 s the controller issues one three-axis correction. The simulator ramps it over 800 commands at 4 kHz using a squared sine, then holds until 2.12 s. Each axis stays in 0–12 mm with correction magnitude at most 0.4 mm and a common rate bound derived from the held command. Integration uses one or two substeps per command. No endpoint, case key or fault label is an argument to the policy.

## Scoring

The maximum absolute error at the three support coordinates must be at most 0.15 mm relative to a 5 mm lift. Tilt is bounded by 0.8° over the trajectory. Loss of contact, a joint limit event, invalid integration or missing lift load cannot score a success. Refusing to move is scored like any other action. Path is total absolute drive travel over the whole task sampled at 5 ms. It is not an energy measurement.

The standard-library audit recalculates the four action vectors, to within 1e-9 mm, and checks archived decisions. Every archived reference trajectory here passed the contact and joint checks. Full replay checks the physical state from the handoff onwards. Discrete decisions must agree, with absolute tolerances of 1e-6 mm for height error and path, and 1e-6 degrees for peak tilt. Full simulation does not regenerate the prior planner or sensor acquisition.

## Height calibration

The plate starts with its centre 105 mm above the reference plane. Its half-thickness is 5 mm. After a level 5 mm lift the centre is at 110 mm and the **underside** is at 105 mm. That is the surface the score uses. At the goal the three signed errors must be zero. A fixed offset in both runs would preserve rotation symmetry and still give the wrong score.

`python -B -m unittest -v test_height` checks flat and tilted fixtures, a half-turn and a deliberately mismatched rotation. With the pinned physics packages it also casts an upward ray through each actual pad location at all 384 archived handoffs. [MuJoCo's ray routine](https://mujoco.readthedocs.io/en/3.4.0/APIreference/APIfunctions.html#mju-raygeom) intersects the plate box alone. Each of the 1,152 distances, less the target height, must match the signed planar calculation within 1e-8 mm. A skipped ray test gives no evidence about the saved poses. This numerical tolerance is separate from the 0.15 mm task tolerance. Both methods share the same simulated pose. The check does not rerun the lift or calibrate a real sensor.

板中心的初始高度为 105 毫米，半厚度为 5 毫米。水平抬高 5 毫米后，板中心应在 110 毫米，评分用的板底应在 105 毫米。三处误差都应为零。两次都用错基准，旋转前后仍可能对得上。

安装指定物理依赖后，运行上面的命令。确认射线项显示 `ok`。测试从真实的仿真支点横纵坐标向上发射射线，只和板的盒状几何体求交。384 个交接姿态、每个 3 个位置，逐一比较两种算法的结果。数值核对容差为 1e-8 毫米，任务合格线仍为 0.15 毫米。两种算法使用同一个仿真姿态。跳过射线项时只完成了数学检查，不能据此声称复核了全部姿态。此检查不涉及实物标定。

## Policies

The four policies use tilt to compare local estimates projected to the plate centre. They can isolate one inconsistent support. Body trusts the resulting local heights. Fuse trusts the guide for the common component on large disagreement. Relative separates levelling from translation, and changes the common height only on concordant evidence during a conflict. Symmetric uses a midpoint during conflict when there is evidence of common drive motion. The time history test does not identify which port failed.

## Provenance and limitations

The three gzip files contain only synthetic development records. Sensors contains unshifted signals and setpoints. Physics contains the generated MuJoCo scene descriptions, mechanical parameters and numerical integration states. Expected contains historical commands and measurements. No held-out panel, trained weights, original app, API connection or user records are included. This is an offline test of one controller handoff, not a sealed contest, a complete physical robot, a training corpus or an independent replication. There is no hardware calibration, asynchronous device latency or assurance of a real-time deadline.
