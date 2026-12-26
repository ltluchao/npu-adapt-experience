---
type: Experience
kind: fix
id: bevfusion/custom.od.r2/atlas-900-a3-ascend-910c/training/cpu-side/convert-ckpt-metadata-strict-check
title: 转换后 ckpt _metadata 版本戳过期：spconv 跳过布局变换致权重随机初始化（strict=False 静默）
summary: r2 交付准备阶段发现 GPU ckpt 经 spconv shim 转换后 loss 静默升高、无任何报错。根因：state_dict._metadata 版本戳过期 → spconv shim 跳过键布局变换 → size mismatch 被 strict=False 静默跳过 → 该批权重实际保持随机初始化。修复：convert_ckpt.py 按 --config 现场构建模型取基准 _metadata 逐条对齐（修正 39 条），转换后磁盘重载自检 (mismatch,missing,unexpected)=(0,0,0)→PASS（转换前自检 mismatch=21；实测输出经交付使用说明留档转述），FAIL 即拒绝产物。冒烟 100 iter 通过、loss 正常；逐权重前后对照未留存，数值不变性由实现保证（仅改设备标签与版本戳）。设备标签清理部分另见 `convert-ckpt-device-label-cleanup.md`。
model: bevfusion
version: custom.od.r2
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [checkpoint, metadata, spconv, strict-load, bevfusion, component-reuse, bevdepth]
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

- 目标检测权重转换使用定制检测工程，复用了 BEVFusion 系稀疏编码与融合组件，以及 BEVDepth 系视角变换。
- r2 交付准备阶段（补丁集，含 10000clips 配置与 resume 修复；补丁集与镜像内部标识已脱敏）：GPU ckpt 需经 spconv shim 权重转换后才可在 NPU 加载；早期转换产物加载后训练 loss 明显升高、全程无报错，权重疑似未正确生效。

## Analysis

- 根因（本条）：spconv shim 的键布局变换以 state_dict._metadata 中的版本戳为触发条件；转换工具沿用旧 _metadata 时版本戳过期 → shim 跳过对应键的布局变换 → 加载时 size mismatch；加载若用 strict=False，mismatch 键被静默跳过 → 该批权重实际保持随机初始化，loss 升高但无任何报错。该“静默跳过→随机初始化”机理另有独立实证：旧版格式 ckpt 在训练式加载下约 30 个 spconv 权重因布局差异（(32,3,3,3,4) vs (3,3,3,4,32)）被静默跳过、编码器随机初始化（交付续训定位记录留档）。
- 加重因素：strict=False 是适配期常用配置（容忍非关键键差异），恰好把"布局变换被跳过"这一致命差异也静默掉了。
- 转换脚本曾自检 mismatch=21（修复前产物），证明确有 21 个键被静默跳过。

## Change

- convert_ckpt.py 的元数据处理与闭环自检（关键行为，交付工具原文留存）：按 --config 以训练同款导入顺序现场构建模型，取其 `state_dict()._metadata` 作基准；缺 _metadata 时以基准整体重建，否则逐条 `if k in ref_md and sd._metadata[k] != ref_md[k]: sd._metadata[k] = dict(ref_md[k])` 对齐（实测修正 39 条）；转换后从磁盘重新加载产物做 strict=False 加载检查（size mismatch 会 raise，按计数捕获），(mismatch,missing,unexpected)=(0,0,0)→PASS，否则 SystemExit 拒绝产物。
- 与 --config 必须同结构：基准 _metadata 来自同结构模型实例，配置不一致会引入错误基准，自检 FAIL。

## Verification

- 实测口径（文档转述的实测输出：交付使用说明“输出解读”块留档，非原始 stdout 日志；可对现有 ckpt 以 CPU 重跑该工具复现——不占卡、仅需 CPU 与约 2GB 内存）：转换前自检 mismatch=21 → 修复后转换产物自检 mismatch=0 missing=0 unexpected=0 -> PASS；_metadata 以模型为准修正 39 条。
- 加载闭环：磁盘重载产物全零 → 全部权重实际进入模型，不再有静默跳过。
- 功能冒烟：转换产物 10000clips 冒烟 100 iter 通过、loss 正常。
- 记录边界：逐权重转换前后对照与 GPU 对照未留存；数值不变性由实现保证（本条仅改设备标签与版本戳，不动张量数值，采样张量 shape+sha256 输出辅助核对）。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。先核对目标 spconv 的布局和版本迁移逻辑，不能照搬其他模型的版本戳。
- torch.save 字节级非确定性：同内容两次保存 md5 可不同，产物一致性以张量级校验为准。
- 本工具不做真布局迁移/键名重映射：此类输入自检 FAIL 并拒绝产物（宁可失败不可静默）。
- strict=False 的静默风险具有普遍性：任何"跳过键"类修复都应配加载后自检全零的闭环。
