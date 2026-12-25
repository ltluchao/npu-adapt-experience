---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/training/cpu-side/pythonpath-append-not-overwrite
title: PYTHONPATH 追加而非覆盖（覆盖会丢 CANN tbe 模块）
summary: 覆盖 PYTHONPATH 丢失 CANN tbe 路径报 OpCompileProcessor init failed（500001）；修复 export PYTHONPATH="sam3:.:${PYTHONPATH:-}"；配套 hydra 配置路径必须带 -c 全路径（不带 .yaml 会 MissingConfigException）。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [pythonpath, tbe, opcompile, hydra]
stack_npu: Ascend 910 单卡（/dev/davinci0）
stack_os: Ubuntu 22.04 aarch64
stack_python: "3.11"
stack_cann: 8.5.0-a3
stack_driver: 26.0.rc1
stack_torch: "2.7.1"
stack_torch_npu: 2.7.1.post11
stack_framework: EfficientSAM3 定制训练框架 v3 (timm 1.0.31 / hydra-core 1.3.2)
updated: 2026-12-22
---

## Context

- EfficientSAM3 训练入口需要把项目根与 sam3 包加入 PYTHONPATH；同时 CANN 的 TBE 算子编译模块也依赖 PYTHONPATH。

## Analysis

- `export PYTHONPATH=sam3:.` 这类覆盖式写法会把镜像内 CANN 预置的 tbe 路径挤掉，触发 `OpCompileProcessor init failed`（错误码 500001）。
- hydra 配置包路径不带 .yaml 后缀时会抛 MissingConfigException，必须以 `-c configs/stage3/mixed/<cfg>` 形式传全路径。

## Change

- 追加式注入：`export PYTHONPATH="sam3:.:${PYTHONPATH:-}"`；docker run 用一次性模式避免环境残留。

## Verification

- 算子编译器初始化成功，S6 训练跑通（loss 见 `../npu-side/hccl-backend-registration.md`）。

## Limits

- 镜像内 CANN 路径结构变化时需复核 tbe 模块实际位置。

