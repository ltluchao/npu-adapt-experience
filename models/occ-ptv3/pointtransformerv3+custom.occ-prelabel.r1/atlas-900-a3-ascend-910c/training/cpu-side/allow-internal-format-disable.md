---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/allow-internal-format-disable
title: torch_npu 私有权重格式关闭：allow_internal_format=False
summary: 评测/训练入口装载 GPU 训练 checkpoint 时，交付入口显式设置 torch_npu.npu.config.allow_internal_format = False，权重按标准布局读写；原始记录未附单独触发报错，配置随链路整体生效。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [torch-npu, checkpoint, weight-format]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）+ mx-driving 1.0.0
updated: 2026-12-25
---

## Context

- 评测/训练入口需要装载 GPU 训练保存的 checkpoint；torch_npu 默认允许权重以内部私有格式（internal format）存放。交付入口对该环境显式关闭此开关。

## Analysis

- `torch_npu.npu.config.allow_internal_format` 控制 NPU 权重是否使用私有格式；设为 False 后权重按标准布局读写（公开 API 语义），避免与 GPU 训练 checkpoint 的布局约定产生格式层面的不一致。
- 原始适配记录未附单独的触发报错或 A/B 对照，本条机制描述为 API 语义层面的事实，触发现象未记录。

## Change

- tools/test.py 入口设置：`torch_npu.npu.config.allow_internal_format = False`。

## Verification

- 该配置随评测链路整体跑通并产出评测结果。证据级别：原始贡献者实测（链路级；无单点 A/B 对照）。

## Limits

- 未单独记录开启 internal format 时的具体报错或偏差现象；如复用场景出现 checkpoint 装载/权重布局异常，可将本开关作为候选检查项。
- 未验证训练侧保存 checkpoint 再回读的闭环行为。
