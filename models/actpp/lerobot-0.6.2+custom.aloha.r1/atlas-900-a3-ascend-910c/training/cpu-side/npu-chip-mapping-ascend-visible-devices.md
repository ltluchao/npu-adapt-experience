---
type: Experience
kind: fix
id: actpp/lerobot-0.6.2+custom.aloha.r1/atlas-900-a3-ascend-910c/training/cpu-side/npu-chip-mapping-ascend-visible-devices
title: A3 一卡双 die 的芯片映射与容器内 CANN 路径
summary: A3 单卡含 2 die，run_docker.sh 将逻辑卡号 NPU_ID 映射为 ASCEND_VISIBLE_DEVICES=NPU_ID*2,NPU_ID*2+1，并在容器内 source 带版本号的 CANN set_env.sh。
model: actpp
version: lerobot-0.6.2+custom.aloha.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [ascend-visible-devices, docker, cann-path, chip-mapping]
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
- CANN 安装路径带版本号（`/usr/local/Ascend/cann-9.0.0`），与常见 `ascend-toolkit/latest` 布局不同。

## Analysis

- 直接把 NPU_ID 当 davinci 序号会用错设备；不显式设置可见设备时进程可能横跨多卡多 die。
- 容器内若不 source CANN 环境脚本，torch_npu 找不到运行时组件；路径写死 `latest` 在该镜像上不存在。

## Change

- run_docker.sh：
  ```bash
  ASCEND_VISIBLE_DEVICES="$((NPU_ID*2)),$((NPU_ID*2+1))"
  # 容器内：
  source /usr/local/Ascend/cann-9.0.0/share/info/ascendnpu-ir/bin/set_env.sh
  ```
- CANN 路径随镜像版本走，升级镜像时同步修改 source 路径。

## Verification

- 按 NPU_ID 申请单卡时容器内 `torch.npu.device_count()` 与可见 die 数一致，训练进程只落在申请的 2 die 上。

## Limits

- 映射公式依赖「一卡双 die」的机型；其他拓扑（如单 die 卡）需按机型重写。

