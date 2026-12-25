---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.driving.r1/atlas-900-a3-ascend-910c/training/cpu-side/spawn-start-method-npu
title: NPU 环境 fork 派生不安全，按后端分支切换 spawn/fork
summary: torch fork 派生在 torch_npu 已初始化的进程里复制 NPU 状态不安全导致 segfault；tools/train_e2e.py __main__ 按 is_npu_env() 分支 spawn/fork（GPU 侧保持 fork，大数据集内存考虑），数据集生成 NPU 分支串行 + workers_per_gpu=0。
model: bev-e2e-prelabel
version: unversioned+custom.driving.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: launcher
status: verified
tags: [spawn, fork, dataloader, segfault]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.0.RC 系"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: 2.1.0.post17
stack_framework: mmdet 2.28.1 + mmdet3d 1.0.0rc4 + mx-driving 1.0.0
updated: 2026-12-22
---

## Context

- BEV 行车 e2e（BEVMapPreLabelE2E）多进程数据加载在 NPU 环境下 segfault / pickle 序列化失败。

## Analysis

- torch multiprocessing 默认 fork；fork 派生进程在 torch_npu 已初始化的进程里复制 NPU 运行时状态不安全，触发 segfault。
- GPU 侧反而刻意用 fork：commit 644d109「修改为 fork 模式解决大数据集加载后内存问题」——fork 共享页省内存，spawn 不行。

## Change

- tools/train_e2e.py `__main__` 按后端分支：
  ```python
  if is_npu_env():
      torch.multiprocessing.set_start_method("spawn")
  else:
      torch.multiprocessing.set_start_method("fork")
  ```
- desay_map_dataset.py generate_data_infos 增加 NPU 分支串行处理；NPU config `workers_per_gpu=0`。

## Verification

- 8 卡 16 die bs=2 跑通；iter100 loss 146.91、4.266s/iter（data_time 2.614s）。

## Limits

- workers=0 是 spawn 下规避 pickle/内存问题的代价，data_time 占比过高；泊车版后续用 mmap 治理 + 多 worker 路线（见 `../../../../unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/mapannos-store-mmap.md`）。

