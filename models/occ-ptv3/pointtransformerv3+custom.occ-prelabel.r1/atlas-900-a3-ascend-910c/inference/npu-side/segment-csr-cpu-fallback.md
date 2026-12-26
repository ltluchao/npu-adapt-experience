---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/inference/npu-side/segment-csr-cpu-fallback
title: torch_scatter.segment_csr 无 NPU kernel → 强制 CPU 回退
summary: PTv3 SerializedPooling 的 torch_scatter.segment_csr（CSR reduce mean/max）只有 CPU/CUDA 实现，NPU 链路报错 → feat/coord 两处强制 .cpu() 计算再 .to(device) 搬回，正确性优先。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: operator
status: verified
tags: [torch-scatter, segment-csr, cpu-fallback, pooling]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.5.0-a3"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: "2.1.0.post17"
stack_framework: Pointcept（定制）+ torch_scatter
updated: 2026-12-22
---

## Context

- PTv3 `SerializedPooling` 下采样用 `torch_scatter.segment_csr(feat, idx_ptr, reduce="mean"/"max")` 按 CSR 区间归约；NPU 上该算子无实现，推理链路中断。

## Analysis

- torch_scatter 官方实现只覆盖 CPU/CUDA；CSR 归约在 NPU 侧无对应 kernel，短期无法用等价原生算子替换。

## Change

- my_fix.patch 将 SerializedPooling 的 feat 与 coord 两处归约强制 CPU 计算后搬回：

```python
torch_scatter.segment_csr(
    self.proj(point.feat)[indices].cpu(), idx_ptr.cpu(), reduce=self.reduce
).to(point.feat.device)
```

## Verification

- lidarseg 推理链路池化路径跑通；与训练侧同类折衷（torch_scatter 部分算子 CPU 化）行为一致。

## Limits

- 归约张量在 CPU↔NPU 来回搬运，点位量大时有性能损失；属正确性优先的折衷，后续可用等效 NPU 实现（sort+cumsum 分段归约）替换。
