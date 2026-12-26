---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/torch26-torch-scatter-abi-rebuild
title: torch 2.6 升级：torch_scatter 预编译 wheel ABI 失配 → 源码重编译
summary: torch 2.6 下 import torch_scatter 报 `OSError: torch_scatter/_version_cpu.so: undefined symbol: _ZN3c1017RegisterOperatorsD1Ev`：预编译 wheel 与 torch 2.6 C++ ABI 不兼容 → `pip install --no-cache-dir --force-reinstall --no-build-isolation torch_scatter` 源码重编译（aarch64 约 5-10min）。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [torch26, torch-scatter, abi, rebuild]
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

- torch 2.6.0+cpu + torch_npu 2.6.0.post5 升级实验栈中，import torch_scatter 报 `OSError: torch_scatter/_version_cpu.so: undefined symbol: _ZN3c1017RegisterOperatorsD1Ev`；torch_scatter 2.1.2 为预编译 wheel，任何引到它的 import 链（模型定义）在加载 .so 时失败。

## Analysis

- 报错为 .so 动态加载阶段符号缺失：`_ZN3c1017RegisterOperatorsD1Ev` 对应 c10::RegisterOperators 的析构符号，该 wheel 是针对 torch 2.1 时代 ABI 构建的，torch 2.6 的 C++ ABI 已变更 → 预编译产物与运行时 ABI 失配（"针对旧 ABI 构建"为基于符号缺失与版本对应关系的推断，未核对 wheel 构建记录）。
- 消除方式是让扩展在目标 torch 版本下重新编译，而不是换版本号凑合。

## Change

- 源码重编译 torch_scatter：`pip install --no-cache-dir --force-reinstall --no-build-isolation torch_scatter`（aarch64 约 5-10min）。

## Verification

- 重编译后 torch_scatter 可正常导入，后续模型构建与训练未再受此阻塞（原始贡献者实测；链路级整体跑通，单独导入检查的输出未记录）。

## Limits

- 上面是当时的命令，未强制选择源码。复现时固定目标版本并加 `--no-binary=torch-scatter --no-deps`，先安装匹配的依赖，核对构建日志，避免重新装入不兼容的 wheel 或替换现有 torch。

- 源码编译要求环境内具备匹配的编译工具链与已安装 torch 的头文件（--no-build-isolation 使构建直接使用环境内 torch）。
- 每次 torch 大版本升级，配套 C++ 扩展（torch_scatter 等）都需随目标版本重编译，预编译 wheel 只对构建时的 torch ABI 有效。
- 导入异常类型问题（OSError 逃逸 ImportError 兜底）及依赖解耦处理另见 `torch26-scatter-lazy-import-oserror.md`。
