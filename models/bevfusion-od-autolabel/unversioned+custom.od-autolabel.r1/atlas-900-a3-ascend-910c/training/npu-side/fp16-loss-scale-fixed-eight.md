---
type: Experience
kind: fix
id: bevfusion-od-autolabel/unversioned+custom.od-autolabel.r1/atlas-900-a3-ascend-910c/training/npu-side/fp16-loss-scale-fixed-eight
title: FP16 多卡 iter5~8 连续 overflow：固定 loss_scale=8.0 规避
summary: FP16 训练 scale=32 时多卡 iter5~8 连续 overflow 跳步（单卡正常）→ 固定 loss_scale=8.0 后消除。10-iter 短测矩阵本体未留存，按留存成分重述：fork+dynamic→线程死锁/多卡 DDP iter2 229 个 nan 参数（spawn 安全）；dynamic 65536 逐级减半至 8192 后自稳；20k run 溢出 skip 84/20001（scale 2048↔1024 回退自愈）。取值依据（推断）：固定 scale=8.0 见于交付 config 变更；量化换算推导未留存，不作量化推导断言。50000-iter 全量训练完整完成（留存日志邻近终值 loss 3.6885 / 4.3468，Iter 41751/44115）。BF16 不可用。resume 回填 meta 另见 `resume-meta-loss-scale-backfill.md`。
model: bevfusion-od-autolabel
version: unversioned+custom.od-autolabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: dtype
status: verified
tags: [fp16, loss-scale, overflow]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.6.0+cpu（GPU 基线 PyTorch 2.1.0a0 CUDA12.1）"
stack_torch_npu: "2.6.0.post5"
stack_framework: mmdet 2.28.2 + mmcv-full 1.7.2（FORCE_NPU=1 源码编译）+ mx-driving（含 kernel 修复版）+ spconv shim
updated: 2026-12-25
---

## Context

- FP16 训练：loss_scale=32（及当时的 dynamic 配置）时多卡 iter5~8 连续 overflow 跳步，单卡 scale=32 正常；训练口径 AdamW lr=1e-4 wd=1e-3（GPU 原配 1e-7 系历史错误，迁移时修正）、seed10、FP16。

## Analysis

- 成分化表述（10-iter 短测矩阵本体未留存，以下为各成分的留存记录）：fork+dynamic→线程死锁/多卡 DDP iter2 产生 229 个 nan 参数（spawn 安全）；dynamic 初值 65536 逐级减半至 8192 后自稳（10-20 iter 恢复）；20k-iter run 溢出 skip 84/20001（0.42%），scale 2048↔1024 回退自愈。"spawn+scale32→多卡 6/10 overflow、spawn+scale8→10/10 正常"类格点原始记录未检索到，本条不再作为记录数据引用。
- 可归因结论（进一步收窄）：scale=8 固定后多卡训练稳定——100-iter 冒烟与 50000-iter 全量完整完成有留存支撑；scale=32 多卡 overflow 的格点数据未留存，仅作短测背景；dynamic 仅在 fork 下测过、与 fork 自身问题混杂，"dynamic scaler 多卡不稳定"的因果结论证据不足，本条不作此断言。
- 取值依据（推断，量化推导记录未留存）：固定 loss_scale=8.0 直接见于交付 config 变更（-fp16=dynamic → +fp16=loss_scale=8.0）；留存配置注释另载 10000clips config 采用 init_scale=2048（NPU 稳定值、16k iter 零溢出、保留 dynamic 自愈 growth_interval=2000）。fp16 上限 65504 的阈值换算类推导不再作为条目内容。

## Change

- config 的 fp16 段固定 `loss_scale = 8.0`（GPU 原配 dynamic 不沿用）。
- resume 时回填 fp16 loss_scaler 状态的配套补丁已拆分另立：`resume-meta-loss-scale-backfill.md`。

## Verification

- 固定 scale=8 后：多卡 100 iter 冒烟通过（iter8 偶发 1 次 overflow 自动恢复，属预期）；50000-iter 全量训练完整完成——留存的多机全程日志（run-train-xdie.sh 口径，2026-08-01~08-02）给出邻近终值 loss：Iter[41751/50000] 3.6885、Iter[44115/50000] 4.3468、Iter[38966/50000] 4.3468（原始日志留存；为邻近终值读数、非第 50000 iter 逐值输出；原稿"两次独立终值"表述按日志口径修正）。
- 记录边界：未做"同 spawn 同卡数 dynamic vs 固定 8/32 的重复对照"实验（记录内无该数据）；数值正确性间接支撑为算子层数值等价性单测（voxelize bit-exact、sigmoid_focal_loss diff=0.0、bev_pool_v3 修复前后输出一致）；原稿引用的 GPU 基线对照（GPU loss@36298=4.4794、NPU 同 iter 段 3.82~4.08）原始出处未在留存记录中复得，本条不再作该定量对照断言。

## Limits

- BF16 不可用：mx-driving 自定义算子收 BF16 会 hang，只能用 FP16。
- 对照：bev-e2e-multitask 同栈 fp16=dynamic 反而成功（见 `../../../../../bev-e2e-multitask/unversioned+custom.multitask.r1/atlas-900-a3-ascend-910c/training/npu-side/sparse-encoder-autocast-fp32.md`）——dynamic 与固定 scale 需逐模型验证。
- scale=32 在单卡正常、多卡失败的机理（溢出链与卡间数值分布的关系）未做定量分析，记录为现象层。
