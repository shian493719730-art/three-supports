# Use and provenance

Three Supports 0.1.6 is a public research preview for inspection and replication. There is no general open-source licence for the code, synthetic records or simulator descriptions in this preview. No additional rights for commercial use or redistribution are granted here. GitHub's platform terms still apply.

## What is included

- Python code for replay, reference policies, diagnostics and tests, prepared with AI assistance.
- Synthetic sensor readings, simulation checkpoints and reference outcomes from project development runs. Scene geometry uses primitives declared in the included XML. Checksums are in [DATA.sha256](DATA.sha256).
- An offline page with a derived subset of the same observations and actions, an original result chart and a paired analysis. The synthetic pulses modify readings only. They add no new physical trajectories.
- [position.tsv](position.tsv) records pass sets from new left and right loading simulations using the same public checkpoints. Recreate them with [position.py](position.py). The original data files are unchanged.
- [no_force.tsv](no_force.tsv) lists passing moves without an extra push at those checkpoints. [preserve.py](preserve.py) regenerates it from the same public observations, archived outcomes and simulator inputs.
- A list of dependencies used for the optional physics replay. The package ships no third-party wheels, native libraries, third-party artwork, fonts, trained weights or external assets. Dependencies are obtained separately and remain subject to their respective terms.

The results describe simulation only. The reference run and the clean installation were performed on the same computer. Reproduction by an independent team, unattended grading of third-party programs and deployment on hardware have not been validated.

## 中文说明

本版供查阅和复核实验。代码、合成记录和仿真描述暂未采用通用开源许可，本文未额外授予商业使用或再分发权利。GitHub 平台条款仍然适用。代码编写和验证过程使用了 AI 辅助。第三方依赖需单独安装，遵循各自的许可。旧记录与全新安装的回放来自同一台电脑，尚待独立复现。

离线页面的记录和结果图来自同一批合成数据。人为加入的短时跳数只改变观测，没有生成额外物理轨迹。另附的左右施力实验从同一批公开状态重新运行物理模拟，所得通过集合单列在 position.tsv。相同状态下无额外施力时的通过集合收录于 no_force.tsv，可用 preserve.py 从本仓库资料重新生成。
