---
type: Experience
kind: fix
id: bev-e2e-multitask/unversioned+custom.multitask.r1/atlas-900-a3-ascend-910c/training/cpu-side/fork-deadlock-spawn
title: fork 派生与 torch_npu 多线程冲突死锁：set_start_method("spawn")
summary: 多进程训练卡死 / 多卡 iter2 出现 nan 参数 → torch DataLoader 默认 fork 在 torch_npu 已初始化进程里复制 NPU 状态不安全；train_e2e.py `set_start_method("spawn")`（注释 "use spawn to avoid fork deadlock in NPU container"）+ MP_START_METHOD=spawn；20000 iter 完成收敛（NPU 50.6297@2961）。spawn 副作用：DataLoader worker 需 pickle 整个 dataset。
model: bev-e2e-multitask
version: unversioned+custom.multitask.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: launcher
status: verified
tags: [spawn, fork-deadlock, dataloader, startup-env]
stack_npu: Atlas 900 A3 / Ascend 910C（训练 4 卡 8 die）
stack_os: unknown
stack_python: unknown
stack_cann: unknown
stack_driver: unknown
stack_torch: "unknown（报错特征表明为 torch 2.6 行为）"
stack_torch_npu: unknown
stack_framework: 定制多任务 BEV 训练框架 + mx-driving 1.0.0
updated: 2026-12-22
---

## Context

- 多进程训练卡死不动 / 多卡 iter2 出现 nan 参数。

## Analysis

- torch DataLoader 默认 fork 派生进程在 torch_npu 已初始化的进程里复制 NPU 状态不安全，产生死锁/nan。

## Change

- train_e2e.py：`torch.multiprocessing.set_start_method("spawn")`（注释 "use spawn to avoid fork deadlock in NPU container"）+ 启动脚本 `MP_START_METHOD=spawn`。
- 启动脚本配套固定：`TORCH_DEVICE_BACKEND_AUTOLOAD=0`、`HCCL_CONNECT_TIMEOUT=1800`、python socket 自动选空闲 master_port（防端口残留复用）。

## Verification

- 多卡训练 20000 iter 完成且 loss 收敛（NPU 50.6297@2961，GPU 51.5409，相对差 1.77%）。
- 运营性记录：首跑约 2800 iter 崩溃后 resume 续训完成（日志 ERR99999 UNKNOWN applicaiton@Device0-7，未深挖根因）。

## Limits

- spawn 使 DataLoader worker 需 pickle 整个 dataset，衍生 dict_keys 不可 pickle 问题——bevfusion-od-autolabel 交付有同款解法，见 `../../../../../bevfusion-od-autolabel/unversioned+custom.od-autolabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/dict-keys-unpicklable-workers.md`。

