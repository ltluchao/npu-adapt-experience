---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/hccl-port-residue-ej0003
title: HCCL EJ0003 端口绑定失败（重启后）：清 /dev/shm 残留 + 延时重启 + 超时加固
summary: `Communication_Error_Bind_IP_Port(EJ0003): Failed to bind the IP port`——重启训练后出现。处置序列：等 1-2min → 清 /dev/shm 残留（确认无在跑 HCCL 任务）→ 带 HCCL_CONNECT_TIMEOUT=7200 重启，组网恢复。残留根因未留存占用证据，属推断。同类初始化超时加固在 bev-e2e-prelabel 泊车版另见 HCCL_CONNECT_TIMEOUT / HCCL_SOCKET_IFNAME=<BUSINESS_NET_IF> 条目。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: environment
status: reproduced
tags: [hccl, port-residue, ej0003, restart]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）+ mx-driving 1.0.0 + torch_scatter 2.1.2 + torch-geometric 2.7.0 + triton-ascend 3.2.0
updated: 2026-12-25
---

## Context

- 重启训练后 HCCL 组网失败：`Communication_Error_Bind_IP_Port(EJ0003): Failed to bind the IP port`。
- 触发条件：上轮训练任务退出后的同一节点上再次拉起训练。

## Analysis

- 推断为上轮进程退出后 HCCL 的共享内存段与端口未完全释放，新任务绑定失败。
- 未留存端口占用（ss/lsof）或 /dev/shm 残留清单等直接证据；EJ0003 本身只表明端口绑定失败，"残留"仅为可能机制之一，并非已证实根因。

## Change

- 处置序列：等 1-2min → 清理 HCCL 残留 → 携带 `HCCL_CONNECT_TIMEOUT=7200` 重启。
- 清理命令与前置条件（不要盲目通配删除）：

  ```bash
  # 前置：确认本机无其他在跑 HCCL 任务；或仅删除归属与时间戳明确属于
  # 已退出任务的残留文件。先核对再删。
  ls -l /dev/shm/hccl* /dev/shm/xccl*
  rm -rf /dev/shm/hccl* /dev/shm/xccl*
  ```

- 回滚说明：删除不可逆。误删仍在运行任务的 HCCL 共享内存会导致其组网失败，无法原地恢复，只能协调对方重启该任务重建会话。

## Verification

- 记录口径：单次处置；等待、清 shm、设置 `HCCL_CONNECT_TIMEOUT=7200` 三步同批应用，重启后组网恢复。
- 未做逐项对照，无法归因到单一措施。证据级别：原始贡献者实测（单次，无量化口径）。

## Limits

- 根因为推断，未留存端口占用或 shm 残留的直接证据。同类现象再次出现时，建议按"先等待观察 → 仍失败再清残留 → 仍失败再补超时"逐项应用并记录结果，以确认有效措施。
- `rm -rf /dev/shm/hccl* /dev/shm/xccl*` 为通配删除：执行前必须确认无在跑 HCCL 任务；误删他任务共享内存不可回滚，只能重启该任务恢复（见 Change 回滚说明）。
- 端口绑定失败属重启时序类问题；配套重启纪律（内存回落/AICore 清零）见 bev-e2e-prelabel 泊车版 `../../../../../bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/restart-hygiene-fork-storm.md`；初始化超时加固（含 `HCCL_SOCKET_IFNAME=<BUSINESS_NET_IF>`）见同模型 `../../../../../bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/hccl-connect-timeout-16die.md`。
