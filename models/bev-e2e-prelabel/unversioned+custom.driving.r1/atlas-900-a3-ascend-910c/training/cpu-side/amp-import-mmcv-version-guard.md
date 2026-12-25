---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.driving.r1/atlas-900-a3-ascend-910c/training/cpu-side/amp-import-mmcv-version-guard
title: torch.cuda.amp.autocast_mode 导入迁移与 mmcv 版本上限放宽
summary: torch_npu 环境下 torch.cuda.amp.autocast_mode 导入失败、mmdet3d/__init__.py 报 mmcv 版本检查失败（容器 1.7.2 > 上限 '1.7.0'）；try/except 迁移到 torch.amp.autocast，mmcv_maximum_version '1.7.0'→'1.8.0'。
model: bev-e2e-prelabel
version: unversioned+custom.driving.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [amp, import-migration, mmcv-version]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.0.RC 系"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: 2.1.0.post17
stack_framework: mmdet 2.28.1 + mmdet3d 1.0.0rc4 + mmcv-full 1.7.2
updated: 2026-12-22
---

## Context

- BEV 行车 e2e 启动即报：torch.cuda.amp.autocast_mode 在 torch_npu 环境导入失败；mmdet3d/__init__.py 版本检查拦截容器内 mmcv-full 1.7.2。

## Analysis

- torch 2.1 + torch_npu 组合下旧 AMP 子模块路径不可用，API 已迁到 torch.amp；mmcv 版本上限是上游写死的防御值，实际 1.7.2 兼容。

## Change

  ```python
  try:
      from torch.cuda.amp.autocast_mode import autocast
  except ImportError:
      from torch.amp import autocast
  ```
- mmcv_maximum_version `'1.7.0'` → `'1.8.0'`。

## Verification

- 训练正常进入 AMP 路径，版本检查放行。

## Limits

- 放宽版本上限前需确认新版本行为兼容（本例 1.7.2 与 1.7.0 行为一致）；上限放宽要写明理由，防止后续盲目上调。

