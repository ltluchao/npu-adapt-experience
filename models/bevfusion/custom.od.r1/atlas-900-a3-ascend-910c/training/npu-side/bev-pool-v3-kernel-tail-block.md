---
type: Experience
kind: fix
id: bevfusion/custom.od.r1/atlas-900-a3-ascend-910c/training/npu-side/bev-pool-v3-kernel-tail-block
title: npu_bev_pool_v3 尾块越界：DataCopyPad + tailRankNum 预取修复 DrivingSDK kernel
summary: SFL 修复后 iter 31015 仍 507035 崩于 npu_bev_pool_v3（EZ9999 MTE DDR address out of range，概率性：崩溃 batch resume 100 iter 不复现）；根因 DrivingSDK kernel 尾块越界——①AlignUp(tailRankNum,32) 越界读 ②ping-pong 预取对尾任务按 avgRankNum(1024) 预读命中未映射页 → bev_pool_v3.cpp DataCopy→DataCopyPad + 尾任务预取改 tailRankNum_；7 种尾任务×3 iter 一致、13,685,133×50 次 fwd+bwd 压测无崩。
model: bevfusion
version: custom.od.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: verified
tags: [bev-pool-v3, kernel, tail-block, datacopypad, bevfusion, component-reuse, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.6.0+cpu（GPU 基线 PyTorch 2.1.0a0 CUDA12.1）"
stack_torch_npu: "2.6.0.post5"
stack_framework: mmdet 2.28.2 + mmcv-full 1.7.2（FORCE_NPU=1 源码编译）+ mx-driving（含 kernel 修复版）+ spconv shim
updated: 2026-12-26
---

## Context

- 目标检测训练使用定制检测工程，复用了 BEVFusion 系稀疏编码与融合组件，以及 BEVDepth 系视角变换。
- SFL 修复后 iter 31015 仍报 507035，崩点 npu_bev_pool_v3（`EZ9999 MTE DDR address out of range`）；概率性出现——崩溃 batch resume 100 iter 不复现。

## Analysis

- DrivingSDK kernel 尾块越界：①AlignUp(tailRankNum,32) 对齐后越界读；②ping-pong 预取对尾任务按 avgRankNum(1024) 预读，是否命中未映射页取决于分配器——所以概率性复现。

## Change

- bev_pool_v3.cpp：DataCopy → DataCopyPad（pad 参数 {1, actualRankNum*sizeof(float), 0, 0, 0}）；预取最后任务改用 tailRankNum_；顺带 unique_voxel COEF 49→65、avgPts_ *3→*4。

## Verification

- 7 种尾任务 × 3 iter 输出一致；N=13,685,133 × 50 次 fwd+bwd 压测无崩；31000→50000 续训 10.3h 零崩。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。仅在相同内核和尾块划分逻辑下参考，复验需覆盖非整块输入。
- kernel 级定位必须打穿 /root/ascend/log/debug/plog/（非 run/plog）。

