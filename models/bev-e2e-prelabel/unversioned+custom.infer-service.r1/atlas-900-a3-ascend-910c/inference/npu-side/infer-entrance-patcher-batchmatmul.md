---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.infer-service.r1/atlas-900-a3-ascend-910c/inference/npu-side/infer-entrance-patcher-batchmatmul
title: redis 推理服务入口统一 Patcher(BatchMatmul + NumpyCompat)
summary: 预标注推理服务入口 infer_sdk_entrance.py 头部插入 mx_driving.patcher 四行组合补丁——Patcher().add(BatchMatmul).add(NumpyCompat).apply()，在服务进程导入期一次性修正 NPU bmm 行为差异与 numpy 语义调用。
model: bev-e2e-prelabel
version: unversioned+custom.infer-service.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: operator
status: verified
tags: [mx-driving, patcher, batch-matmul, numpy-compat, entrance]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.5.0-a3（CANN 8.5.0 + ATB 预装基础镜像）"
stack_driver: unknown
stack_torch: "2.6.0+cpu（infer_label）"
stack_torch_npu: "2.6.0.post3"
stack_framework: 定制 BEV 预标注框架 + mmengine 0.10.7 + 内部标注平台 SDK
updated: 2026-12-22
---

## Context

- BEV e2e 预标注推理以 redis 服务常驻（infer_label / infer_vma / bev_lidarseg 三镜像同构），入口 `redis_service/infer_sdk_entrance.py` 建模后直接跑 GPU 原代码路径。
- NPU 上批量矩阵乘与若干 numpy 语义调用行为差异导致结果异常/报错。

## Analysis

- mx_driving 提供运行时 monkey-patch 组合器 `mx_driving.patcher.Patcher`：`BatchMatmul` 修正 NPU bmm 行为，`NumpyCompat` 兼容 numpy 语义转换。
- 服务是常驻进程、模块只在导入期执行一次，patch 必须挂在入口最前才能覆盖全部下游导入。

## Change

- my_fix.patch 在 `infer_sdk_entrance.py` 头部插入：

```python
from mx_driving.patcher import Patcher, BatchMatmul, NumpyCompat
patcher = Patcher()
patcher.add(BatchMatmul).add(NumpyCompat)
patcher.apply()
```

## Verification

- infer_label / infer_vma / bev_lidarseg 三镜像在 NPU 出预标注结果；与训练侧 default_patcher 手法同源（见 driving 版 `../../../../unversioned+custom.driving.r1/atlas-900-a3-ascend-910c/training/npu-side/mmdet3d-cuda-ext-degradation.md`）。

## Limits

- patcher 是全局副作用；与模型仓的静态显式替换（见同目录 bev_pool_v3 条目）混用时注意 apply 顺序，避免二次包装。
- 服务重启才生效，热加载场景不适用。
