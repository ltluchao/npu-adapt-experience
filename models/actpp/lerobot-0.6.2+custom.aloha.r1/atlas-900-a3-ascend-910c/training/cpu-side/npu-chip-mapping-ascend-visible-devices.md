---
type: Experience
kind: fix
id: actpp/lerobot-0.6.2+custom.aloha.r1/atlas-900-a3-ascend-910c/training/cpu-side/npu-chip-mapping-ascend-visible-devices
title: A3 一卡双 die 的 ASCEND_VISIBLE_DEVICES 映射
summary: A3 单卡含 2 die，run_docker.sh 将逻辑卡号 NPU_ID 映射为 ASCEND_VISIBLE_DEVICES=NPU_ID*2,NPU_ID*2+1。
model: actpp
version: lerobot-0.6.2+custom.aloha.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [ascend-visible-devices, docker, chip-mapping]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die，NPU_ID x → davinci 2x,2x+1）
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

- A3 机器一卡双 die：逻辑「1 卡」对应两个 davinci 设备号；按卡申请资源时需要把卡号换算成设备号对。

## Analysis

- 直接把 NPU_ID 当 davinci 序号会用错设备；不显式设置可见设备时进程可能横跨多卡多 die。

## Change

- run_docker.sh：
  ```bash
  ASCEND_VISIBLE_DEVICES="$((NPU_ID*2)),$((NPU_ID*2+1))"
  ```

## Verification

- 按 NPU_ID 申请单卡时容器内 `torch.npu.device_count()` 与可见 die 数一致，训练进程只落在申请的 2 die 上。

## Limits

- 映射公式依赖「一卡双 die」的机型；其他拓扑（如单 die 卡）需按机型重写。

