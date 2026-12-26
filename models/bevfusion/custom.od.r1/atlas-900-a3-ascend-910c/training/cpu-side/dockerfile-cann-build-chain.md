---
type: Experience
kind: fix
id: bevfusion/custom.od.r1/atlas-900-a3-ascend-910c/training/cpu-side/dockerfile-cann-build-chain
title: Dockerfile 构建阶段未 source CANN set_env.sh：import torch_npu 缺 libascend_hal.so
summary: 首版镜像容器内 import torch_npu 报缺 libascend_hal.so——Dockerfile 构建阶段未 source CANN 的 ascend-toolkit / ascendnpu-ir / atb 三处 set_env.sh，环境变量（LD_LIBRARY_PATH 等）未导出，torch_npu 找不到 CANN 库 → 在相应构建步骤显式 source 三处 set_env.sh 后消除；最终镜像环境自检通过并支撑后续全量训练。同批构建链的另外两个独立问题见 `cann-compiler-version-cfg-symlink.md`、`mx-driving-out-channel-limit.md`。
model: bevfusion
version: custom.od.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [dockerfile, cann, set-env, torch-npu, bevfusion, component-reuse, bevdepth]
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

- 目标检测训练使用定制检测工程，复用了 BEVFusion 系稀疏编码与融合组件，以及 BEVDepth 系视角变换。
- 首版镜像容器内 import torch_npu 报缺 `libascend_hal.so`。原记录将同批构建链的三个独立问题合并登记，本条只保留与本 slug 对应的第一根因；其余两个根因已拆分另立：见 Limits。

## Analysis

- Dockerfile 构建阶段未 source CANN 的 ascend-toolkit / ascendnpu-ir / atb 三处 set_env.sh，CANN 库路径类环境变量（如 LD_LIBRARY_PATH）未导出，torch_npu 导入时找不到 libascend_hal.so 等 CANN 共享库。
- 注意每层 RUN 是独立 shell，source 只在层内生效，需在执行构建/安装命令的同层内 source。

## Change

- Dockerfile 对应构建/安装步骤显式 source 三处 set_env.sh（ascend-toolkit / ascendnpu-ir / atb），再执行该步的构建命令，例如：

```bash
source /usr/local/Ascend/ascend-toolkit/set_env.sh && <该步构建命令>
```

## Verification

- 修复后镜像增量构建成功，原报错（缺 libascend_hal.so）未再出现。
- 最终镜像内置环境自检（torch / torch_npu / mmcv / mx-driving / mmdet / spconv 逐项 import 探测）通过，并支撑后续两次 50000-iter 全量训练完整完成——import torch_npu 在最终镜像内正常工作。
- 修复后配置实存（交付镜像配置清单留档，文档引用留存）：修复后镜像 ENTRYPOINT 原文为 `source /usr/local/Ascend/ascend-toolkit/set_env.sh && source /usr/local/Ascend/cann-8.5.0/share/info/ascendnpu-ir/bin/set_env.sh && source /usr/local/Ascend/nnal/atb/set_env.sh && exec "$@"`——三处 set_env.sh 的修复后配置链有据可查。
- 记录边界：修复前"缺 libascend_hal.so"报错原文与修复前后的 import 冒烟输出均未留存，以上为交付记录层面的间接证据链（修复后配置链以镜像清单留档为据）。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。构建期和运行期分别检查 CANN 环境变量与动态库搜索路径。
- 同批拆分的两个独立根因另见：`cann-compiler-version-cfg-symlink.md`（compiler 真实目录缺 version.cfg / cmake READ_SYMLINK）、`mx-driving-out-channel-limit.md`（RC1 分支 out_channel≤128 硬限）。
- torch 必须 CPU 版（CUDA 版与 torch_npu 符号冲突）。
- numpy 编译期 1.23.5 / 运行期钉 1.26.4，每次 pip 操作之后都要重锁。
