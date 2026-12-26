---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/spconv-mx-driving-replacement
title: spconv → mx_driving.spconv 接口层替换 + replace_feature monkey-patch
summary: spconv 只支持 CUDA → occ.patch L1439-1452 用 `import mx_driving.spconv as spconv` + `from mx_driving.modules.sparse_modules import is_spconv_module` 替换；mx_driving SparseConvTensor 缺 replace_feature → monkey-patch `_replace_feature`；7 个模型文件条件导入（structure.py/modules.py/ptv3m1_base.py/oacnns/spconv_unet v1m1-v1m3）。16die 训练跑通 loss 4.47 起步正常下降。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: verified
tags: [spconv, mx-driving, sparse-conv, monkey-patch]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）+ mx-driving 1.0.0 + torch_scatter 2.1.2 + torch-geometric 2.7.0 + triton-ascend 3.2.0
updated: 2026-12-22
---

## Context

- PointTransformerV3 稀疏主干依赖 spconv，NPU 环境报 `ImportError: No module named 'spconv'`。

## Analysis

- spconv 只支持 CUDA；NPU 侧需整体替换为 mx-driving 的 spconv 接口层。

## Change

- occ.patch L1439-1452：`import mx_driving.spconv as spconv` + `from mx_driving.modules.sparse_modules import is_spconv_module`。
- mx_driving SparseConvTensor 缺 `replace_feature` → monkey-patch：`def _replace_feature(self, feature): self.features = feature; return self`。
- 7 个模型文件条件导入：structure.py、modules.py、ptv3m1_base.py、oacnns、spconv_unet v1m1~v1m3。

## Verification

- 16die 训练跑通，loss 4.47 起步正常下降。

## Limits

- mx_driving spconv 是接口兼容层非完整实现，性能与覆盖面有差异。

