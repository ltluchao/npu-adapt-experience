---
type: Experience
kind: optimization
id: bev-e2e-prelabel/unversioned+custom.infer-service.r1/atlas-900-a3-ascend-910c/inference/npu-side/mx-driving-explicit-replace-bevpool-v3
title: 模型仓显式替换 mx_driving Voxelization/SparseConvTensor 与 bev_pool_v2→v3
summary: lane_4dml_model model.patch 推理侧不走 patcher，直接 import mx_driving 的 Voxelization/SparseConvTensor/SparseSequential 静态替换 mmdet3d CUDA 扩展，并把 view_transformer 的 bev_pool_v2 升级为 mx_driving 高性能算子 bev_pool_v3（签名去 interval_starts/interval_lengths + feat.float()）。
model: bev-e2e-prelabel
version: unversioned+custom.infer-service.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: operator
status: verified
tags: [mx-driving, voxelization, sparse-conv, bev-pool-v3, view-transformer]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.5.0-a3"
stack_driver: unknown
stack_torch: "2.6.0+cpu"
stack_torch_npu: "2.6.0.post3"
stack_framework: 定制 BEV 预标注框架 + mmcv-full 1.7.2（上限 1.7.0→1.7.2 放宽）+ mx-driving
updated: 2026-12-22
---

## Context

- 训练交付用 `default_patcher` 运行时替换 mmdet3d CUDA 扩展（bev_pool/focal_loss/iou3d/nms/roi_align，见 driving 版条目）；推理交付（model.patch，定制预标注模型）选择静态显式替换，避免常驻服务的运行时开销与顺序问题。
- BEV 视角变换的 bev_pool_v2 聚合是整链热点。

## Analysis

- mx_driving 提供与 mmdet3d 同签名的 `Voxelization`、`SparseConvTensor`、`SparseSequential`，可静态替换 `mmdet3d.ops` 下的 CUDA 实现。
- DrivingSDK 的 `bev_pool_v3` 是 v2 的高性能重写：去掉 interval_starts/interval_lengths 两个参数（内部按 ranks 重排推导），输入特征需 `float()`。

## Change

- `mvx_two_stage`、sparse encoder/unet/parta2/sparse_block：`mmdet3d.ops.voxel.Voxelization` → `mx_driving` Voxelization；`mmdet3d.ops.spconv` 的 SparseConvTensor/SparseSequential → mx_driving 同名。
- `view_transformer.py`：`bev_pool_v2(depth, feat, ranks_…, interval_starts, interval_lengths, …)` → `bev_pool_v3(depth, feat.float(), ranks_depth, ranks_bev, ranks_d, ranks_bev_x, ranks_bev_y, ranks_d…, bev_feat_shape)`（去 interval 参数）。
- 同 patch 将 `beve2e.py` sensor2keyegos 的 float64 矩阵乘强制回 CPU 再 `.npu().float()`（NPU 不支持 float64 matmul，与泊车版 `../../../../unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/npu-side/aclnnmindim-float64-161002.md` 同族）。

## Verification

- infer_label / infer_vma / bev_lidarseg 三镜像装载 GPU 权重在 NPU 出结果。

## Limits

- bev_pool_v3 签名与 v2 不兼容，旧调用点需同步改参；替换后不再受 patcher 管理，升级 DrivingSDK 需回归。
- float64 matmul 回 CPU 是正确性折衷，热路径上会有设备往返开销。
