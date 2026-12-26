---
type: Experience
kind: fix
id: bevfusion/custom.multitask.r1/atlas-900-a3-ascend-910c/training/cpu-side/torch26-zero-d-tensor
title: torch 2.6 拒绝 0-d tensor 构表：数据增强 sin/cos 显式 .item()
summary: bev_transform 数据增强报 `len() of a 0-d tensor`（torch 2.6 不允许从含 0-d tensor 的列表构造张量）→ loading.py 三处改 `torch.sin(rotate_angle).item()` 显式转 Python 标量；增强路径不再报错。
model: bevfusion
version: custom.multitask.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [torch26, zero-d-tensor, augmentation, bevfusion, component-reuse, maptr, flashocc]
stack_npu: Atlas 900 A3 / Ascend 910C（训练 4 卡 8 die）
stack_os: unknown
stack_python: unknown
stack_cann: unknown
stack_driver: unknown
stack_torch: "unknown（报错特征表明为 torch 2.6 行为）"
stack_torch_npu: unknown
stack_framework: 定制多任务 BEV 训练框架 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 定制多任务工程的检测分支使用 BEVFusion 系稀疏编码器，地图与占用分支分别关联 MapTR 和 FlashOCC。
- bev_transform 数据增强处报 `len() of a 0-d tensor`。

## Analysis

- torch 2.6 不允许从含 0-d tensor 的列表构造张量；增强代码把 `torch.sin(rotate_angle)` 这类 0-d 张量直接塞进列表。

## Change

- loading.py 三处：`torch.sin(rotate_angle).item()` 显式转 Python 标量。

## Verification

- 增强路径不再报错。

## Limits

- 结果来自多任务组合工程，不能据此推断任一上游模型的独立表现。复用前检查增强代码是否用零维张量构造旋转矩阵，以及实际 PyTorch 版本。
- 同类 torch 2.6 升级坑（设备后端双重注册、torch_scatter ABI）见 occ-ptv3 的 `../../../../../occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/torch26-backend-autoload-conflict.md`。

