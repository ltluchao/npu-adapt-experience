---
type: Experience
kind: fix
id: maptr/custom.parking.r1/atlas-900-a3-ascend-910c/training/npu-side/aclnnmindim-float64-161002
title: aclnnMinDim 161002：float64 张量链路逐点上抛 fp32
summary: `aclnnMinDim failed, error code is 161002`（NPU 算子不支持 float64/DT_DOUBLE）；get_downsampled_gt_depth 的 gt_depths 为 float64，view_transformer.py ~L1011/L1433 两处 .float()；同类 end2end_head.py cls/reg/yns_target、beve2e.py sensor2keyegos、bev_pool_v3 输入。loss 对齐 iter100 +0.7%、iter200 +0.3%、iter500 +7.2%。
model: maptr
version: custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: dtype
status: verified
tags: [float64, 161002, dt-double, view-transformer, maptr, architecture-related, bevdepth]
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
- BEV 泊车 e2e 训练报 `aclnnMinDim failed, error code is 161002`（算子不支持 float64 / DT_DOUBLE）。

## Analysis

- get_downsampled_gt_depth 的输入 gt_depths 是 float64；NPU 加速库 MinDim kernel 不支持双精度。同类 DT_DOUBLE 问题散布在目标/输入张量链路。

## Change

- mmdet3d/models/necks/view_transformer.py ~L1011/L1433 两处：`gt_depths = gt_depths.float()`。
- 同类处理：end2end_head.py ~L2201/3237/223 cls/reg/yns_target `.float()`；beve2e.py sensor2keyegos `.npu().float()`；bev_pool_v3 输入 `feat.float()`。

## Verification

- 报错消失；loss 对齐：iter100 44.29 vs GPU 44.00（+0.7%）、iter200 20.84 vs 20.78（+0.3%）、iter500 10.97 vs 10.23（+7.2%）。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。先检查触发算子的输入类型及精度要求，转换后应复核数值偏差。
- iter500 偏差 +7.2% 需持续观察（早期步偏差放大属常见现象，但未在本轮内收敛复核）。
- fp32 上抛是通用解法，对应算子仅此一处时也可改生成侧 dtype，但改动面更大。

