---
type: Experience
kind: fix
id: actpp/lerobot-0.6.2+custom.aloha.r1/atlas-900-a3-ascend-910c/inference/npu-side/autocast-device-type-npu
title: autocast 按 cuda 写死时 NPU 混合精度静默失效
summary: 导出/推理脚本把 torch.autocast 的 device_type 按 cuda 写死，NPU 上 AMP 不生效；改为透传实际 device_type 并对 cpu 用 nullcontext。
model: actpp
version: lerobot-0.6.2+custom.aloha.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: dtype
status: verified
tags: [autocast, amp, device-type, npu]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die 拓扑）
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

- `export_aloha_act_rollouts.py` 开环导出在 NPU 上运行；原代码按 CUDA 习惯写死 autocast 设备类型。

## Analysis

- `torch.autocast(device_type="cuda")` 在 NPU 张量上不生效（也不报错），表现为精度行为与 GPU 参考不一致、性能偏低。
- CPU 设备不能传非 cpu 的 device_type，需要 nullcontext 分支。

## Change

  ```python
  amp_ctx = (
      torch.autocast(device_type=device_type)
      if use_amp and device_type != "cpu"
      else nullcontext()
  )
  ```

## Verification

- NPU 上 AMP 正常生效，开环轨迹与参考逐点对齐。

## Limits

- 该写法覆盖显式 autocast 场景；框架内部隐式 autocast 需在框架层另行处理。
