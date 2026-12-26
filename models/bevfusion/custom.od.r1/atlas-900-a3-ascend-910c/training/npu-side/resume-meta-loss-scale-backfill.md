---
type: Experience
kind: fix
id: bevfusion/custom.od.r1/atlas-900-a3-ascend-910c/training/npu-side/resume-meta-loss-scale-backfill
title: mmcv 1.7.2 resume 不回填 fp16 loss_scaler meta：mmdet_train.py 回填补丁（含单测与 resume 实测日志）
summary: mmcv 1.7.2 的 resume 流程不回填 meta 中的 fp16.dynamic loss_scaler 状态，断点续训后精度状态延续依赖手动处理 → mmdet_train.py resume 后用 torch.load(...).get('meta') 回填 fp16.dynamic loss_scaler，旧格式 ckpt（无 meta）跳过以防 KeyError。该补丁随 r2 交付；单测脚本与 resume smoke 原始日志留存（"resumed from epoch: 1, iter 99999" 后 loss scale 恢复生效、非冷启动），status=verified。
model: bevfusion
version: custom.od.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: dtype
status: verified
tags: [resume, fp16, loss-scale, mmcv, bevfusion, component-reuse, bevdepth]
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
- FP16 训练采用固定 loss_scale，长稳训练依赖 --resume-from 断点续训；mmcv 1.7.2 的 resume 流程不回填 meta 中的 fp16 loss_scaler 状态（原始记录表述：resume 不回填 meta）。

## Analysis

- mmcv 1.7.2 将 fp16 训练状态（fp16.dynamic loss_scaler）保存在 ckpt meta 中，但其 resume 流程未把该状态回填至 runner，续训后 loss_scaler 状态与断点前不一致；旧格式 ckpt 无 meta 时直接回填会触发 KeyError。

## Change

- mmdet_train.py resume 后从 ckpt meta 回填 fp16.dynamic loss_scaler 状态；旧格式 ckpt（无 meta）跳过回填以防 KeyError。交付补丁 hunk 原文留存（mmdet_train.py）：mmap 方式 torch.load 取 meta → 回填 runner.meta['fp16']（补丁注释：mmcv 1.7.2 IterBasedRunner.resume 不回填 self.meta，上游缺陷）。结构示意（按交付补丁整理，非逐行原文）：

```python
ckpt = torch.load(resume_path, map_location="cpu")
meta = ckpt.get("meta") or {}
if "fp16" in meta:
    # 将 meta["fp16"]["dynamic"]["loss_scaler"] 状态回填至 runner
    ...
# 无 meta 的旧格式 ckpt 直接跳过，防 KeyError
```

## Verification

- 已实测（原始日志留存）：resume smoke 日志留存 "resumed from epoch: 1, iter 99999"（2026-09-14 13:24），其后出现 "Loss scaler reducing loss scale to 16384.0"——loss_scaler 恢复生效、非冷启动。
- 单测留存：test_scaler_resume_fix.py 对含 meta 的 ckpt（iter_100000.pth）验证 mmap 加载 meta→回填→Fp16OptimizerHook.before_run 恢复后 scale 为断点值（32768）而非 init 2048。
- 对照口径：无修复时 fp16=dynamic 冷启动首 iter loss 6.77→5.0（适配记录留存）。
- 剩余边界：旧格式 ckpt（无 meta）resume 不报 KeyError 的回归未单独留存。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。先确认当前训练器是否已恢复缩放器状态，避免重复覆盖。
- 回填逻辑按交付补丁 hunk 整理（mmap 加载），具体键路径以实际 ckpt 结构为准。
- status 说明：已按单测与 resume smoke 实测（原始日志留存）由 draft 升为 verified。
