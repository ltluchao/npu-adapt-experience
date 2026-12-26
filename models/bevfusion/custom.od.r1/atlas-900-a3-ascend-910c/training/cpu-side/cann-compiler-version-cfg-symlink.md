---
type: Experience
kind: fix
id: bevfusion/custom.od.r1/atlas-900-a3-ascend-910c/training/cpu-side/cann-compiler-version-cfg-symlink
title: /usr/local/Ascend/latest/compiler 为真实目录且缺 version.cfg：cmake READ_SYMLINK 报错与 CANN 自检失败
summary: mx-driving（自动驾驶算子库）构建时 cmake 对 /usr/local/Ascend/latest/compiler 无条件 file(READ_SYMLINK ...) 报错（本环境该路径是真实目录而非符号链接），且镜像内缺 /usr/local/Ascend/latest/version.cfg 导致 CANN 环境自检失败 → cmake/config.cmake 加 IS_SYMLINK 守卫（真实目录直接取 latest 路径）+ 手工创建 version.cfg，构建与自检恢复。同批构建链其余问题见 `dockerfile-cann-build-chain.md`、`mx-driving-out-channel-limit.md`。
model: bevfusion
version: custom.od.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [cann, version-cfg, cmake, symlink, bevfusion, component-reuse, bevdepth]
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
- mx-driving（自动驾驶算子库）构建阶段 cmake 报 READ_SYMLINK 相关错误；镜像内 CANN 环境自检失败。

## Analysis

- 本环境 /usr/local/Ascend/latest/compiler 是真实目录而非符号链接；cmake/config.cmake 原先无条件执行 `file(READ_SYMLINK ...)`，对真实目录直接报错。
- 镜像内缺失 /usr/local/Ascend/latest/version.cfg，导致 CANN 环境自检失败。
- 交付适配记录留存的报错原文（文档引用留存）：缺 latest 软链语境报 `CMake Error … file failed to open for reading (No such file or directory): /usr/local/Ascend/latest/version.cfg`；compiler 为真实目录语境报 `CMake Error at cmake/config.cmake:24 (file): file READ_SYMLINK requested of path that is not a symlink: /usr/local/Ascend/latest/compiler`。

## Change

- cmake/config.cmake 对 READ_SYMLINK 加 IS_SYMLINK 守卫，真实目录时直接采用 latest 路径：

```cmake
if(EXISTS ${ASCEND_PATH}/latest/compiler)
  if(IS_SYMLINK ${ASCEND_PATH}/latest/compiler)
    file(READ_SYMLINK ${ASCEND_PATH}/latest/compiler ASCEND_COMPILER_PATH)
  else()
    set(CANN_PATHS ${ASCEND_PATH}/latest)
  endif()
endif()
```

- 手工创建 /usr/local/Ascend/latest/version.cfg，消除 CANN 环境自检失败；交付适配记录留存的创建命令为 `echo -e "Version=${VER_NUM}.0\n[CANN-${VER_NUM}]" > /usr/local/Ascend/latest/version.cfg`（${VER_NUM} 为 CANN 版本号）。

## Verification

- 修复后 mx-driving 构建不再报 READ_SYMLINK 错误，CANN 环境自检不再失败。
- 最终镜像环境自检（torch / torch_npu / mmcv / mx-driving / mmdet / spconv 逐项 import 探测）通过，并支撑后续两次 50000-iter 全量训练完整完成。
- 记录边界：上述报错原文与修复命令以交付适配记录文档留存（文档引用留存）；未单独留存原始构建日志归档。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。先确认安装目录是实体目录还是符号链接，再核对工具链版本。
- version.cfg 内容可按交付适配记录留存的创建命令生成（Version=${VER_NUM}.0 / [CANN-${VER_NUM}]，${VER_NUM} 为 CANN 版本号）；如遇版本差异再参照同版本 CANN 安装目录的标准 version.cfg。
- 同批拆分的两个独立根因另见：`dockerfile-cann-build-chain.md`（set_env.sh 未 source）、`mx-driving-out-channel-limit.md`（out_channel 硬限）。
