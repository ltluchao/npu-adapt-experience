---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/log-vars-key-mismatch-ranks
title: loss log variables are different across GPUs：tensor([0.0]) 判 False
summary: `if attr_loss:` 对 tensor([0.0]) 判 False——无正样本的 rank 不往 loss_map_attr_* 键集合加项，各 rank log_vars 键集合不一致；~L3265 改 `is not None`；同文件 ~L3291 f-string 嵌套 bug 使 key 变字面量，需同批修。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: collective
status: verified
tags: [log-vars, truthiness, multi-rank, f-string]
stack_npu: Atlas 900 A3 / Ascend 910C（7 卡 14 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: unknown
stack_framework: mmdet3d 1.0.0rc4 + mmcv 1.5.2~1.8.0 + mx-driving 1.0.0
updated: 2026-12-22
---

## Context

- BEV 泊车 e2e 多卡训练报 `loss log variables are different across GPUs`。

## Analysis

- `if attr_loss:` 对 `tensor([0.0])` 判 False：无正样本的 rank 不往 loss_map_attr_* 键集合加项，各 rank 的 log_vars 键集合不一致，mmdet 的逐 rank 日志比较失败。
- 同文件 ~L3291 还有一处 f-string 嵌套 bug：`{f'f"{prefix}loss_line{suffix}"'}` 使 key 变成字面量字符串——同属「log_vars 键不一致」现象。

## Change

- ~L3265：`if attr_loss:` → `if attr_loss is not None`。
- ~L3291：`{f'f"{prefix}loss_line{suffix}"'}` → `f'{prefix}loss_line{suffix}'`。

## Verification

- 多卡训练不再报该错。

## Limits

- 对张量做真值判断的写法在项目其他位置可能残留；多 rank 键集合不一致类报错应优先排查条件分支。

