---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/npu-side/npu-api-generalization
title: autocast 设备类型/随机种子/显存统计 API 全量 NPU 化
summary: device.py get_autocast_device_type() 增加 "npu"；train_utils.py set_seeds 加 torch.npu.manual_seed_all；MemMeter 改用 torch.npu.max_memory_allocated/reset_peak_memory_stats，保证混合精度、复现与显存观测在 NPU 上生效。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: dtype
status: verified
tags: [autocast, manual-seed, memory-stats, api-generalization]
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

- EfficientSAM3 训练框架里 autocast 设备类型、随机种子、显存统计三处 API 默认只覆盖 CUDA。

## Analysis

- `torch.autocast(device_type="cuda")` 在 NPU 上不生效（device_type 不匹配）；`torch.cuda.manual_seed_all` 不影响 NPU 随机流；`torch.cuda.max_memory_allocated` 恒 0，显存观测失真。

## Change

- device.py：`get_autocast_device_type()` 增加 "npu" 分支。
- train_utils.py：`set_seeds` 增加 `torch.npu.manual_seed_all`。
- MemMeter：改用 `torch.npu.max_memory_allocated` / `torch.npu.reset_peak_memory_stats`。

## Verification

- S6 训练在 NPU 上正确进入混合精度、种子可控、显存统计有效（loss 对齐见 `hccl-backend-registration.md`）。

## Limits

- 三处 API 各自独立；同类 cuda-only API 在框架其他角落的残留需按此模式继续泛化。

