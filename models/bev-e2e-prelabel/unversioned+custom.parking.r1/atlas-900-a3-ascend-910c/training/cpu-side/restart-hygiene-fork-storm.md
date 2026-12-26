---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/restart-hygiene-fork-storm
title: 双机 NPU 训练重启前确认旧任务退出和资源回落
summary: 旧任务收到 SIGTERM 后 66 秒内重启曾发生故障。后续以任务退出、内存回落及设备空闲作为重启条件，完成双机长训。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: launcher
status: verified
tags: [restart, fork-storm, oom-killer, ops]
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

- BEV 泊车 e2e 双机长训中的一次事故复盘（11:37 重启）：旧任务 SIGTERM 后 66s 内重启新任务。

## Analysis

- 旧任务尚未完全退出时，新一轮数据预处理可能叠加进程和内存压力。未留存当时的进程数、内存快照或内核 OOM 日志，无法确认故障是否由 OOM killer 引起。

## Change

- 在两台机器上分别确认旧任务及其子进程已经退出。用 `free -h` 检查内存是否回落到启动前水平，用 `npu-smi info` 核对分配给本作业的设备上没有旧进程且 AICore 空闲。
- 条件满足后按原流程先启动从节点，再启动主节点。只等固定秒数不能确认资源释放。

## Verification

- 按上述规程重启后未再观察到同类故障，双机训练完成 300000 iter。

## Limits

- 这是一次组合规避记录，未验证单项检查的独立效果。共享主机需区分本作业和其他作业的资源占用。
