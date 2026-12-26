---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/inference/npu-side/pointops-torch-npu-bootstrap
title: pointops CUDA 扩展的纯 torch 替换库与推理入口 bootstrap
summary: PTv3 推理依赖自定义 pointops CUDA 扩展，NPU 无法编译 → 交付 pointops_torch_npu 纯 torch 实现替换库，以 monkey-patch 接管 pointops 命名空间；各推理入口统一固定 bootstrap 前缀（先设 TORCH_DEVICE_BACKEND_AUTOLOAD=0，再打补丁并初始化 NPU，最后才 import torch_npu），保证补丁先于任何 pointops 导入生效。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: operator
status: verified
tags: [pointops, custom-ops, monkey-patch, bootstrap]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.5.0-a3（gt_check/voxel/BEV lidarseg 交付 dockerfile 基镜像）"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: "2.1.0.post17"
stack_framework: Pointcept（定制）+ torch-geometric 2.7.0 + mmcv-full 1.7.2 + mmdet 2.28.1
updated: 2026-12-25
---

## Context

- OCC GT 校验交付、voxel GT 生成交付与 BEV lidarseg 推理共用 PTv3 主干，其注意力/池化调用自定义 `pointops` 算子（CUDA 扩展）。
- NPU 无法编译该 CUDA 扩展，直接 `import pointops` 失败。

## Analysis

- 根因单一：`pointops` 是 Pointcept 定制 CUDA 扩展，NPU 无法编译该扩展，直接 `import pointops` 失败。
- 处理方式：交付 `pointops_torch_npu/libs` 纯 torch 实现替换库，以 monkey-patch 方式接管 `pointops`/`pointops2.pointops` 命名空间，运算语义与 CUDA 版保持一致。
- 入口先设 `TORCH_DEVICE_BACKEND_AUTOLOAD=0` 属交付防御约定：该私有后端自动加载机制仅存在于 torch 2.5+，本推理栈（torch 2.1.0）上为无效项；替换库复用到 torch 2.6 训练栈时才实际生效，训练侧结论见 `../../training/cpu-side/torch26-backend-autoload-conflict.md`。

## Change

- GT 校验入口脚本、GT 生成入口脚本、lidarseg 推理入口脚本（各交付入口文件名随交付而定）头部固定 bootstrap 前缀：
  - `os.environ.setdefault("TORCH_DEVICE_BACKEND_AUTOLOAD", "0")`（在首次 `import torch` 之前执行）；
  - `sys.path.insert(...)` 指向 `pointops_torch_npu/libs`（各交付将替换库放入各自工作区，路径随部署而定）；
  - `from pointops_torch.patch import apply_torch_ops_patch, init_npu; apply_torch_ops_patch(); init_npu(device_id=0)`；
  - 之后再 `import torch_npu; transfer_to_npu()`。
- 替换库接管 12 个 pointops 算子（knn_query、grouping、interpolation、farthest_point_sampling、attention 系列、dot_prod 系列等），基于 Pointcept 提交 df369801 的原始实现移植。

## Verification

- GT 校验与 voxel GT 生成两条链路 NPU 推理跑通；voxel 交付 GPU vs NPU 输出对象级对比（2024 样本）：对象得分 MAE 0.004049（max 0.135702）、位置 MAE 0.0243 m（max 4.6565 m、std 0.1525）、尺度三轴 MAE 0.0136 m（max 2.8532 m）、偏航 MAE 0.001225 rad（0.07°，max 0.046009 rad / 2.64°）、速度 MAE 0.2646 m/s（max 2.6455 m/s）。
- 证据级别：原始贡献者实测；对比脚本与结果表的原始归档未留存（数字仅见原文档记录，出处待补）。

## Limits

- bootstrap 顺序敏感：patch 必须先于任何 `import pointops` 执行；`AUTOLOAD=0` 仅在 torch 2.5+ 栈上有实际作用，torch 2.1.0 推理栈上为防御性设置。
- libs 路径为交付机部署路径，复用需按各自工作区调整。
- torch 2.6 训练栈下该库与自动加载机制的交互未在推理侧复验，见训练侧经验。
