---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/hccl-connect-timeout-16die
title: 16 die 组网初始化超时与网卡选择（rank num 16 vs list size 15）
summary: `rank num[16] is different with rank list size[15]` = HCCL 通信域初始化超时（16 die 并发初始化超过默认超时）；HCCL_CONNECT_TIMEOUT/HCCL_EXEC_TIMEOUT=7200 + HCCL_SOCKET_IFNAME=bond0；卡数需与 ASCEND_RT_VISIBLE_DEVICES/nproc 匹配（4卡8die=VD0-7/8/29501；7卡14die=VD0-13/14/29502；8卡16die=VD0-15/16/29502）。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [hccl, connect-timeout, socket-ifname, 16die]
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

- BEV 泊车 e2e 16 die 并发初始化 HCCL 报 `rank num[16] is different with rank list size[15]`。

## Analysis

- 报错表面是 rank 数不匹配，实际是 16 die 并发初始化耗时超过 HCCL 默认连接超时，部分 die 未按时注册。
- 容器内主网卡是 bond0；不指定 HCCL_SOCKET_IFNAME 时 HCCL 可能选错网卡（如 docker0/lo），导致组网成员不齐。

## Change

- run_npu_multicard.sh：
  ```bash
  export HCCL_CONNECT_TIMEOUT=7200
  export HCCL_EXEC_TIMEOUT=7200
  export HCCL_SOCKET_IFNAME=bond0
  ```
- 卡数配置表：4 卡 8 die = VD0-7 / nproc 8 / port 29501；7 卡 14 die = VD0-13 / 14 / 29502；8 卡 16 die = VD0-15 / 16 / 29502。

## Verification

- 7 卡 14 die 稳定组网跑通，300000 iter 长训完成。

## Limits

- bond0 是该宿主的网卡命名，换环境需按实际网卡重设；同类端口残留故障见 `../../../../../occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/hccl-port-residue-ej0003.md`。

