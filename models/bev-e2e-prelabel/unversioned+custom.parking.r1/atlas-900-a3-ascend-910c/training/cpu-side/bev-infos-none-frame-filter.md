---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/bev-infos-none-frame-filter
title: bev_infos None 异常帧跳过 + 日志反查剔除坏 clip
summary: bev_infos None 异常帧报 permute dimension mismatch → 训练内跳帧打印 + 日志反查 `grep 'bev_infos is None, skip frame'` 提取坏 clip 名，grep -vxFf 剔除（7750→7530，剔 220 clip）；yaml 缺失跳过 clip；mp.Pool→imap_unordered 防 pipe_write 死锁。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [bad-clips, skip-frame, robustness, imap-unordered]
stack_npu: Atlas 900 A3 / Ascend 910C（7 卡 14 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: unknown
stack_framework: mmdet3d 1.0.0rc4 + mmcv 1.5.2~1.8.0 + mx-driving 1.0.0
updated: 2026-12-22
---

## Context

- BEV 泊车 e2e 训练遇到个别异常帧：bev_infos 为 None 触发 `permute dimension mismatch`。

## Analysis

- 坏 clip 零散分布在数据集中，逐个人工定位低效；跳帧打印天然构成坏 clip 清单。

## Change

- 训练内：异常帧跳过并打印 `bev_infos is None, skip frame: <clip>`。
- 数据治理：`grep 'bev_infos is None, skip frame' 日志 | sed 's/.*skip frame: //' | cut -d_ -f1-3 | sort -u > bad_clips.txt`，再 `grep -vxFf bad_clips.txt` 从数据列表剔除——7750→7530（剔 220 clip）。
- yaml 缺失的 clip 跳过；数据预处理 mp.Pool → imap_unordered 防 pipe_write 死锁。

## Verification

- 剔除后训练不再命中 permute dimension mismatch；数据集规模 7750→7530。

## Limits

- 跳帧打印是运行时兜底，坏 clip 清单应回灌数据生产侧修复源头。

