---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/restart-hygiene-fork-storm
title: 重启纪律：旧任务未退净即重启引发 fork 风暴，宿主 OOM 杀机
summary: 旧任务 SIGTERM 后 66s 内重启新任务 → 旧 1.6TiB 未释放 + 进程数 min(cpu_count, len(include_set), 64) 未按 LOCAL_WORLD_SIZE 收敛 → 单节点 16×64=1024 进程 fork 风暴 → 宿主 OOM killer 杀 slave；铁律 = free -h 回落 + pgrep 清零 + AICore 0%，先 slave 后 master。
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

- 旧任务 1.6TiB 内存尚未释放；数据预处理进程数 `num_processes = min(mp.cpu_count(), len(include_set), 64)` 未按 LOCAL_WORLD_SIZE 收敛 → 单节点 16×64=1024 进程 fork 风暴 → 宿主 OOM killer 杀掉 slave 节点。

## Change

- 重启铁律（写进操作规程）：重启前 `free -h` 内存回落 + `pgrep -fc train_e2e.py == 0` + `npu-smi` AICore 占用 0%；先 slave 后 master，重启间隔 <2min。
- 双机配置：MASTER / NODE_RANK=1 从机，MASTER_PORT 29711，world_size=32，max_iters 300000，ckpt 每 5000 iter（537M）。

## Verification

- 按纪律重启后未再复现宿主 OOM；300000 iter 双机长训完成。

## Limits

- 进程数收敛参数与机器规格耦合；换节点规格需重算 min 上限。

