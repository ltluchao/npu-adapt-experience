---
type: Experience
kind: fix
id: internimage/unversioned+custom.od-2d.r1/atlas-900-a3-ascend-910c/inference/npu-side/mmdataparallel-bypass-capability-hardcode
title: 推理入口绕开 MMDataParallel 包装（CUDA 语义阻断 NPU 迁移）
summary: 单卡推理不需要也不该用 mmdet 的 MMDataParallel 包装（CUDA 语义） → 删包装改 model.to('npu:0') + transfer_to_npu()，端到端对照中数值字段 MAE=0，遮挡标志存在差异。capability 查表落空是同次交付的另一独立问题，另见 `cuda-capability-shm-size-hardcode.md`。
model: internimage
version: unversioned+custom.od-2d.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: launcher
status: verified
tags: [mmdata-parallel, transfer-to-npu, entry-point]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.3.rc1-910b"
stack_driver: unknown
stack_torch: "2.6.0+cpu"
stack_torch_npu: "2.6.0.post3"
stack_framework: mmdet 2.28.1 + mmcv-full 1.7.2 + OpenGVLab InternImage
updated: 2026-12-25
---

## Context

- 定制标注模型库的 2D flash 推理入口脚本 `<INFERENCE_ENTRY>.py` 用 `MMDataParallel(model, device_ids=…)` 包装模型（mmdet 的单卡数据并行封装，CUDA device 语义）。
- 同次交付中插件侧的 capability 查表落空为另一独立问题，另见 `cuda-capability-shm-size-hardcode.md`。

## Analysis

- 推理是单卡直跑，MMDataParallel 的 CUDA device 语义在 NPU 上没有意义且会阻断 `.to('npu:0')` 迁移。

## Change

- 推理入口脚本：删 `MMDataParallel` 包装，改 `model.to('npu:0')` + 头部 启用 `torch_npu.contrib.transfer_to_npu` 迁移适配。

## Verification

- flash 推理在 NPU 跑通；与 `dcnv4-torch-pure-dropin.md` 条目共用同一次端到端验证：GPU vs NPU 输出 JSON 框数全等、数值字段 MAE=0，部分遮挡标志不同，不能推断文件完全一致。

## Limits

- 仅覆盖单卡推理路径；多卡推理如需并行要另行封装（本交付未涉及）。
- 关联条目：`cuda-capability-shm-size-hardcode.md`（capability 查表落空与硬编码绕过）。
