---
type: Experience
kind: fix
id: maptr/custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/hccl-connect-timeout-16die
title: HCCL 16 die 组网缺少一个 rank 时以 14 die 配置恢复训练
summary: 出现 rank num 与 rank list size 不一致后，改用 7 卡 14 die、指定通信网卡并调整超时。该组合完成了 300000 iter，未验证原 16 die 配置。
model: maptr
version: custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [hccl, connect-timeout, socket-ifname, 16die, maptr, architecture-related, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C（7 卡 14 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: unknown
stack_framework: mmdet3d 1.0.0rc4 + mmcv 1.5.2~1.8.0 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 泊车地图预标注定制工程使用 MapTR 风格的地图预测头和 BEVDepth 系视角变换。与 MapTR 的关系为架构关联，未确认直接派生。
- BEV 泊车 e2e 16 die 并发初始化 HCCL 报 `rank num[16] is different with rank list size[15]`。

## Analysis

- 16 个 rank 中只有 15 个出现在列表中。初始化超时或网卡选择异常均为排查方向，缺少逐 rank 时序记录，无法确认根因。

## Change

- 选用 7 卡 14 die，可见设备 0 至 13，启动进程数为 14。按宿主机实际通信接口设置 `BUSINESS_NET_IF`，启动前导出以下配置。

  ```bash
  export HCCL_CONNECT_TIMEOUT=7200
  export HCCL_EXEC_TIMEOUT=7200
  export HCCL_SOCKET_IFNAME="${BUSINESS_NET_IF:?请指定通信网卡}"
  ```

## Verification

- 7 卡 14 die 稳定组网跑通，300000 iter 长训完成。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。复用时先核实 rank 拓扑及通信网卡，不能将 14 die 的结果外推到 16 die。
- 设备数、超时和接口同时变化，不能据此判断单个参数的作用，也不能推断 16 die 已修复。

