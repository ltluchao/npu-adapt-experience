---
type: Experience
kind: fix
id: internimage/unversioned+custom.od-2d.r1/atlas-900-a3-ascend-910c/inference/npu-side/dcnv4-torch-pure-dropin
title: DCNv4 CUDA 扩展 → 纯 torch drop-in 重写（grid_sample 路径）
summary: InternImage 的 DCNv4 CUDA 扩展无法在 NPU 编译 → 交付 dcnv4_torch_impl 四文件 drop-in shim（484 行）：pack/split_offset_mask 8 通道对齐、_get_reference_points、remove_center、F.grid_sample(bilinear,zeros) + mask 加权；验证 clip 上 GPU vs NPU 输出逐位一致（MAE=0）。
model: internimage
version: unversioned+custom.od-2d.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: operator
status: verified
tags: [dcnv4, deformable-conv, grid-sample, pure-torch, drop-in]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.3.rc1-910b（A2 基础镜像，A3 按 README 装 kernels 包迁移）"
stack_driver: unknown
stack_torch: "2.6.0+cpu"
stack_torch_npu: "2.6.0.post3"
stack_framework: mmdet 2.28.1 + mmcv-full 1.7.2（预编译 aarch64 whl COPY）+ timm>=0.9.0 + numpy==1.23.5 + OpenGVLab InternImage（ops_dcnv3 目录）
updated: 2026-12-25
---

## Context

- 定制标注模型库的 flash InternImage 推理链依赖 OpenGVLab DCNv4 CUDA 扩展（`import DCNv4`）。
- NPU 无法编译该 CUDA 扩展，模型无法构建。

## Analysis

- DCNv4 的 deformable 采样数学上可用原生 torch 表达：offset 网格 + 参考点 + `F.grid_sample`（bilinear、zeros padding、align_corners=False）+ mask 加权求和。
- DCNv4 相对 DCNv3 的两个关键差异必须保留：① aggregation mask 不做 softmax（直接线性输出加权）；② offset 与 mask 打包为单一 `offset_mask` 通道，且通道数按 8 对齐（`ceil(K*3/8)*8`）。

## Change

- 交付的 NPU 适配补丁新增 `dcnv4_torch_impl` 四文件 drop-in shim（+484 行；PYTHONPATH 指向推理链 DCNv4 扩展目录下的 `dcnv4_torch_impl`）：
  - `DCNv4/__init__.py`：shim `from dcnv4_torch.module import DCNv4`（包名对齐原 import）；
  - `dcnv4_torch/dcnv4.py`（286 行核心）：`pack_offset_mask` / `split_offset_mask`（8 对齐 padding）、`_get_reference_points`、`_generate_dilation_grids`、`remove_center` 索引剔除、`F.grid_sample` 采样与 mask 加权输出；
  - `dcnv4_torch/module.py`（169 行 nn.Module）：offset_mask Linear、`center_feature_scale`、`without_pointwise` 开关，与 CUDA 版构造参数对齐。

## Verification

- 内部标注数据的一条验证 clip（clip 名与帧/框样本明细按脱敏要求不公开）：GPU vs NPU 输出 JSON 框数全等、数值 MAE=0 / max=0 / p95=0（逐位一致；md5 不同仅来自 3 帧 occluded 标志翻转）。

## Limits

- grid_sample 路径在大 offset/dilation 边界行为与 CUDA kernel 可能有细微差（本模型输入下未观测到）。
- 未验证（推断，无实测数据留存）：纯 torch 实现无 fused kernel，吞吐可能低于 CUDA 版，未做过任何吞吐测量；上量如遇吞吐瓶颈，可评估 mx_driving deformable 算子替换再对齐。
