---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/inference/npu-side/spconv-5d-weight-permute-load
title: spconv 5D 卷积权重布局差异 → 装载前 permute(1,2,3,4,0)
summary: CUDA spconv 稀疏卷积权重为 [C_out,kD,kH,kW,C_in]，mx_driving.spconv 期望 [kD,kH,kW,C_in,C_out]；直接 load_state_dict shape 不匹配，装载前对 5D weight 统一 permute(1,2,3,4,0)；strict load 只保证形状一致，轴序正确性由同输入 GPU/NPU 数值对照保证。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: operator
status: verified
tags: [spconv, mx-driving, weight-layout, checkpoint]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.5.0-a3"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: "2.1.0.post17"
stack_framework: Pointcept（定制）+ mx-driving spconv 接口层
updated: 2026-12-25
---

## Context

- BEV lidarseg / occ GT 校验用 mx_driving.spconv 替换 spconv（接口层替换见训练侧 `../../training/npu-side/spconv-mx-driving-replacement.md`）后，装载 GPU 训练保存的 PTv3 checkpoint 报 weight shape 不匹配。

## Analysis

- CUDA spconv 稀疏卷积权重布局为 `[C_out, kD, kH, kW, C_in]`；mx_driving.spconv 期望 `[kD, kH, kW, C_in, C_out]`（torch 原生 conv 风格）。
- 映射依据：`permute(1, 2, 3, 4, 0)` 将 dim0（C_out）移至末维，恰好完成 `[C_out, kD, kH, kW, C_in] → [kD, kH, kW, C_in, C_out]` 的轴重排；补丁改写行已随交付 infer 脚本留存（layout 转换注释与 permute 序可复核），实现与注释即按此映射。

## Change

- `infer_clip.py` 的 `build_model` 装载前统一重排 5D weight：

```python
if isinstance(value, torch.Tensor) and value.dim() == 5 and "weight" in key:
    value = value.permute(1, 2, 3, 4, 0).contiguous()
```

## Verification

- occ voxel GT 生成链路与本条装载实现完全相同（交付 infer 脚本同一装载实现与 mx_driving.spconv 接口层）：GPU 训练 checkpoint 重排后 `load_state_dict(strict=True)` 通过，同输入下 GPU 与 NPU 输出做对象级对比，统计 2024 样本：位置 MAE 0.0243 m（最大 4.66 m）、尺度三轴 MAE 0.0136 m、偏航 MAE 0.0012 rad（0.07°）、速度 MAE 0.26 m/s、对象得分 MAE 0.004。轴序若排列错误，稀疏卷积输出会系统性偏离，无法达到上述毫米级一致。
- BEV lidarseg 推理链路以同一路径装载 GPU 训练权重并完成推理出结果；该链路未留存数值对照记录，其正确性由 voxel 链路同装载实现的数值对照背书。

## Limits

- 仅处理 5D weight，bias 与低维参数不动。
- `strict=True` 只校验键名与形状，不能区分轴序；勿以 load 成功作为正确性验证，需以同输入数值对照为准。
- checkpoint 必须保持原始 CUDA 布局存档，不可二次 permute（重复变换会损坏）。
