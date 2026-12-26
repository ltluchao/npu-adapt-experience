---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/cpu-side/container-device-nodes-and-shm
title: 单卡 NPU 容器补齐设备映射后恢复 aclInit
summary: 在 EfficientSAM3 单卡容器中遇到 aclInit failed 507008。按该环境配置管理节点和获分配的设备后，容器内初始化成功。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [docker, device-nodes, aclinit]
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

- EfficientSAM3 单卡适配时，启动记录将 `aclInit failed 507008` 与容器设备映射缺失关联。

## Analysis

- 容器内需要能访问运行时管理节点和作业获分配的计算设备。不能只根据错误码判定缺少哪一个节点。

## Change

- 在该单卡环境下为容器映射 `/dev/davinci_manager`、`/dev/devmm_svm`、`/dev/hisi_hdc` 和分配的 `/dev/davinci0`。其他机器应由部署平台根据设备分配和访问策略确定映射。

## Verification

- 配置后的容器内 aclInit 成功，推理和训练链路跑通。记录来自整套容器配置，未逐项移除设备验证。

## Limits

- 原运行还调整了共享内存并使用 root 用户，未做普通用户对照。无法据此推断必须使用 root 或放开全部设备访问权限。
