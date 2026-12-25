---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/cpu-side/rendered-overlay-data-pollution
title: 训练数据被可视化渲染污染（v2 假高 IoU → v3 干净重训）
summary: v2 训练数据把红罩/框线等可视化叠加烧录进图像，val IoU 0.9518 是抄近路口径；v3 干净原图重训 0.9061，四档 epoch 扫描 13/13 过验收线 0.8615（GPU best×95%），best epoch 一致（ep15 0.9061 vs GPU 0.9068，−0.0007）。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [data-quality, overlay-pollution, retrain, acceptance]
stack_npu: Ascend 910 单卡（/dev/davinci0）
stack_os: Ubuntu 22.04 aarch64
stack_python: "3.11"
stack_cann: 8.5.0-a3
stack_driver: 26.0.rc1
stack_torch: "2.7.1"
stack_torch_npu: 2.7.1.post11
stack_framework: EfficientSAM3 定制训练框架 v3 (timm 1.0.31 / hydra-core 1.3.2)
updated: 2026-12-22
---

## Context

- v2 训练轮次完成后 val IoU 高达 0.9518，但下游使用发现分割结果异常。

## Analysis

- 排查发现 v2 训练数据在导出/渲染环节把可视化叠加（红色掩码罩、框线）烧录进了图像本身；模型学到的是「抄近路」特征——从烧录的掩码直接读答案，并非真实分割能力。

## Change

- v3 用干净原图重训；建立四档 epoch 扫描验收：验收线 = GPU best IoU × 95% = 0.8615。
- 复现入口 `06 result compare/run_v3_npu_all.sh`（s3/train/sweep/all 子命令，训练约 33 分钟）。

## Verification

- v3 val IoU 0.9061（v2 污染口径 0.9518 → 干净口径 0.9061，差值即污染虚高）。
- 四档 epoch 扫描 13/13 过验收线；best epoch 与 GPU 一致：NPU ep15 0.9061 vs GPU 0.9068（−0.0007）。

## Limits

- 结论针对该数据管线；任何「指标异常好」的轮次都应先排查数据泄漏/抄近路。

