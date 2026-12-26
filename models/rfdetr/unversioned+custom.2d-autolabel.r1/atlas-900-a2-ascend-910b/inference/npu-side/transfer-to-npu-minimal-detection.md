---
type: Experience
kind: fix
id: rfdetr/unversioned+custom.2d-autolabel.r1/atlas-900-a2-ascend-910b/inference/npu-side/transfer-to-npu-minimal-detection
title: RF-DETR 纯 torch 模型 transfer_to_npu 直通 + 依赖组合
summary: RF-DETR 无自定义 CUDA 算子 → 适配只需 infer_rfdetr.py 头部 4 行（import torch_npu + transfer_to_npu）；真正的工作量在 dockerfile 依赖组合：torch 2.6.0+cpu + torch_npu 2.6.0.post3 + 内部标注平台 SDK（已脱敏）+ opencv 双版本并存；在 Atlas 900 A2 / Ascend 910B 实际交付验证。
model: rfdetr
version: unversioned+custom.2d-autolabel.r1
target: atlas-900-a2-ascend-910b
stage: inference
side: npu-side
category: launcher
status: verified
tags: [transfer-to-npu, rf-detr, dockerfile, opencv-dual, annotation-sdk]
stack_npu: Atlas 900 A2 / Ascend 910B
stack_os: Ubuntu 22.04
stack_python: "3.11"
stack_cann: "8.3.rc1-910b（A2 交付镜像基础，与仓库 dockerfile 声明一致）"
stack_driver: unknown
stack_torch: "2.6.0+cpu"
stack_torch_npu: "2.6.0.post3（gitcode whl v7.2.0）"
stack_framework: 定制标注训练框架 + transformers 4.44.2 + peft 0.16.0 + supervision 0.26.1 + 内部标注平台 SDK（组件名、版本与安装源已脱敏）
updated: 2026-12-25
---

## Context

- 2D 相机检测推理（`autolabel_2d/detection_2d.py task-mode`）用 RF-DETR（transformers 生态，无自定义 CUDA 扩展）；服务侧依赖标注平台 redis SDK。实际完成验证的硬件平台为 Atlas 900 A2 / Ascend 910B。

## Analysis

- 模型本身纯 torch，`transfer_to_npu()` 即可迁移；交付价值与兼容性风险集中在环境层，关键约束有三：
  - torch 2.6.0+cpu 与 torch_npu 2.6.0.post3 的组合（CPU wheel + NPU 插件）是该链路实际验证可用的依赖组合；
  - opencv 双版本并存：服务栈 4.7.0.72 与检测栈 headless 4.10.0.84 各自锁定，不可互相覆盖；
  - 内网 pip 源与标注平台 SDK 版本（组件名与安装源已脱敏）。

## Change

- npu-2d_autolabel.patch（982 B）：`infer_rfdetr.py` 头部 `import torch_npu` + `transfer_to_npu()`（4 行）。
- dockerfile：FROM CANN 8.3.rc1-910b 基础镜像 + torch 2.6.0+cpu + torch_npu 2.6.0.post3 + 内部标注平台 SDK + opencv-python 4.7.0.72 与 opencv-python-headless 4.10.0.84 双版本 + dynaconf 3.2.13。

## Verification

- 2D 自动标注推理镜像（A2）在 Atlas 900 A2 / Ascend 910B 实际交付跑通（status: verified 依据）。证据级别：原始贡献者交付实测。
- 原始交付记录另注明：该镜像仅用于 A2，A3 运行未通过；A3 迁移路径为容器内装 Ascend-cann-toolkit_8.3.RC1 + Atlas-A3-cann-kernels 后 `docker commit` 打 a3 标签（未执行）。

## Limits

- 仅在 Atlas 900 A2 / Ascend 910B 验证；A3 未验证通过（交付原文结论），上 A3 需按上述迁移路径重验。
- 原始交付记录未留存具体报错栈。
