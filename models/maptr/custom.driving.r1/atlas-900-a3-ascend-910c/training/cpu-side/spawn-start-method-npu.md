---
type: Experience
kind: fix
id: maptr/custom.driving.r1/atlas-900-a3-ascend-910c/training/cpu-side/spawn-start-method-npu
title: NPU 多进程数据加载崩溃时用单进程取数规避
summary: 多进程取数出现段错误或序列化失败时，串行生成数据并设置 workers_per_gpu=0。该组合完成了多卡验证，未单独验证 spawn 的作用。
model: maptr
version: custom.driving.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: launcher
status: verified
tags: [spawn, fork, dataloader, segfault, maptr, architecture-related, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.0.RC 系"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: 2.1.0.post17
stack_framework: mmdet 2.28.1 + mmdet3d 1.0.0rc4 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 行车地图预标注定制工程使用 MapTR 风格的地图预测头和 BEVDepth 系视角变换。与 MapTR 的关系为架构关联，未确认直接派生。
- BEV 行车 e2e多进程数据加载在 NPU 环境下 segfault / pickle 序列化失败。

## Analysis

- 多进程加载需要派生进程或序列化数据集。现有记录不能区分运行时状态继承与序列化问题。

## Change

- 在数据集构建阶段串行生成数据描述，将 NPU 配置设为 `workers_per_gpu=0`，由主进程加载数据。入口同时设置了 `spawn`，但该配置不派生 DataLoader worker。

## Verification

- 8 卡 16 die bs=2 跑通；iter100 loss 146.91、4.266s/iter（data_time 2.614s）。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。用于排查多进程加载路径，单进程可用不证明多进程问题已修复。
- workers=0 是 spawn 下规避 pickle/内存问题的代价，data_time 占比过高；泊车版后续用 mmap 治理 + 多 worker 路线（见 `../../../../custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/mapannos-store-mmap.md`）。

