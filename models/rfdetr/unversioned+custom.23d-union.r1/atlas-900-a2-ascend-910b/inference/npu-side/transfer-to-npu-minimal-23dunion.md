---
type: Experience
kind: fix
id: rfdetr/unversioned+custom.23d-union.r1/atlas-900-a2-ascend-910b/inference/npu-side/transfer-to-npu-minimal-23dunion
title: 23D union 链路 RF-DETR transfer_to_npu 直通 + 依赖锁定
summary: 23D 联合推理（RF-DETR + 3D box 后处理）为纯 torch → 入口脚本（通用名 autolabel_rfdetr.py）头部 3 行直通；dockerfile 锁 supervision 0.26.1 / peft 0.16.0 / transformers 4.44.2 / pycocotools 2.0.10 / pydantic 2.11.7 组合；在 Atlas 900 A2 / Ascend 910B 实际交付验证。
model: rfdetr
version: unversioned+custom.23d-union.r1
target: atlas-900-a2-ascend-910b
stage: inference
side: npu-side
category: launcher
status: verified
tags: [transfer-to-npu, rf-detr, 23d-union, supervision]
stack_npu: Atlas 900 A2 / Ascend 910B
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.3.rc1-910b（A2 基础镜像）"
stack_driver: unknown
stack_torch: "2.6.0+cpu"
stack_torch_npu: "2.6.0.post3"
stack_framework: 定制标注训练框架 + supervision 0.26.1 + peft 0.16.0 + transformers 4.44.2 + pycocotools 2.0.10 + pydantic 2.11.7
updated: 2026-12-25
---

## Context

- 23D 联合推理后处理模块：RF-DETR 2D 检测 + 3D box 联合后处理，入口脚本以通用名 `autolabel_rfdetr.py` 指代。实际完成验证的硬件平台为 Atlas 900 A2 / Ascend 910B。

## Analysis

- 链路无自定义 CUDA 算子，`transfer_to_npu()` 直通迁移即可；真正的兼容性约束在后处理生态依赖的版本组合：supervision 必须锁 0.26.1——更高版本的 supervision API 与该链路旧 detection 结果解析逻辑不兼容（按原始交付记录的版本锁定结论），peft 0.16.0 / transformers 4.44.2 / pycocotools 2.0.10 / pydantic 2.11.7 同为 dockerfile 逐项锁定组合。

## Change

- 23D 联合推理入口补丁（520 B）：入口脚本头部 `import torch_npu` + `transfer_to_npu()`（3 行）。
- dockerfile：FROM cann:8.3.rc1-910b + torch 2.6.0+cpu + torch_npu 2.6.0.post3 + supervision 0.26.1 / peft 0.16.0 / transformers 4.44.2 / pycocotools 2.0.10 / pydantic 2.11.7 版本锁定组合。

## Verification

- 23D 联合推理镜像在 Atlas 900 A2 / Ascend 910B 实际交付跑通（status: verified 依据）。证据级别：原始贡献者交付实测。
- 原始交付记录另注明：同一镜像在 A3（Atlas 900 A3 SuperPoD）运行未通过，A3 需容器内补装 CANN kernels 包后迁移重验（未执行）。

## Limits

- 仅在 Atlas 900 A2 / Ascend 910B 验证；A3 未验证通过，上 A3 需按上述迁移路径重验。
- supervision 必须锁 0.26.1，升级需回归后处理解析；原始交付记录未留存 supervision 不兼容的具体报错栈。
