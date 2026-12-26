---
type: Experience
kind: fix
id: maptr/custom.driving.r1/atlas-900-a3-ascend-910c/training/cpu-side/empty-dataset-exclude-file
title: Total frames=0 排查：train_exclude_file 把数据集全排除
summary: 数据集加载出 Total frames=0；根因是 train_exclude_file 配置把 subset clips 全部排除；置 None 改用自定义数据列表后 8 卡数据集正常加载。
model: maptr
version: custom.driving.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [dataset, exclude-file, empty, maptr, architecture-related, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.0.RC 系"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: 2.1.0.post17
stack_framework: mmdet 2.28.1 + mmdet3d 1.0.0rc4 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 行车地图预标注定制工程使用 MapTR 风格的地图预测头和 BEVDepth 系视角变换。与 MapTR 的关系为架构关联，未确认直接派生。
- BEV 行车 e2e 训练启动后日志报 `Total frames=0`，数据集为空。

## Analysis

- config 的 train_exclude_file 指向的排除清单与 subset 取交集后把 clips 全部排除——数据并非不存在，而是被配置滤光。

## Change

- `train_exclude_file=None`，改用自定义数据列表圈定训练集。

## Verification

- 8 卡数据集正常加载，训练进入正常迭代。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。仅适用于包含排除清单的数据加载器，需对比过滤前后的样本数。
- 空 dataset 的排查应先看过滤器链（exclude/include/subset），再查存储挂载。

