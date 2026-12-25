---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/sparse-custom-fwd-fp32-cast
title: mx-driving 稀疏自定义算子前向强制 fp32：custom_fwd cast_inputs
summary: mx_driving 自定义稀疏算子（SubMConvFunction / ScatterMaxFunction.forward）经 torch.autograd.custom_fwd 注册，交付入口以 cast_inputs=torch.float32 将其前向输入统一升为 fp32，规避自定义算子在低精度输入下未经验证的数值风险。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: dtype
status: verified
tags: [custom-fwd, fp32, sparse-op, mx-driving]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）+ mx-driving 1.0.0
updated: 2026-12-25
---

## Context

- 训练/评测链路使用 mx_driving 提供的自定义稀疏算子；其前向在 NPU 上对半精度输入的数值表现未经验证，交付入口对该算子前向统一强制 fp32。

## Analysis

- `torch.autograd.custom_fwd(cast_inputs=torch.float32)` 的公开语义：被修饰的前向在执行前将所有浮点输入自动升为 fp32，属于框架层保证的转换，不依赖算子内部实现。
- 目的是用框架级 cast 规避自定义算子在低精度输入下的未验证数值风险；原始适配记录未附 fp16/fp32 单点对照，本条只描述机制与取舍。

## Change

- 对 mx_driving 稀疏自定义算子前向注册 cast：

```python
custom_fwd(fwd=mx_driving.ops.sparse_functional.SubMConvFunction.forward,
           cast_inputs=torch.float32)
```

- ScatterMaxFunction.forward 同款处理。

## Verification

- 该 cast 随训练/评测链路整体跑通并产出结果。证据级别：原始贡献者实测（链路级；无 fp16/fp32 单点 A/B 精度对照）。

## Limits

- 全 fp32 cast 提高数值稳健性，但增加显存与带宽开销；未量化该开销。
- cast 仅覆盖被 custom_fwd 包住的 forward，未覆盖链路中其他低精度路径。
- 未验证该算子直接以 fp16 输入运行的行为，如需半精度应先做单点精度对照。
