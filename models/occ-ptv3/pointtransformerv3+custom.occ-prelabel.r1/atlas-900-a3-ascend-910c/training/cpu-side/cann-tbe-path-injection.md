---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/cann-tbe-path-injection
title: CANN 装在版本化路径：train/test 注入 TBE sys.path 与 ASCEND_* 环境变量
summary: 容器内 CANN 8.5.0 装在 /usr/local/Ascend/cann-8.5.0（非 ascend-toolkit/latest 默认路径），TBE 模块不在 sys.path → tools/train.py 注入 cann_path/python/site-packages 与 opp/built-in/op_impl/ai_core/tbe + setdefault ASCEND_*，tools/test.py 同款注入；OP_COMPILER_CACHE 后重跑不重编。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: launcher
status: verified
tags: [cann, tbe, sys-path, op-compiler-cache]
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

- 首跑训练/评测时算子编译报 CANN TBE 路径缺失/导入失败。

## Analysis

- 容器内 CANN 8.5.0 装在 /usr/local/Ascend/cann-8.5.0（非 ascend-toolkit/latest 默认路径），python 侧 TBE 模块不在 sys.path。

## Change

- tools/train.py 注入：`sys.path.insert(0, <cann_path>/python/site-packages)` 与 `opp/built-in/op_impl/ai_core/tbe`，并 `setdefault` ASCEND_HOME_PATH / ASCEND_TOOLKIT_HOME / ASCEND_OPP_PATH / TBE_IMPL_PATH。
- tools/test.py 同款注入。
- 本条只覆盖 TBE 路径注入与编译缓存；同批入口改动已按根因拆条：评测路径 pointops 缺失另见 `test-pointops-mock-fallback.md`，torch_npu 私有权重格式关闭另见 `allow-internal-format-disable.md`，稀疏自定义算子 fp32 cast 另见 `sparse-custom-fwd-fp32-cast.md`，训练数据路径修正另见 `train-data-path-pkl-rebuild.md`。

## Verification

- 注入后 tools/train.py / tools/test.py 完成 TBE 算子编译并正常启动训练/评测；该环境随后完成 60ep 行车+泊车全量训练与 GPU/NPU 对比（见 `../npu-side/perf-env-tuning.md`）。证据级别：原始贡献者实测（链路级整体跑通）。
- `OP_COMPILER_CACHE=/tmp/op_cache` 后重跑不重编（原始贡献者记录）。
- 首 iter Batch 93.8s（算子编译）→ 第 3 iter 60.8s：有交付文档引用的日志行佐证（独立日志未归档；bs=2 / grid 0.06 / 5% 调试集口径），无同口径基线，仅作现象参考，不作为本条结论依据。

## Limits

- TBE 路径随 CANN 版本与镜像布局不同需按实际安装路径调整（本条为版本化安装路径场景）。
- OP_COMPILER_CACHE 目录位于容器内 /tmp，容器重建后缓存失效。
- 93.8s → 60.8s 仅有交付文档引用的日志行（原始日志未归档），复用时不建议引用为性能结论。
