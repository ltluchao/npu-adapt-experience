---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/npu-side/hccl-backend-registration
title: torch.distributed 无 hccl 后端需显式注册并全链替换 nccl
summary: register_backend("hccl", torch_npu.hccl)；accelerator 推断 npu→hccl、torch.npu.set_device、DDP device_ids 分支含 npu；distributed.py 全链 nccl→hccl（tensor.is_npu 探测 + tensor.npu() 迁移）；gloo 超时 1800→43200s。验证 S6 双 20 epoch GPU 26min loss 33.24 vs NPU 33min 33.6（+1.1%）。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: collective
status: verified
tags: [hccl, distributed, backend-registration, timeout]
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

- EfficientSAM3 训练框架自带分布式封装（device.py / trainer.py / distributed.py），默认按 nccl 生态写死。

## Analysis

- torch.distributed 默认注册表没有 hccl，直接传 backend="hccl" 会报未知后端；框架多处硬编码 nccl 与 cuda。
- 长训练的 collectives 可能超过默认 gloo 组 1800s 超时。

## Change

- device.py：`torch.distributed.Backend.register_backend("hccl", torch_npu.hccl)`。
- trainer.py：accelerator 推断 npu→hccl、`torch.npu.set_device`、DDP `device_ids` 分支覆盖 accelerator in ("cuda","npu")。
- distributed.py：全链 nccl→hccl 替换，含 `tensor.is_npu`（getattr 探测）+ `tensor.npu()` 迁移。
- gloo 组超时 1800→43200s。

## Verification

- S6 双 20 epoch 训练跑通：GPU 26min loss 33.24 vs NPU 33min loss 33.6（+1.1%）。

## Limits

- 全链替换依赖框架源码可改；封装在二进制依赖里的 nccl 假设需逐一排查。

