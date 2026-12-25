---
type: Experience
kind: fix
id: bev-e2e-multitask/unversioned+custom.multitask.r1/atlas-900-a3-ascend-910c/training/npu-side/mx-driving-patcher-ops
title: mx-driving patcher 批量替换 bev_pool/focal_loss/iou3d/nms + 返回值包装
summary: CUDA 自定义扩展无法编译，mx-driving 与 mmdet3d 存在返回值/布局差异（mx Voxelization 4 返回值 vs mmdet3d 3；spconv 依赖 SparseModule._version=2 布局）→ train_e2e.py 在 mmcv/mmdet3d import 之前 `default_patcher.add(...); default_patcher.apply()`（Voxelization/OptimizerHooks/SigmoidFocalLoss）+ 包装类适配返回值 + MX_BEV_POOL_VERSION 选 v2/v3 + setup.py 条件跳过 CUDA 扩展。
model: bev-e2e-multitask
version: unversioned+custom.multitask.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: verified
tags: [mx-driving, patcher, bev-pool, voxelization]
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

- bev_pool/spconv/voxelize 算子在 NPU 缺失或布局不符。

## Analysis

- CUDA 自定义扩展无法编译；mx-driving 与 mmdet3d 存在返回值/权重布局差异：mx Voxelization 4 返回值 vs mmdet3d 3；spconv 依赖 SparseModule._version=2 布局。

## Change

- train_e2e.py（mmcv/mmdet3d import 之前）：
  ```python
  from mx_driving.patcher import default_patcher, Voxelization, OptimizerHooks, SigmoidFocalLoss
  default_patcher.add(...)
  default_patcher.apply()
  ```
- 包装类适配返回值差异；MX_BEV_POOL_VERSION 选择 bev_pool v2/v3；setup.py 条件跳过 CUDA 扩展编译。

## Verification

- 训练跑通（最终口径 loss@2961 GPU 51.5409 vs NPU 50.6297，NPU 2.984 s/iter vs GPU 3.210，NPU/GPU=1.075）。

## Limits

- 依赖 mx-driving 版本（master 1.0.0+8fe2883）。
- patcher 注册的 SigmoidFocalLoss 走 mx-driving 实现——后续 OD 交付发现其对合法输入 SIGSEGV（dn loss 路径复现），见 bevfusion-od-autolabel 的 `../../../../../bevfusion-od-autolabel/unversioned+custom.od-autolabel.r1/atlas-900-a3-ascend-910c/training/npu-side/sigmoid-focal-loss-oob-mte.md`；dn loss 启用时需警惕。

