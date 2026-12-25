---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/cpu-side/sanity-check-device-landing
title: 落位自检拦截静默 CPU 回退（慢 10 倍、显存恒 0）
summary: 补丁未应用时训练慢 10 倍、显存占用恒 0——模型静默落在 CPU；新增 sanity_check_gpu.py 断言设备落位（"Model landed on ... — 疑似静默 CPU 回退"），启动即拦截。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: launcher
status: verified
tags: [sanity-check, cpu-fallback, device-landing]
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

- 交付 README 反面教训：适配补丁未应用时训练仍能启动，只是异常慢。

## Analysis

- 静默 CPU 回退的表状是「训练慢 10 倍 + 显存占用恒 0」；不报错、不崩，浪费整轮训练后才被发现。

## Change

- 新增 sanity_check_gpu.py：模型构建后立即断言参数设备落位，不匹配直接报错：
  `Model landed on '{landed}', expected '{expected}' — 疑似静默 CPU 回退`

## Verification

- 故意不应用补丁复现：自检在启动阶段即报错拦截；应用补丁后自检通过。

## Limits

- 自检覆盖模型参数落位；数据张量分批落位问题仍需训练日志/性能指标辅助判断。

