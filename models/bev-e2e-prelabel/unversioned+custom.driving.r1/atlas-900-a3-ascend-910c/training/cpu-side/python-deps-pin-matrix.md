---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.driving.r1/atlas-900-a3-ascend-910c/training/cpu-side/python-deps-pin-matrix
title: pip 依赖树相互覆盖，需按清单钉版
summary: 装 timm 连带把 torch 升到 2.13；nuscenes-devkit 拉 numpy>=2.0；shapely 被降级后 libgeos_c not found；setuptools/protobuf 冲突。钉版矩阵：torch==2.1.0、timm>=0.9,<1.0、numpy 1.26.4、apt libgeos-dev、setuptools==69.5.1、protobuf==3.20.3。
model: bev-e2e-prelabel
version: unversioned+custom.driving.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [pip, pin-versions, shapely, timm]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.0.RC 系"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: 2.1.0.post17
stack_framework: mmdet 2.28.1 + mmdet3d 1.0.0rc4 + mx-driving 1.0.0
updated: 2026-12-22
---

## Context

- BEV 行车 e2e 容器内组装依赖：timm、nuscenes-devkit、shapely 等按需 pip 安装。

## Analysis

- 不锁版本时依赖树相互覆盖：timm 拉 torch 新版直接顶掉 torch_npu 配套版本；nuscenes-devkit 声明 numpy>=2.0；shapely 降级后系统 geos 库缺失。

## Change

- 钉版矩阵（安装顺序敏感）：
  - `torch==2.1.0`（配 torch_npu 2.1.0.post17）
  - `timm>=0.9,<1.0`（0.6.x 不兼容 py3.11）
  - `numpy==1.26.4`（必须 <2.0）
  - `apt-get install libgeos-dev`
  - `setuptools==69.5.1`、`protobuf==3.20.3`

## Verification

- 容器内全依赖可导入、训练正常启动（8 卡跑通，见 `../npu-side/mmdet3d-cuda-ext-degradation.md` 的最终口径）。

## Limits

- 重装依赖必须按此清单顺序执行，跳步会重新触发覆盖。

