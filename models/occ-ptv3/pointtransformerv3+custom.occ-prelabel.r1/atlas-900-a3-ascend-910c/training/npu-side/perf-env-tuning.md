---
type: Experience
kind: optimization
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/perf-env-tuning
title: 性能环境变量全家桶 + NpuFusedAdamW：run_data_16die.sh 标准化
summary: run_data_16die.sh 固化 TASK_QUEUE_ENABLE=2、CPU_AFFINITY_CONF=1、PYTORCH_NPU_ALLOC_CONF=expandable_segments:True、COMBINED_ENABLE=1、ACLNN_CACHE_LIMIT=100000、HOST_CACHE_CAPACITY=20、OP_COMPILER_CACHE、HCCL_BUFFSIZE=120、HCCL_FAST_ASSIGN=1、ASCEND_ENHANCE_enable=1、LD_PRELOAD libtcmalloc + 注册 torch_npu.optim.NpuFusedAdamW。仅留存最终整轮交付口径（行车 GPU 226.49min vs NPU 239.98min、泊车 NPU 213.1min vs GPU 215.3min 及逐 epoch 时长比）；未留存 NPU 同口径优化前后对照、逐变量消融与精度回归，作为待补证据的配置快照收录（status: draft）。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: performance
status: draft
tags: [env-vars, npu-fused-adamw, throughput, runbook]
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

- 算子层优化（unique 重写、varlen attention）之后，把运行期环境变量与优化器选型标准化固化进 run_data_16die.sh；优化目标为整轮训练时长（吞吐）。

## Analysis

- 这些开关覆盖编译缓存、内存分配、HCCL 与优化器等多处；归档只给出组合后的整轮结果，未做逐变量消融，收益无法归因到单个开关或 NpuFusedAdamW。
- 未留存引入本组合前的 NPU 同口径基线（同数据集、同步数、同统计口径），因此不构成 optimization 要求的"同口径前后对比 + 正确性回归"；行车口径下 NPU 整轮时长甚至长于 GPU，本条不声称该组合带来可量化的独立收益。

## Change

- 性能环境变量全家桶（run_data_16die.sh）：

  ```bash
  export TASK_QUEUE_ENABLE=2
  export CPU_AFFINITY_CONF=1
  export PYTORCH_NPU_ALLOC_CONF=expandable_segments:True
  export COMBINED_ENABLE=1
  export ACLNN_CACHE_LIMIT=100000
  export HOST_CACHE_CAPACITY=20
  export OP_COMPILER_CACHE=enable   # + OP_COMPILER_CACHE_DIR=/tmp/op_cache
  export HCCL_BUFFSIZE=120
  export HCCL_FAST_ASSIGN=1
  export ASCEND_ENHANCE_enable=1
  # LD_PRELOAD libtcmalloc
  ```

- 注册 `torch_npu.optim.NpuFusedAdamW`（try/except 保 GPU 可用）替换 AdamW 单张量路径——同款手法详见 bev-e2e-prelabel 泊车版 `../../../../../bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/npu-side/npu-fused-adamw-foreach-whitelist.md`。

## Verification

- 已留存口径：最终整轮交付时长——行车数据集 60ep+test GPU 226.49min vs NPU 239.98min（GPU/NPU=0.94）；泊车数据集 NPU 213.1min vs GPU 215.3min（GPU/NPU=1.01）；另有逐 epoch 时长比——行车 epoch2/3 GPU/NPU=0.91/0.89，泊车 epoch2/3=0.86/0.86（均随交付迁移文档性能对比段归档，全量日志在协作训练目录留存）。这是跨硬件整轮交付口径，不是 NPU 侧优化前后的同口径对比。
- 缺失项：NPU baseline/after 同配置实测、mIoU/loss 等正确性回归、逐变量消融。证据级别：原始贡献者实测（整轮一次），单变量有效性未验证。

## Limits

- status: draft 的原因：同口径前后对比与正确性回归未留存；补齐之前不应据此评估该组合中任何单项开关或 NpuFusedAdamW 的收益，本条仅作为实测可运行的配置快照与 runbook。
- 环境变量组合按 CANN 8.5.0 + torch 2.1 验证；升级 torch 2.6 后需重验（见 `../cpu-side/torch26-backend-autoload-conflict.md`）。
