---
type: Experience
kind: fix
id: actpp/lerobot-0.6.2+custom.aloha.r1/atlas-900-a3-ascend-910c/training/cpu-side/npu-deterministic-backward-knob
title: cudnn.deterministic 对 NPU 无效，确定性训练开关需替换
summary: lerobot ACT 在 NPU 上设置 torch.backends.cudnn.deterministic 不产生确定性；替换为 torch.npu.enable_deterministic_with_backward(True) 并配合 use_deterministic_algorithms(warn_only=True)。
model: actpp
version: lerobot-0.6.2+custom.aloha.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: launcher
status: verified
tags: [deterministic, cudnn, torch-npu, reproducibility]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die 拓扑，单任务按卡用 2 die）
stack_os: Ubuntu 22.04 aarch64
stack_python: "3.12"
stack_cann: "9.0.0"
stack_driver: unknown
stack_torch: "2.7.1"
stack_torch_npu: 2.7.1.post8
stack_framework: lerobot 0.6.2
updated: 2026-12-22
---

## Context

- LeRobot ACT 训练从 GPU 迁移到 Atlas 900 A3 / Ascend 910C；复现参考运行要求逐点可比的训练过程。
- 原代码沿用 CUDA 习惯设置 `torch.backends.cudnn.deterministic = True`，在 NPU 上静默不生效，训练不具备确定性。

## Analysis

- `cudnn.deterministic` 只作用于 cuDNN 后端；NPU 的确定性由 torch_npu 的独立开关控制，两者互不替代。
- 仅打开 NPU 确定性开关时，个别未适配确定性实现的算子仍可能告警或非确定，需要全局兜底。

## Change

- 训练入口（lerobot_train.py）替换确定性开关：
  ```python
  # 替换 torch.backends.cudnn.deterministic = True
  torch.npu.enable_deterministic_with_backward(True)
  torch.use_deterministic_algorithms(True, warn_only=True)
  ```
- `warn_only=True` 让未适配算子只告警不中断训练；关闭该兜底会在个别算子上直接抛错。

## Verification

- 固定 seed（42/1000）短训后做开环评估，动作轨迹与 H800 参考运行可逐点对齐；配套数据顺序控制见 `episodeaware-sampler-deterministic-order.md`。
- 证据级别：原始交付实测（开环对齐通过），未单列残差数值。

## Limits

- 确定性模式会牺牲部分训练速度；吞吐敏感任务需单独评估。
- `warn_only` 下未适配算子仍可能引入非确定因素，逐点对齐依赖的场景应检查告警清单。
- 仅在 stack 所列版本验证；升级 CANN/torch_npu 后需重新确认开关行为。

