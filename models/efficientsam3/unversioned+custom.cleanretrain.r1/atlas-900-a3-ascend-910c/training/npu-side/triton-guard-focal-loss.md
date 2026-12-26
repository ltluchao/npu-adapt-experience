---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/npu-side/triton-guard-focal-loss
title: Triton 顶层导入加守卫降级，focal loss 走纯 torch 路径
summary: sigmoid_focal_loss.py 顶层 import triton 在 NPU 环境失败；加 HAS_TRITON 守卫 + _TritonLangStub（constexpr/jit 占位装饰器），NPU 走 loss_fns.sigmoid_focal_loss(triton=False) 纯 torch 路径，S6 loss 与 GPU 对齐。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: verified
tags: [triton, focal-loss, fallback, guard]
stack_npu: Ascend 910 单卡（/dev/davinci0）
stack_os: Ubuntu 22.04 aarch64
stack_python: "3.11"
stack_cann: 8.5.0-a3
stack_driver: 26.0.rc1
stack_torch: "2.7.1"
stack_torch_npu: 2.7.1.post11
stack_framework: EfficientSAM3 定制训练框架 v3 (timm 1.0.31 / hydra-core 1.3.2)
updated: 2026-12-22
---

## Context

- EfficientSAM3 的 sigmoid_focal_loss 有 Triton kernel 加速路径，模块顶层 `import triton`。

## Analysis

- NPU 环境无可用 Triton（triton-ascend 未安装/不匹配）时顶层导入直接失败，拖垮整个模块 import 链。

## Change

- `HAS_TRITON` 守卫包住顶层导入；无 Triton 时装 `_TritonLangStub`（提供 constexpr、jit 占位装饰器），装饰器定义仍可被解析。
- 运行路径按守卫分支：NPU 走 `loss_fns.sigmoid_focal_loss(triton=False)` 纯 torch 实现。

## Verification

- S6 训练 loss 与 GPU 对齐（33.6 vs 33.24，见 `hccl-backend-registration.md`）。

## Limits

- 占位 stub 只保证装饰器语法可用，不能让 Triton kernel 在 NPU 执行；后续若装 triton-ascend 可移除降级。

