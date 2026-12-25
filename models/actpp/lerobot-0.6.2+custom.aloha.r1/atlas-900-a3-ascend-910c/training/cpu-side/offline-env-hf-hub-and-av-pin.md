---
type: Experience
kind: fix
id: actpp/lerobot-0.6.2+custom.aloha.r1/atlas-900-a3-ascend-910c/training/cpu-side/offline-env-hf-hub-and-av-pin
title: 离线环境启动联网探测卡死与 av 版本漂移
summary: NPU 训练容器无外网，启动时 HF 版本探测会卡死；设置 HF_HUB_OFFLINE/TRANSFORMERS_OFFLINE 并给 get_safe_version 加兜底，同时把 av 钉在 <16 避免 API 移除报错。
model: actpp
version: lerobot-0.6.2+custom.aloha.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [offline, huggingface, av, dependency-pin]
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

- A3 训练镜像为离线环境（Dockerfile 设 `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`），启动阶段仍偶发联网探测导致的长时间等待。
- 视频解码依赖 av，随依赖树被拉到 18.x 后启动报错。

## Analysis

- lerobot 的 `get_safe_version` 在启动时向 PyPI/HF 探测最新版本；离线环境下网络请求超时表现为「卡死」而非报错。
- av 18.x 移除了 `av.option` 模块，lerobot 旧调用路径直接 ImportError。

## Change

- patch 给 `get_safe_version` 包兜底：网络/离线错误直接返回已安装版本，不再等待网络。
- 依赖钉版：`av>=15.0.0,<16.0.0`，容器内保持离线环境变量。

## Verification

- 离线容器内训练与评估启动正常，无联网等待；av 版本固定后启动不再报 `av.option` 缺失。

## Limits

- 兜底返回的版本可能落后于最新发布，需要升级时应显式更新容器内依赖而不是依赖探测。

