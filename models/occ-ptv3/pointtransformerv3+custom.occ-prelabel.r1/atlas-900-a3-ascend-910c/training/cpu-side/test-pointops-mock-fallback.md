---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/test-pointops-mock-fallback
title: 评测路径缺 pointops 算子库：test.py 空模块 mock + evaluator 原生 fallback
summary: NPU 评测环境未安装 pointops 扩展，import pointops 阻塞评测启动 → tools/test.py 预注册空模块 sys.modules['pointops'] 满足依赖声明，evaluator.py 以 _knn_query_fallback 逐 batch cdist+topk 提供功能等价替代（仅评测路径）。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: operator
status: verified
tags: [pointops, mock, fallback, evaluation]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）+ mx-driving 1.0.0
updated: 2026-12-25
---

## Context

- 评测/评测类入口（tools/test.py）import pointops；NPU 评测环境未提供该 CUDA 扩展，import 即失败，评测启动被阻塞。

## Analysis

- 依赖分两层处理：import 层只需满足依赖声明（预注册空模块即可通过 import）；功能层需要真实语义替代（KNN 查询用 PyTorch 原生 cdist+topk 实现），且仅评测路径需要，训练路径不使用该 fallback。

## Change

- tools/test.py 在 import 前预注册空模块：`sys.modules['pointops'] = ModuleType('pointops')`（需 `from types import ModuleType`）。
- evaluator.py 提供 `_knn_query_fallback`：逐 batch 用 cdist + topk 实现与 pointops 等价的 KNN 查询，评测路径调用点改走该 fallback。

## Verification

- 评测链路在含此修改的环境下跑通并产出评测结果。证据级别：原始贡献者实测（链路级整体跑通；未做单点隔离复验）。

## Limits

- mock 为空模块：任何未被 fallback 覆盖的 pointops 调用会以 AttributeError 暴露，需按报错逐点补 fallback。
- fallback 仅覆盖评测路径使用的查询接口，不可直接用于训练路径；cdist+topk 逐 batch 实现性能低于 CUDA 扩展。
- 推理交付链路采用完整替换库方案（另见 `../../inference/npu-side/pointops-torch-npu-bootstrap.md`），与本条的 mock+fallback 是两条独立路线，勿混用。
