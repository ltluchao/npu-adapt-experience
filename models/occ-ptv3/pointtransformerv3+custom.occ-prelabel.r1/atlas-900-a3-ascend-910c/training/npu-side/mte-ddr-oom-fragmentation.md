---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/mte-ddr-oom-fragmentation
title: 长跑约 6h 后 EZ9999 MTE DDR out of range：grid 加大 + empty_cache + 坏 batch 跳过（根因推断）
summary: `EZ9999: The DDR address of the MTE instruction is out of range ... retCode=0x26, [aicore exception] ... runtime result = 507015`（16die 长跑约 6h 后）。推断为 attention 显存随点数二次增长 + empty_cache=False 碎片积累 → 峰值超 HBM（未留存显存峰值曲线，另有 OOM 记录 59.42/61.27 GiB 佐证峰值方向，未排除 kernel 越界访问）；一次性组合处置：grid 0.04→0.05 + empty_cache True + find_unused_parameters=True + try/except RuntimeError 跳坏 batch，此后长训未再复现（无量化口径）。16die 进程静默消失为独立现象，另见 `silent-exit-single-die-oom.md`。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: performance
status: reproduced
tags: [mte, ddr, fragmentation, empty-cache, hbm]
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

- 16die 长跑约 6h 后 AICore 硬件异常：`EZ9999: The DDR address of the MTE instruction is out of range. ... Kernel task happen error, retCode=0x26, [aicore exception] ... runtime result = 507015`。

## Analysis

- 推断：标准 attention 显存随点数 O(K²) 增长，长跑叠加 empty_cache=False 的显存碎片积累，峰值超出 HBM 触发 MTE 地址越界。
- 未留存显存峰值曲线；交付文档另有同栈 OOM 记录（59.42/61.27 GiB，bs=8/grid 0.03/enc_patch128，解码器 shortcut+point.feat），佐证"显存峰值超限"方向，但与 16die 长跑报错非同一事件；MTE 地址越界也可能来自 kernel 越界访问，两种机制均未排除，本条按"显存峰值/碎片"推断记录。

## Change

- 以下改动为一次性组合应用；原始记录未留存逐项开关对照，各项单独贡献未知：
  - grid_size 0.04→0.05（降低体素数与 attention 序列长度、压显存峰值——机制为推断）。
  - empty_cache True（长跑周期性回收显存碎片——机制为推断）。
  - find_unused_parameters=True（pdnorm 条件分支使部分参数不参与前向，DDP 需要该开关）。
  - train.py run_step() try/except RuntimeError 跳过坏 batch（zero_grad + empty_cache 后 continue）；多卡下有 allreduce 死锁风险（见 Limits），仅作兜底。
- 最终配置对比 GPU 48/0.03/flash → NPU 32/0.05/no-flash/empty_cache True/find_unused True。

## Verification

- 组合应用后长训不再复现该报错；原始记录未留存时长/步数/显存峰值等量化口径，属事后观察。证据级别：原始贡献者实测（单次，无量化）。
- 16die 进程静默消失（日志止于 Start Training、无报错栈）为另一现象，与本条根因无关，已拆分另见 `silent-exit-single-die-oom.md`。

## Limits

- 根因为推断，未排除 kernel 越界访问；若复现，建议逐项对照（先只调 grid，再叠加 empty_cache）并留存 npu-smi/profiler 显存曲线后再定因。
- DDP 多卡下单 rank 跳 batch 可能 allreduce 死锁（单卡安全），不能作为多卡长训的已验证解法；原始记录未说明其在 16die 长训中是否实际触发，多卡兜底需外部脚本自动重启。
- 本条不覆盖进程静默消失现象（无报错栈），该线索见 `silent-exit-single-die-oom.md`。
