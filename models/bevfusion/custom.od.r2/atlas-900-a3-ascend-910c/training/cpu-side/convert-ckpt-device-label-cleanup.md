---
type: Experience
kind: fix
id: bevfusion/custom.od.r2/atlas-900-a3-ascend-910c/training/cpu-side/convert-ckpt-device-label-cleanup
title: GPU ckpt 张量带设备标签跨设备加载报错：convert_ckpt.py 全量转 CPU 清理
summary: GPU 训练产物 ckpt 内张量普遍携带 cuda/npu 设备标签（state_dict 1003 张量，data.pkl 原始字节 b"cuda" 计数 1987→清理后 1），跨设备加载报错 → convert_ckpt.py 在 CPU 进程内做全量张量转 CPU（state_dict 键原位 `sd[k] = sd[k].cpu()`，约 2GB 内存、不占卡），残留计数以 zip 读 data.pkl 原始字节统计核验。设备标签属另一独立根因，与本条的 _metadata 版本戳对齐合并在同一工具实现，交叉引用 `convert-ckpt-metadata-strict-check.md`。
model: bevfusion
version: custom.od.r2
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [checkpoint, device-label, cpu-conversion, bevfusion, component-reuse, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C
stack_os: Ubuntu 22.04
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.6.0+cpu（GPU 基线 PyTorch 2.1.0a0 CUDA12.1）"
stack_torch_npu: "2.6.0.post5"
stack_framework: mmdet 2.28.2 + mmcv-full 1.7.2（FORCE_NPU=1 源码编译）+ mx-driving（含 kernel 修复版）+ spconv shim
updated: 2026-12-26
---

## Context

- 目标检测权重转换使用定制检测工程，复用了 BEVFusion 系稀疏编码与融合组件，以及 BEVDepth 系视角变换。
- r2 交付准备阶段：GPU 训练产物 ckpt 直接在 NPU 环境加载时报跨设备错误，张量普遍携带 cuda/npu 设备标签。

## Analysis

- 根因（本条）：torch.save 产物中张量的 storage 与设备标签绑定原设备，跨设备反序列化路径不稳；需在加载前把全部张量统一转 CPU，产物与设备无关。
- 该清理与 _metadata 版本戳对齐（见 `convert-ckpt-metadata-strict-check.md`）是两个独立问题，合并实现在同一 convert_ckpt.py 工具中，本条只覆盖设备标签部分。

## Change

- convert_ckpt.py 在 CPU 进程内执行（不占卡，约 2GB 内存）；state_dict 按键原位转换以保留 OrderedDict 顺序与 _metadata 结构：

```python
# state_dict 键原位转 CPU，保留 _metadata 引用
for k in list(sd.keys()):
    sd[k] = sd[k].cpu()
# 完整工具含 _metadata 对齐与加载自检，见 convert-ckpt-metadata-strict-check.md
```

- 残留核验：以 zipfile 读取 data.pkl 原始字节统计 `raw.count(b"cuda")`，输出残留计数。

## Verification

- 实测口径（文档转述的实测输出，可对现有 ckpt 以 CPU 重跑复现）：state_dict 1003 张量全部完成 CPU 转换（“两 ckpt key 集合/形状完全一致（1003 个）”另有续训定位记录留档互证）；data.pkl 原始字节 b"cuda" 计数 1987→1——1987 个 cuda 存储标签与 H800 原始存档口径互证（续训定位记录留档 data.pkl 含 1987 个 cuda 存储标签；残留 1 处推断为非张量字段字样，工具未输出其归属明细；产物可用性以加载自检全零为准，见主条）。
- 功能冒烟：转换产物 10000clips 冒烟 100 iter 通过、loss 正常（同主条口径）。
- 记录边界：逐张量前后对照未留存；数值不变性由实现保证（仅改设备标签，不动张量数值；工具输出采样张量 shape+sha256 辅助核对）。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。先检查序列化设备标签，再核对转换后的键、形状和实际装载设备。
- torch.save 字节级非确定性：同内容两次保存 md5 可不同。
- b"cuda" 字节计数是粗口径（会统计到非张量字样），仅作趋势核验；权威判据是磁盘重载加载自检。
- 已是 CPU 的文件重复转换无害（幂等），价值在配合主条做版本戳对齐。
