---
type: Experience
kind: optimization
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/unique-rewrite-sort-cumsum
title: torch.unique 109ms×15=1636ms/iter：sort+diff+cumsum+scatter_add_ 重写消除
summary: torch.profiler 实测 aclnnUnique2 109ms/次 × 15 次 = 1636ms/iter（原实现还把 code[0].cpu() 搬去 CPU 计算更慢）；同族 int 输入 sort/argsort 回退 AICPU（`kernel [ArgSort] can not support dtype int32 or int64 on AiCore`）→ SerializedPooling 用 sort+diff+cumsum+scatter_add_ 重写、排序前 .float()；单步 3.4→1.8s/iter（1.9×），60ep 6.3h→3.3h。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: verified
tags: [unique, argsort, aicpu, profiling]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）+ mx-driving 1.0.0 + torch_scatter 2.1.2 + torch-geometric 2.7.0 + triton-ascend 3.2.0
updated: 2026-12-25
---

## Context

- torch.profiler 定位主步热点：SerializedPooling 里 torch.unique 极慢。

## Analysis

- aclnnUnique2 (torch.unique) 109ms/次 × 15 次 = 1636ms/iter（torch.profiler 实测；原记录"占总训练时间 18.5%"占比复算不成立——109ms×15≈1.6s，与 3.4s/iter 明显冲突，弃用占比表述）；原实现还把 `code[0].cpu()` 搬去 CPU 计算更慢。
- 同族问题：`Warning: kernel [ArgSort] can not support dtype int32 or int64 on AiCore`——int 输入 sort/argsort 回退 AICPU。

## Change

- SerializedPooling.forward 用 sort+diff+cumsum+scatter_add_ 重写消除 unique（利用 code 右移对齐、相同值同组）：
  ```python
  sorted_code_0, sort_indices_0 = torch.sort(code[0].float(), stable=True)
  # diff 找分组边界 → cluster_sorted = new_group.cumsum - 1 → counts.scatter_add_
  ```
- ptv3m1_base.py L425/L458（交付副本行号；原始记录所写 L514/L526 已漂移）：`torch.sort(cluster.float())` / `torch.argsort(code.float())`——排序前转 float 以避开 int 排序的 AICPU 回退。该写法依赖 code < 2^24 的取值假设（float32 尾数 24 位，同值转 float 后顺序不变）；位宽上界校验未随记录留存（交付副本亦零提及），复用前须校验 `code.max() < 2**24`，或改用 int 稳定排序并重测收益。

## Verification

- 性能实测（torch.profiler 微热点 + 端到端同口径对比）：单步 3.4→1.8s/iter（1.9×），60ep 6.3h→3.3h；after 侧有文档引用日志行佐证（Batch 1.702、均值 1.801s/iter），before 侧原始日志未归档，3.4 为原始记录值。
- 一致性：端到端单步加速 3.4 − 1.8 = 1.6 s/iter，与消去的 unique 路径实测 1636ms/iter 量级吻合，互为佐证。
- 正确性边界：loss 正常下降；未做逐层梯度对照，未做 mIoU 对照回归。证据级别：原始贡献者实测。

## Limits

- 正确性回归仅到 loss 曲线层面，无逐层梯度/mIoU 对照回归；正式评测前应补 mIoU 对照。
- 60ep 6.3h→3.3h 为原始记录对该轮合并的归属表述；该轮之外其他改动叠加的影响未在记录中排除，复用该端到端数字前需重放验证。
- `.float()` 写法依赖 `code.max() < 2**24` 的取值假设（见 Change），复用前必须校验该上界，或改用 int 稳定排序并重测收益。
- `torch.unique(torch_scatter.segment_csr)` 的 for 循环 fallback 仍慢，可用 scatter_reduce / mx_driving scatter_mean/scatter_max 再优化。
- mx_driving unique_voxel 为闭源算子无法改。
