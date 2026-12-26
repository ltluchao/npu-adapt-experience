---
type: Experience
kind: fix
id: bev-e2e-multitask/unversioned+custom.multitask.r1/atlas-900-a3-ascend-910c/training/npu-side/sparse-encoder-autocast-fp32
title: 稀疏塔 dtype mismatch：autocast(device_type="npu", enabled=False) 强制 FP32
summary: SparseEncoder 稀疏塔 dtype mismatch 断言——NPU aclnnToSparseV3 要求 features/weights 同 dtype，且 `torch.amp.autocast(device_type="cuda")` 在 NPU 上无效（混合精度静默不生效）→ bevfusion_sparse_encoder.py `with torch.amp.autocast(device_type="npu", enabled=False):` 禁 autocast 并 `.float()`；多任务 loss 收敛，相对 GPU 差 1.77%。fp16=dynamic 在本模型成功（OD 需固定 scale=8 形成对照）。
model: bev-e2e-multitask
version: unversioned+custom.multitask.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: dtype
status: verified
tags: [autocast, dtype, sparse-encoder, fp32]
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

- SparseEncoder 稀疏塔 dtype mismatch 断言 / 算子要求同 dtype。

## Analysis

- NPU aclnnToSparseV3 要求 features/weights 同 dtype；且 `torch.amp.autocast(device_type="cuda")` 在 NPU 上无效（device_type 未改时混合精度静默不生效，上下文行为与预期不一致）。

## Change

- bevfusion_sparse_encoder.py：
  ```python
  with torch.amp.autocast(device_type="npu", enabled=False):
  ```
  稀疏塔禁 autocast 并 `.float()`。

## Verification

- 多任务 NPU 训练 loss 收敛；同 iter loss 对比 loss@2961 GPU 51.5409 vs NPU 50.6297（相对差 1.77%）。

## Limits

- 该塔强制 FP32。
- 混精对照：本模型 config `fp16 = dict(loss_scale="dynamic")` 成功；bevfusion-od-autolabel 同栈却需固定 loss_scale=8（见其 `../../../../../bevfusion-od-autolabel/unversioned+custom.od-autolabel.r1/atlas-900-a3-ascend-910c/training/npu-side/fp16-loss-scale-fixed-eight.md`）——dynamic 与固定 scale 需逐模型验证，不可直接迁移。

