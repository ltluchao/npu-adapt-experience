---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/shm-bus-error-dataloader
title: Bus error 定性 /dev/shm 耗尽，加大 shm 并提 worker 数
summary: DataLoader worker 被信号 Bus error（SIGBUS）杀死且所有 rank 同时 SIGABRT 无 Python Traceback = /dev/shm 耗尽；多卡大 batch 预取占满容器 shm（原 64g 不够，Docker 未显式指定时默认仅 64MB）；改 --shm-size 512g 并保持 workers=16 后单步 p50 2.835s→1.35s；mmap 数据治理后 128g 即可。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [shm, bus-error, dataloader, diagnosis]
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

- 7 卡 14 die 训练将 dataloader workers 从 2 提到 16 后不久崩溃：日志出现 `DataLoader worker (pid xxx) is killed by signal: Bus error`，随后所有 rank 同时 SIGABRT，且无 Python Traceback。

## Analysis

- 根因是 /dev/shm 耗尽：DataLoader worker 经 POSIX 共享内存向主进程传 batch，worker 总数 = rank 数 × workers_per_gpu（14 × 16 = 224），BEV 样本含多帧图像 + BEV GT，单个 batch 数十 MB，预取瞬间占满容器 shm。原容器 `--shm-size=64g` 不够（Docker 未显式指定时默认仅 64MB）；shm 满后 worker 写入触发 Bus error（SIGBUS）被杀，主进程收到 RuntimeError 后 abort，torch.distributed 检测到 rank 崩溃使全体退出。
- 判别方法：`strings 日志文件 | grep -i 'bus error\|shared memory'`——所有 rank 同时 SIGABRT 且无 Traceback 时优先怀疑 Bus error（共享内存，可用 `df -h /dev/shm` 核实用量）；单 rank 崩溃且带 Traceback 的才是代码/数据问题。1 卡 2 die 同配置（workers=16）能跑通，正是因为 worker 总数少（32 个）未占满 shm。
- 缓慢泄漏型 shm 耗尽的表现不同（先表现为 HCCL 通信异常而非瞬时 Bus error），见 `mapannos-store-mmap.md`。

## Change

- docker 启动参数 `--shm-size 512g`（mmap 数据治理、数据不再整块驻留共享内存后 128g 即可，见 `mapannos-store-mmap.md`）；dataloader workers 提到 16。

## Verification

- 同为 7 卡 14 die、batch_size=5：workers=2 + shm 64g 时单步 time p50 2.835s（data_time p90 0.739s，数据长尾明显）；改为 workers=16 + shm 512g 后单步 time p50 1.35s（data_time p50/p90 = 0.119s/0.124s，长尾消除）。口径：单次训练运行日志的单步耗时统计分位数，非受控对照、未做重复实验；shm 与 workers 为一并调整，未做单变量归因。
- 与 GPU 的对照：交付适配文档 §4.3 性能调优表与 §9 硬件口径段留存实测——NPU 为 7 卡 14 die、batch_size=5，单步 time p50 1.35s；GPU 侧为 7×A100、batch_size=10，参考单步 1.74s，原记录按该硬件口径给出“单步 ≈1.0× GPU（1.35s vs 1.74s）”的对照结论（训练日记另有调优早期 4.1s vs 1.8s、显存 38GB vs 74GB 的记录）；因两侧 batch 口径不同（5 vs 10），该倍数仅作单步耗时对照，不作为吞吐等值结论。
- 调优后同配置训练持续推进（与 GPU 的对照进行到 41900/75000 iter，836 步统计单步 p90 1.38s 与 p50 持平），记录中未再出现 Bus error；当时报错与恢复的日志原文未单独存档。
- 正确性对照：该训练与 GPU 对照在 10000–44900 iter 重叠区间 loss 差异 <±5%（整体训练联合对照，非本项单独回归）。

## Limits

- 加大 shm 只是止血：只要数据整块经 /dev/shm 传递，worker 总数与 batch 大小的乘积仍会再次逼近上限；workers 过大复现 Bus error 时优先查 `df -h /dev/shm` 用量，而不是简单调回小 workers。
- 数据驻留共享内存的根因靠 mmap 治理消除（见 `mapannos-store-mmap.md`）。
