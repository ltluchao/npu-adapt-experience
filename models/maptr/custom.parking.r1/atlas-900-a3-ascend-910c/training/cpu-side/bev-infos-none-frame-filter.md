---
type: Experience
kind: fix
id: maptr/custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/bev-infos-none-frame-filter
title: bev_infos None 异常帧跳过 + 日志反查剔除坏 clip
summary: bev_infos None 异常帧报 permute dimension mismatch → 训练内跳帧打印 + 日志反查 `grep 'bev_infos is None, skip frame'` 提取坏 clip 名，grep -vxFf 剔除（7750→7530，剔 220 clip）。
model: maptr
version: custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [bad-clips, skip-frame, robustness, maptr, architecture-related, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C（7 卡 14 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: unknown
stack_framework: mmdet3d 1.0.0rc4 + mmcv 1.5.2~1.8.0 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 泊车地图预标注定制工程使用 MapTR 风格的地图预测头和 BEVDepth 系视角变换。与 MapTR 的关系为架构关联，未确认直接派生。
- BEV 泊车 e2e 训练遇到个别异常帧：bev_infos 为 None 触发 `permute dimension mismatch`。

## Analysis

- 坏 clip 零散分布在数据集中，逐个人工定位低效；跳帧打印天然构成坏 clip 清单。

## Change

- 训练内：对 `bev_infos is None` 的帧跳过并打印 `bev_infos is None, skip frame: <clip>`。
- 数据治理：`grep 'bev_infos is None, skip frame' 日志 | sed 's/.*skip frame: //' | cut -d_ -f1-3 | sort -u > bad_clips.txt`，再 `grep -vxFf bad_clips.txt` 从数据列表剔除——7750→7530（剔 220 clip）。

## Verification

- 剔除后训练不再命中 permute dimension mismatch；数据集规模 7750→7530。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。字段和片段边界由数据集定义，跳帧前需确认缺失值语义与时序要求。
- 跳帧打印是运行时兜底，坏 clip 清单应回灌数据生产侧修复源头。

