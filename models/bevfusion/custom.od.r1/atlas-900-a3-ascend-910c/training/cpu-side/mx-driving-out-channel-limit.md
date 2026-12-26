---
type: Experience
kind: fix
id: bevfusion/custom.od.r1/atlas-900-a3-ascend-910c/training/cpu-side/mx-driving-out-channel-limit
title: mx-driving branch_v7.2.RC1 稀疏卷积硬限 out_channel≤128：256 通道模型改用 master 分支
summary: 模型 SparseEncoder 稀疏卷积塔为 32→64→128→256 通道，mx-driving branch_v7.2.RC1 的 npu_sparse_conv3d 内核对 out_channel 硬限 ≤128，首跑报 `out_channel must less or equal than 128` → 改用 mx-driving master 分支（上限放宽；当时使用口径为 ≤1024 且 %8==0，并导出 SparseInverseConv3d/SparseConvolution）重新编译后消除；该镜像支撑后续两次 50000-iter 全量训练完整完成，报错未再出现。同批构建链其余问题见 `dockerfile-cann-build-chain.md`、`cann-compiler-version-cfg-symlink.md`。
model: bevfusion
version: custom.od.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [mx-driving, sparse-conv, out-channel, branch-selection, bevfusion, component-reuse, bevdepth]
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
- 模型 SparseEncoder 稀疏卷积塔通道 32→64→128→256；mx-driving 采用 branch_v7.2.RC1 时，镜像首跑报 `out_channel must less or equal than 128`。
- 报错原文与当时的先行方案（monkey-patch `SparseConvolution.forward`，按 ≤128 拆子卷积后拼接输出）留存于交付迁移指南（问题6）（文档引用留存）；后改用 master 分支作为终局修复。

## Analysis

- branch_v7.2.RC1 的 npu_sparse_conv3d 内核对 out_channel 有 128 的硬编码上限，不满足模型 256 通道稀疏卷积的需求。
- 改用 master 分支后 256 通道稀疏卷积可正常构建训练，并额外导出 SparseInverseConv3d / SparseConvolution；上限放宽的当时使用口径为 ≤1024 且通道数 %8==0（该口径无显式变更记录留存，复现时以实际编译约束为准）。

## Change

- mx-driving 由 branch_v7.2.RC1 改用 master 分支重新编译安装。
- 记录边界（对应"未 pin tag/commit 不可复现"的审查意见）：当时所用 master 分支的具体 revision 属内部仓库标识，按脱敏规范不可写入本仓库，且原始记录未留存可公开的 tag/commit 信息。复现时应以 mx-driving 实际发布的 tag/commit 锁定版本后重新构建验证，不可默认"当时 master"与后续 master 等价。

## Verification

- 改用 master 后 256 通道稀疏卷积可正常构建与训练，`out_channel must less or equal than 128` 未再出现。
- 该镜像支撑后续两次 50000-iter 全量训练完整完成（间接证据）。
- 记录边界：报错原文与 ≤128 拆分方案以交付迁移指南留存（文档引用留存）；未单独留存原始复现/回归日志归档。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。先核对稀疏卷积输出通道数和实际安装的 mx-driving 算子版本。
- master 分支当时的硬限使用口径为 ≤1024 且 %8==0（无显式变更记录留存）：通道数需做 8 对齐检查。
- 所用 revision 未公开留存（见 Change 记录边界），版本锁定需在复现时补齐。
- 同批拆分的两个独立根因另见：`dockerfile-cann-build-chain.md`（set_env.sh 未 source）、`cann-compiler-version-cfg-symlink.md`（version.cfg / READ_SYMLINK）。
