---
type: Experience
kind: fix
id: bev-e2e-multitask/unversioned+custom.multitask.r1/atlas-900-a3-ascend-910c/training/npu-side/hccl-float64-losses-cast
title: HCCL 不支持 float64 allreduce：train_step 聚合前 losses 统一 .float()
summary: train_step 聚合损失时 HCCL 报不支持 float64 allreduce → beve2e.py BEVMultiTaskE2E.train_step `losses = {k: v.float() if isinstance(v, torch.Tensor) else v for k, v in losses.items()}`（注释 "HCCL (NPU) does not support allreduce on float64, cast losses to float32"）；8 卡训练无通信报错。同族 float64 问题（算子侧 161002）见 bev-e2e-prelabel 泊车版 MinDim 条目。
model: bev-e2e-multitask
version: unversioned+custom.multitask.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: collective
status: verified
tags: [hccl, float64, allreduce, train-step]
stack_npu: Atlas 900 A3 / Ascend 910C（训练 4 卡 8 die）
stack_os: unknown
stack_python: unknown
stack_cann: unknown
stack_driver: unknown
stack_torch: "unknown（报错特征表明为 torch 2.6 行为）"
stack_torch_npu: unknown
stack_framework: 定制多任务 BEV 训练框架 + mx-driving 1.0.0
updated: 2026-12-22
---

## Context

- train_step 聚合损失时 HCCL 报不支持 float64 allreduce。

## Analysis

- 损失聚合链路存在 float64 张量，HCCL 通信域不支持该精度的 allreduce。

## Change

- beve2e.py BEVMultiTaskE2E.train_step：
  ```python
  losses = {k: v.float() if isinstance(v, torch.Tensor) else v for k, v in losses.items()}
  ```
  （注释 "HCCL (NPU) does not support allreduce on float64, cast losses to float32"）

## Verification

- 8 卡训练无通信报错。

## Limits

- float64 问题在算子侧的另一形态（aclnnMinDim 161002）见 bev-e2e-prelabel 泊车版 `../../../../../bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/npu-side/aclnnmindim-float64-161002.md`——根因同为双精度张量链路，上抛 fp32 的思路一致。

