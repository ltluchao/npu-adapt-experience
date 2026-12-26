---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.driving.r1/atlas-900-a3-ascend-910c/training/cpu-side/mmcv-dataparallel-device-check
title: mmcv DataParallel 设备校验硬编码 cuda:0，需落盘补丁改写
summary: mmcv parallel/data_parallel.py 把期望设备写死 cuda:0，NPU 上模型在 npu:0 校验失败；patch_mmcv.py/patch_mmcv_dp.py 落盘补丁将 src_device_obj 的 cuda 字符串映射为 npu:{index}，train_step/val_step 两处。
model: bev-e2e-prelabel
version: unversioned+custom.driving.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [mmcv, dataparallel, device-check, patch]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.0.RC 系"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: 2.1.0.post17
stack_framework: mmdet 2.28.1 + mmdet3d 1.0.0rc4 + mmcv-full 1.7.2
updated: 2026-12-22
---

## Context

- BEV 行车 e2e 用 mmcv 的 MMDataParallel/MMDistributedDataParallel 包模型；NPU 上前向被设备校验拦下。

## Analysis

- PyTorch 基类把 src_device_obj 写死 cuda:0；mmcv 的校验沿用该假设，NPU 模型（npu:0）过不了「模型与输入同设备」检查。

## Change

- patch_mmcv.py / patch_mmcv_dp.py 落盘补丁（改写 site-packages 对应文件）：
  ```python
  _expected_device = self.src_device_obj
  try:
      import torch_npu
      if str(_expected_device).startswith("cuda"):
          _expected_device = torch.device(f"npu:{_expected_device.index}")
  ```
  train_step / val_step 两处同步改写。

## Verification

- 8 卡训练通过设备校验，进入正常迭代。

## Limits

- 落盘补丁与 mmcv 安装路径耦合，重建环境后需重新应用；升级 mmcv 前先确认补丁是否仍适用。

