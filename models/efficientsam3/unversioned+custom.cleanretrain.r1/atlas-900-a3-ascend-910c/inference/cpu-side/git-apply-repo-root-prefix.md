---
type: Experience
kind: fix
id: efficientsam3/unversioned+custom.cleanretrain.r1/atlas-900-a3-ascend-910c/inference/cpu-side/git-apply-repo-root-prefix
title: git apply 必须在仓库根执行（子目录执行静默跳过且 exit 0）
summary: patch 所有路径带 code/efficientsam3/ 前缀，必须在仓库根执行 git apply；在子目录执行会静默跳过全部文件且退出码 0（假阳性），需用 --check 与文件落盘复核确认。
model: efficientsam3
version: unversioned+custom.cleanretrain.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: cpu-side
category: environment
status: verified
tags: [git-apply, patch, silent-failure]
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

- EfficientSAM3 交付补丁的路径统一带 `code/efficientsam3/` 前缀（对应交付包目录层级）。

## Analysis

- 在仓库子目录执行 `git apply` 时，所有路径前缀匹配不上 → git 静默跳过全部文件且退出码 0，使用者以为应用成功；后续训练实为未适配代码（见 `../../training/cpu-side/sanity-check-device-landing.md` 的表现）。

## Change

- 应用规程：在仓库根执行 `git apply --check` 确认可应用后 `git apply`；应用后抽样确认关键文件已变更。

## Verification

- 按 S3 推理对齐流程应用后，GPU 成品权重直跑 NPU 通过。

## Limits

- 前缀与交付包层级耦合；换交付结构时需同步检查补丁前缀。
