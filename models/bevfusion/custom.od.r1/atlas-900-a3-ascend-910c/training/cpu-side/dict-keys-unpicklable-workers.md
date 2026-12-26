---
type: Experience
kind: fix
id: bevfusion/custom.od.r1/atlas-900-a3-ascend-910c/training/cpu-side/dict-keys-unpicklable-workers
title: "`cannot pickle 'dict_keys' object`：spawn 多 worker 启动崩溃修复（class_names 转 list）"
summary: 多卡训练被迫 workers_per_gpu=0（每 iter 主进程同步取数、约一半时间等数据），开多 worker 即报 `TypeError: cannot pickle 'dict_keys' object`——spawn DataLoader worker 需 pickle 整个 dataset，nuscenes DetectionConfig.class_names 为 dict_keys 不可 pickle（并非 NPU 不支持多 worker）→ 包装 config_factory 将 class_names 转 list（仅评估使用字段，语义等价），崩溃消除、多 worker 正常启用；附带观测：workers 0→4 后数据等待与单步耗时明显下降（提速数对未留存，不作定量结论）。
model: bevfusion
version: custom.od.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [pickle, dataloader-workers, spawn, bevfusion, component-reuse, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.6.0+cpu（GPU 基线 PyTorch 2.1.0a0 CUDA12.1）"
stack_torch_npu: "2.6.0.post5"
stack_framework: mmdet 2.28.2 + mmcv-full 1.7.2（FORCE_NPU=1 源码编译）+ mx-driving（含 kernel 修复版）+ spconv shim
updated: 2026-12-26
---

## Context

- 目标检测训练使用定制检测工程，复用了 BEVFusion 系稀疏编码与融合组件，以及 BEVDepth 系视角变换。
- 最初 workers_per_gpu 只能设 0（每 iter 主进程同步取数）：data_time 与单迭代耗时高企、约一半时间在等数据（当时数对未留存，见 Verification）；一旦开多 worker 即报 `TypeError: cannot pickle 'dict_keys' object`。

## Analysis

- spawn 模式下 DataLoader worker 启动需 pickle 整个 dataset 对象；nuscenes `DetectionConfig.class_names` 是 dict_keys 类型，不可 pickle——这才是当初被迫关 worker 的原因，并非 NPU 不支持多 worker。

## Change

- 训练入口包装 nuscenes config_factory，将 class_names 统一转 list（该字段仅评估用途，dict_keys→list 语义等价）：

```python
import nuscenes.eval.detection.config as _nusc_det_cfg
_orig_config_factory = _nusc_det_cfg.config_factory

def _picklable_config_factory(*args, **kwargs):
    cfg_ = _orig_config_factory(*args, **kwargs)
    if not isinstance(getattr(cfg_, "class_names", None), list):
        cfg_.class_names = list(cfg_.class_names)
    return cfg_

_nusc_det_cfg.config_factory = _picklable_config_factory
```

- 数据集适配模块（内部文件名脱敏）在 `__init__` 内局部 `from ... import config_factory`，每次构造数据集时才解析模块属性——因此对模块属性打 patch 能在实际 import 生效路径上生效。

## Verification

- 崩溃修复：workers 0→4 后 pickle 报错不再出现，spawn + workers_per_gpu=4 多卡稳定运行、无死锁（8 卡实测）。
- 附带观测（定性）：workers 0→4 后数据等待与单步耗时明显下降、多 worker 正常启用；原引用的提速数对（data_time 1.7→0.2s、iter 3.3→1.9s、~1.7×）与 GPU 基线对照（data_time 0.13s）未在留存日志/文档中复得（现存日志卡数与配置不同、口径不可比），本条不作定量断言。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。适用于需要序列化数据集的 worker，先定位无法序列化的字段。
- patch 必须打在 dataset 模块实际 import 生效的路径上；全局 monkey-patch 若早于真实 import 会被覆盖。
- 记录边界：workers=0/4 的 loss/输出一致性回归未单独留存，本条不对其作一致性断言；1.7× 提速数对亦未留存（现存日志口径不可比）。
