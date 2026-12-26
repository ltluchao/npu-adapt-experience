---
type: Experience
kind: fix
id: maptr/custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/shm-bus-error-dataloader
title: 多卡 DataLoader 报 Bus error 时排查容器共享内存
summary: 7 卡 14 die 增加 worker 后出现 SIGBUS。将容器共享内存由 64g 增至 512g 后，16 worker 配置可以继续训练。未隔离各项对性能的影响。
model: maptr
version: custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [shm, bus-error, dataloader, diagnosis, maptr, architecture-related, bevdepth]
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
- 7 卡 14 die 训练将 dataloader workers 从 2 提到 16 后不久崩溃：日志出现 `DataLoader worker (pid xxx) is killed by signal: Bus error`，随后所有 rank 同时 SIGABRT，且无 Python Traceback。

## Analysis

- 优先排查 /dev/shm 耗尽：DataLoader worker 经 POSIX 共享内存向主进程传 batch，worker 总数 = rank 数 × workers_per_gpu（14 × 16 = 224），BEV 样本含多帧图像 + BEV GT，单个 batch 数十 MB，预取瞬间占满容器 shm。原容器 `--shm-size=64g` 不够（Docker 未显式指定时默认仅 64MB）；shm 满后 worker 写入触发 Bus error（SIGBUS）被杀，主进程收到 RuntimeError 后 abort，torch.distributed 检测到 rank 崩溃使全体退出。
- 判别方法：`strings 日志文件 | grep -i 'bus error\|shared memory'`——所有 rank 同时 SIGABRT 且无 Traceback 时优先怀疑 Bus error（共享内存，可用 `df -h /dev/shm` 核实用量）。SIGBUS 也可能有其他原因，需结合实际用量和日志判断。
- 缓慢泄漏型 shm 耗尽的表现不同（先表现为 HCCL 通信异常而非瞬时 Bus error），见 `mapannos-store-mmap.md`。

## Change

- docker 启动参数 `--shm-size 512g`（mmap 数据治理、数据不再整块驻留共享内存后 128g 即可，见 `mapannos-store-mmap.md`）；dataloader workers 提到 16。

## Verification

- 同为 7 卡 14 die、batch_size=5：workers=2 + shm 64g 时单步 time p50 2.835s（data_time p90 0.739s，数据长尾明显）；改为 workers=16 + shm 512g 后单步 time p50 1.35s（data_time p50/p90 = 0.119s/0.124s，长尾消除）。口径：单次训练运行日志的单步耗时统计分位数，非受控对照、未做重复实验；shm 与 workers 为一并调整，未做单变量归因。
- 不同硬件的 batch 口径不同，无法据此推断相对吞吐。
- 调优后同配置训练持续推进（与 GPU 的对照进行到 41900/75000 iter，836 步统计单步 p90 1.38s 与 p50 持平），记录中未再出现 Bus error；当时报错与恢复的日志原文未单独存档。
- 正确性对照：该训练与 GPU 对照在 10000–44900 iter 重叠区间 loss 差异 <±5%（整体训练联合对照，非本项单独回归）。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。按实际预取量和共享内存用量排查，不直接套用本例容量。
- 加大 shm 只是止血：只要数据整块经 /dev/shm 传递，worker 总数与 batch 大小的乘积仍会再次逼近上限；workers 过大复现 Bus error 时优先查 `df -h /dev/shm` 用量，而不是简单调回小 workers。
- 数据驻留共享内存的根因靠 mmap 治理消除（见 `mapannos-store-mmap.md`）。
