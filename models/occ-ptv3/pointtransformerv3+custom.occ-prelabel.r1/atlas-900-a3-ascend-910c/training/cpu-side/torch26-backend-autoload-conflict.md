---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/torch26-backend-autoload-conflict
title: torch 2.6 升级：设备后端自动加载与 torch_npu 双重注册 → 提前设置 TORCH_DEVICE_BACKEND_AUTOLOAD=0
summary: torch 2.6 下 `RuntimeError: Two accelerators cannot be used at the same time in PyTorch: npu and npu`：新增设备后端自动加载机制与 torch_npu 双重注册 → 在任何 import torch 之前设置 TORCH_DEVICE_BACKEND_AUTOLOAD=0（tools/train.py、engines/launch.py、run_*.sh 三处）。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [torch26, backend-autoload, torch-npu, device-registration]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）+ mx-driving 1.0.0 + torch_scatter 2.1.2 + torch-geometric 2.7.0 + triton-ascend 3.2.0
updated: 2026-12-25
---

## Context

- 基线栈 torch 2.1.0 + torch_npu 2.1.0.post17 跑通后，另做了 torch 2.6.0+cpu + torch_npu 2.6.0.post5 升级实验；未设置 TORCH_DEVICE_BACKEND_AUTOLOAD 时，import torch 与 torch_npu 即报 `RuntimeError: Two accelerators cannot be used at the same time in PyTorch: npu and npu. ... use 'export TORCH_DEVICE_BACKEND_AUTOLOAD=0'`。

## Analysis

- torch 2.6 起新增设备后端自动加载机制（环境变量 TORCH_DEVICE_BACKEND_AUTOLOAD，默认开启）：import torch 时自动尝试加载已安装的第三方设备后端扩展；torch_npu 2.6 自身会向 PyTorch 注册 npu 设备，自动加载再次触发注册 → 双重注册冲突。
- 机制描述基于报错提示与 PyTorch 2.6 公开行为；"双重注册"为报错语义的直接解读，未深入源码定位注册点。
- 该机制在 torch 2.1.0 交付主栈不存在（2.1 无此自动加载机制），故仅升级实验环境受影响。

## Change

- 在任何 `import torch` 之前设置 `os.environ["TORCH_DEVICE_BACKEND_AUTOLOAD"]="0"`；tools/train.py、engines/launch.py、run_*.sh 三处都加，保证无论从哪个入口启动，变量先于 torch 导入生效。

## Verification

- 触发方式：升级实验栈（torch 2.6.0+cpu + torch_npu 2.6.0.post5）任意入口在未设置 TORCH_DEVICE_BACKEND_AUTOLOAD 时执行 `import torch; import torch_npu` 即复现上述 RuntimeError（原文见 Context）。
- 修复后：三处注入补齐后执行全链导入检查通过（原始记录以 `python -c "import torch; import torch_npu; ..."` 形式复核），训练在该 2.6 实验栈正常启动运行（原始贡献者记录"训练正常"）。
- 证据级别：原始贡献者实测。边界：实际训练步数/时长未记录，未做修复前后按训练步数的回归对照；报错触发与导入检查为可独立复验的最小单元。

## Limits

- 必须用 torch cpu 版（torch==2.6.0+cpu），NPU 能力由 torch_npu 提供；torch_npu 2.6.0.post5 严格匹配 CANN 8.5.0。
- 该开关与机制仅存在于 torch 2.5 及以上；torch 2.1.0 交付主栈不受影响（同结论在推理交付侧复用，见 `../../inference/npu-side/pointops-torch-npu-bootstrap.md`）。
- torch_scatter 相关的两个独立根因已拆条另见：`torch26-torch-scatter-abi-rebuild.md`（预编译 wheel ABI 失配 → 源码重编译）、`torch26-scatter-lazy-import-oserror.md`（OSError 逃逸 ImportError 兜底 → lazy import 解耦）。
- bevfusion-od-autolabel 交付同栈（2.6.0+cpu）在其 Dockerfile 层也有配套处理，见 `../../../../../bevfusion-od-autolabel/unversioned+custom.od-autolabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/dockerfile-cann-build-chain.md`。
