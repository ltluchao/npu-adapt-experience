---
type: Experience
kind: fix
id: maptr/custom.driving.r1/atlas-900-a3-ascend-910c/training/npu-side/mmdet3d-cuda-ext-degradation
title: mmdet3d CUDA 扩展不可编译：导入降级 + default_patcher 算子替换
summary: NPU 无 CUDA 工具链，mmdet3d 内置 CUDA 算子编译被跳过后导入断裂；setup.py is_npu_env() 跳过 CUDA ext，ops 全 try/except 降级 None，入口 transfer_to_npu + mx-driving default_patcher.apply() 替换 bev_pool/focal_loss/iou3d/nms/roi_align；最终 loss GPU 0.5872 vs NPU 0.6042（2.89%），GPU/NPU=1.12。
model: maptr
version: custom.driving.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: verified
tags: [mmdet3d, cuda-ext, mx-driving, patcher, maptr, architecture-related, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.0.RC 系"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: 2.1.0.post17
stack_framework: mmdet 2.28.1 + mmdet3d 1.0.0rc4 + mmcv-full 1.7.2 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 行车地图预标注定制工程使用 MapTR 风格的地图预测头和 BEVDepth 系视角变换。与 MapTR 的关系为架构关联，未确认直接派生。
- BEV 行车 e2e 是 mmdet3d 1.0.0rc4 插件式工程，依赖 ops/spconv、ops/voxel、bev_pool_v2 等 CUDA 自定义扩展。

## Analysis

- NPU 无 CUDA 工具链，扩展编译被跳过后 `ImportError: No module named 'mmdet3d.ops.xxx'` 导入链断裂；bev_pool/focal_loss/iou3d/nms/roi_align 需要等价的 NPU 实现。

## Change

- setup.py 加 `is_npu_env()`（import torch_npu 或查 ASCEND_HOME_PATH）跳过 CUDA ext 编译。
- ops/spconv、ops/voxel、detectors、backbones、middle_encoders、roi_heads 全部 try/except 导入降级 None（detectors 用 importlib 动态 _try_imports）。
- 入口 `from torch_npu.contrib import transfer_to_npu` + `from mx_driving.patcher import default_patcher; default_patcher.apply()`（bev_pool/focal_loss/iou3d/nms/roi_align 动态替换）。
- config `use_deformable_func=False`（deformable_aggregation 无 NPU 替代）。

## Verification

- 8 卡 16 die bs=2 训练跑通；最终 loss GPU 0.5872 vs NPU 0.6042（相对差 2.89%）；吞吐 GPU 1.18 s/iter vs NPU 1.05（GPU/NPU=1.12）。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。对照所用 MMDetection3D 的扩展导入路径，检查替代算子的输出契约。
- spconv 在该模型未实际使用，未迁移；voxelization/scatter_points 因无点云输入可不迁移。
- deformable_aggregation 无替代，功能裁剪关闭。

