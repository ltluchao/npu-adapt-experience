---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/silent-exit-single-die-oom
title: 16die 进程静默消失（日志止于 Start Training）：推断单 die OOM，降 bs/grid 后跑通
summary: 16die 训练进程静默消失——日志止于 Start Training、无报错栈。推断为单 die HBM OOM（原始记录口径 bs 3/die + grid 0.03 峰值叠加；留存佐证日志为 bs64/grid0.04 另一口径，不能确证同一事件），未留存崩溃现场证据；降配 bs 32（2/die）+ grid 0.04 后训练跑通。根因未定位，作为待补证据线索收录（status: draft）。长跑 MTE 地址越界（有明确报错栈）另见 `mte-ddr-oom-fragmentation.md`。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: performance
status: draft
tags: [silent-exit, suspected-oom, batch-size]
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

- 16die 训练进程静默消失：日志止于 Start Training、无报错栈、无崩溃记录，训练无法继续。

## Analysis

- 推断为单 die HBM OOM：原始记录口径为当时配置 bs 3/die + grid 0.03，单 die 显存峰值叠加超限后进程被终止，日志随之截断。留存的 park 日志（bs64/grid0.04 口径）同样止于 Start Training 后静默消失，仅证明同类现象；与原始记录口径不一致，不能确证同一事件。
- 未留存崩溃现场（plog、驱动日志、npu-smi 快照）等直接证据，不能排除其他原因（如进程被外部终止）；"单 die OOM"仅为当前最优假设。

## Change

- 降配规避：bs 32（2/die）+ grid 0.04 后训练跑通。

## Verification

- 降配后训练跑通；原始记录未留存"静默消失是否再复现"的观察口径与时长。证据级别：原始贡献者实测（单次，根因未定位）。

## Limits

- 单 die OOM 为推断，未验证；status: draft 表示根因与证据尚待补充。若复现，先留存现场（plog / 驱动日志 / npu-smi 显存快照）再判因。
- 本条不涉及长跑 MTE 地址越界（有明确报错栈），那条经验见 `mte-ddr-oom-fragmentation.md`。
