---
type: Experience
kind: fix
id: actpp/lerobot-0.6.2+custom.aloha.r1/atlas-900-a3-ascend-910c/training/cpu-side/episodeaware-sampler-deterministic-order
title: EpisodeAwareSampler 需固定 shuffle 与 seed 才能复现参考运行
summary: NPU 侧复现训练时关闭数据集 shuffle 并给 EpisodeAwareSampler 传 seed，同时为 NPU 启用 pin_memory，保证数据顺序确定且加载路径不回退。
model: actpp
version: lerobot-0.6.2+custom.aloha.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [dataloader, sampler, determinism, pin-memory]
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

- LeRobot ACT 在 A3 上复现 GPU 参考训练；数据顺序不确定时逐点对齐无从谈起。
- lerobot 默认 `DatasetConfig.shuffle=True`，`EpisodeAwareSampler` 依赖 shuffle 与 seed 参数。

## Analysis

- 复现参考运行要求「相同 seed → 相同数据顺序」，shuffle 必须关闭或完全受 seed 控制。
- lerobot 原代码 `pin_memory` 只在 cuda 分支启用，NPU 设备上若不扩展判断会回退到慢路径。

## Change

- 配置与训练入口两处：
  ```python
  # configs/default.py：新增 DatasetConfig.shuffle=False
  # lerobot_train.py：
  EpisodeAwareSampler(shuffle=shuffle, seed=cfg.seed)
  pin_memory = device_type in ("cuda", "npu")
  ```

## Verification

- 固定 seed（42/1000）短训任务可复现；与确定性开关（`npu-deterministic-backward-knob.md`）配合完成开环逐点对齐。

## Limits

- 关闭 shuffle 后训练分布与原配置不同，对比实验需保持两侧口径一致。
- 仅验证单机场景；多机 DDP 下 sampler 分片行为未单独验证。

