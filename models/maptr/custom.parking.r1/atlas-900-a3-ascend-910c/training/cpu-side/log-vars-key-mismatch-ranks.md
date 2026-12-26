---
type: Experience
kind: fix
id: maptr/custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/log-vars-key-mismatch-ranks
title: loss log variables are different across GPUs：tensor([0.0]) 判 False
summary: `if attr_loss:` 对 tensor([0.0]) 判 False——无正样本的 rank 不往 loss_map_attr_* 键集合加项，各 rank log_vars 键集合不一致。改为显式判断 None。
model: maptr
version: custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: collective
status: verified
tags: [log-vars, truthiness, multi-rank, maptr, architecture-related, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C（7 卡 14 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: unknown
stack_framework: mmdet3d 1.0.0rc4 + mmcv 1.5.2~1.8.0 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 泊车地图预标注定制工程使用 MapTR 风格的地图预测头和 BEVDepth 系视角变换。与 MapTR 的关系为架构关联，未确认直接派生。
- BEV 泊车 e2e 多卡训练报 `loss log variables are different across GPUs`。

## Analysis

- `if attr_loss:` 对 `tensor([0.0])` 判 False：无正样本的 rank 不往 loss_map_attr_* 键集合加项，各 rank 的 log_vars 键集合不一致，mmdet 的逐 rank 日志比较失败。

## Change

- 定位生成 `loss_map_attr_*` 的分支，搜索 `if attr_loss:`。`if attr_loss:` → `if attr_loss is not None`。

## Verification

- 修改后多卡训练不再报该错。同期还有日志键格式改动，未做单变量复验。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。适用于各 rank 需提交同一组损失键的训练流程，先区分零损失和缺失值。
- 原记录没有给出完整函数名，按上述键前缀和条件定位。对张量做真值判断的写法在项目其他位置可能残留；多 rank 键集合不一致类报错应优先排查条件分支。

