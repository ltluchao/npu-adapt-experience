---
type: Experience
kind: fix
id: internimage/unversioned+custom.od-2d.r1/atlas-900-a3-ascend-910c/inference/npu-side/cuda-capability-shm-size-hardcode
title: NPU 架构号查 GPU shm_size_dict 落空 → 硬编码 cuda_capability 绕过
summary: OpenGVLab InternImage 插件按 get_device_properties().major/minor 组 GPU capability 号查 shm_size_dict，NPU 架构号不在 GPU sm 表内导致查表落空、阻断启动 → 硬编码 cuda_capability="9.0" 绕过；该取值依据未随记录留存，档位语义未做针对性验证。
model: internimage
version: unversioned+custom.od-2d.r1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: environment
status: verified
tags: [device-capability, shm-size, hardcode, msda]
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

- OpenGVLab InternImage 的 flash 插件（`msda.py`）按 `get_device_properties().major/minor` 组 capability 号查 `shm_size_dict`（按 GPU sm 架构号建的表）。
- NPU 上按 GPU 表查 capability 落空，插件初始化被阻断。
- 本条与入口侧的 MMDataParallel 绕开是同次交付中的两个独立修复，入口侧另见 `mmdataparallel-bypass-capability-hardcode.md`。

## Analysis

- NPU 的 device properties 架构号与 GPU sm 号不是同一套编号，按 GPU 架构表查 capability 落空属设备语义差异，而非插件逻辑本身的问题。
- 事实（已核对交付代码）：`shm_size_cap` 在交付代码内无任何下游消费（全树检索仅命中 `msda.py` 自身的定义/赋值处），档位值未被实际执行路径消费；`shm_size_dict` 各档取值依据未随记录留存。
- 取值依据：硬编码选 "9.0" 的理由未随记录留存，推断为取表内合法键以解除启动阻断。

## Change

- `msda.py` 查表处硬插 `cuda_capability = "9.0"`，绕过按 device properties 组号查表。

## Verification

- 与 `dcnv4-torch-pure-dropin.md` / `mmdataparallel-bypass-capability-hardcode.md` 共用同一次端到端验证：硬编码在位时 flash 推理链在 NPU 跑通，GPU vs NPU 输出 JSON 框数全等、数值逐位一致（MAE=0）。
- 验证边界：该端到端结果只能证明硬编码未破坏本工作负载的启动与输出；不能证明 "9.0" 对应的 shm_size 档位语义正确，也未做按档位分支的针对性验证。

## Limits

- "9.0" 取值依据未留存；若后续代码路径实际消费 capability 档位（如按档位选择 kernel/共享内存配置），须补针对性验证或改为从 device properties 显式映射。
- 换卡型/换 CANN 版本需回看该硬编码。
