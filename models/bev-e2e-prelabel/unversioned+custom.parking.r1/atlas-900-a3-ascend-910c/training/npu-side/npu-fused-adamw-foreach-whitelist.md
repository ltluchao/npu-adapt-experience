---
type: Experience
kind: optimization
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/npu-side/npu-fused-adamw-foreach-whitelist
title: torch foreach 白名单不含 npu：注册 NpuFusedAdamW 恢复融合优化器
summary: torch 2.1 foreach kernel 白名单实测 ['cuda','xpu','privateuseone'] 不含 npu → AdamW 单张量路径每 step 2044 次 .item()（46.9ms gap）；npu_optim.py 注册 torch_npu.optim.NpuFusedAdamW 进 mmcv OPTIMIZERS（try/except 保 GPU 可用），config type='NpuFusedAdamW' 超参不变；收益为多项改动联合实测，本项单独 A/B 未做（上限推断约 3.1%/步）。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: performance
status: verified
tags: [npu-fused-adamw, foreach, optimizer, mmcv]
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

- BEV 泊车 e2e 同步风暴剖析中，AdamW 走单张量路径，每 step 在 Optimizer.step#AdamW.step 下实测 2044 次 .item()，形成 46.9ms 设备空闲 gap；根因是 torch 2.1 的 foreach 白名单不含 npu（见 `../cpu-side/parse-losses-stacked-allreduce.md`）。

## Analysis

- torch._foreach_* 多张量融合路径按设备白名单启用；实测 `torch._utils._get_foreach_kernels_supported_devices()` 返回 ['cuda', 'xpu', 'privateuseone']，npu 不在列，AdamW 退化为逐参数单张量更新并伴随隐式同步。

## Change

- 新建 projects/mmdet3d_plugin/core/npu_optim.py：注册 `torch_npu.optim.NpuFusedAdamW` 进 mmcv OPTIMIZERS（try/except ImportError → None，保 GPU 侧可用）。
- config 优化器 `type='NpuFusedAdamW'`，lr=0.0002、wd=1e-3 等超参不变。

## Verification

- 功能与正确性：NpuFusedAdamW 经 mmcv OPTIMIZERS 构建成功，双机训练正常运行、无 NaN。
- 性能为三项改动（本项 + _parse_losses 堆叠 allreduce + NpuOptimizerHook）联合实测，本项未做单独 A/B：单机 mean 1.497s→1.304s（−12.9%），p50 1.422s→1.283s（−9.8%），p99 −12.4%，max 9.460s→4.709s；双机 mean 1.523s→1.292s（−15.2%），p50 1.449s→1.263s（−12.8%），p90 −18.4%，>1.8s 慢窗口 9.1%→0%。联合口径详见 `../cpu-side/parse-losses-stacked-allreduce.md`。
- 口径：指标为训练日志单步耗时统计（mean/p50/p90、>1.8s 慢窗口占比）；对照窗口单机 iter 17~244（n=228）、双机 iter 100~2300（n=22，每 100 iter 采样）；单次对照、无重复实验；具体卡数与 batch 未随剖析记录留存（记录边界，环境仅记为"单机/双机"）。
- 本项单独收益未实测：按剖析数据 46.9ms gap 约占单步 1.497s 的 3.1%，可作收益上限推断（推断值，非实测）。
- 精度证据为切换后整体训练 loss 曲线与 GPU 对照（10000–44900 iter 重叠区间差异 <±5%、子 loss 同量级），为整体联合对照，非本项相对原生 AdamW 的单独回归。

## Limits

- NpuFusedAdamW 与原生 AdamW 存在实现差异，切换后需观察 loss 曲线一致性（本例超参不变收敛正常）。
- occ_ptv3 也用了同款 NpuFusedAdamW，见其 `../../../../../occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/perf-env-tuning.md`。
