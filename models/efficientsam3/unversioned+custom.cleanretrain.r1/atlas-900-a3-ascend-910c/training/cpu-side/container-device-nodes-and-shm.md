---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/cpu-side/container-device-nodes-and-shm
title: 容器必须挂全 NPU 设备节点并加大 shm
summary: 缺 /dev/davinci_manager、/dev/devmm_svm、/dev/hisi_hdc 任一节点即 aclInit failed 507008；默认 64MB shm 下 dataloader worker Bus error，需 --ipc host --shm-size=32g；非 root 运行报 hccl 错误，用 root。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [docker, device-nodes, shm, aclinit]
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

- EfficientSAM3 在容器内跑推理对齐与训练；交付 README 的常见问题表记录了两类高频启动失败。

## Analysis

- NPU 运行时初始化依赖四个设备节点：driver/dcmi/npu-smi 之外还必须挂 `/dev/davinci_manager`、`/dev/devmm_svm`、`/dev/hisi_hdc`、`/dev/davinci0`；缺任一节点报 `aclInit failed 507008`。
- 默认容器共享内存 64MB，dataloader 多 worker 场景溢出报 `DataLoader worker ... Bus error`。
- 非 root 用户缺设备访问权限，表现为 hccl 相关报错。

## Change

- docker run 补齐四设备节点 + `--ipc host --shm-size=32g`，并以 root 运行容器。

## Verification

- 按此配置容器内 aclInit 成功、训练与推理对齐全流程跑通（S3 对齐 + S6 训练见 `../npu-side/hccl-backend-registration.md`）。

## Limits

- shm 大小按模型/数据规模调整；同机多容器共享 /dev/shm 时注意总量。

