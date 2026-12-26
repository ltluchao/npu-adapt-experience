---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/torch26-scatter-lazy-import-oserror
title: torch 2.6 升级：torch_scatter 抛 OSError 逃逸 ImportError 兜底 → lazy import 解耦可选依赖
summary: 仓库以顶层 `try/except ImportError` 把 torch_scatter 当可选依赖；torch 2.6 下其导入抛 OSError（ABI 失配引发）而非 ImportError，兜底拦不住、模型定义期直接崩 → pointcept/models/default.py 改 lazy import（模块级 torch_scatter=None，forward 内按需 import），与源码重编译组合消除根因。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: environment
status: verified
tags: [torch26, torch-scatter, lazy-import, optional-dependency]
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

- torch 2.6 升级实验栈中，torch_scatter 预编译 wheel ABI 失配导致其导入抛 OSError（根因与重编译修复另见 `torch26-torch-scatter-abi-rebuild.md`）；同时暴露出仓库的可选依赖兜底失效：整仓顶部 `try/except ImportError` 拦不住 OSError，import 阶段直接崩，训练无法启动。

## Analysis

- 仓库约定 torch_scatter 为可选依赖：缺失时置 None、走不依赖它的路径，故顶层用 `except ImportError` 兜底。2.6 下 .so 加载失败抛的是 OSError（不是 ImportError），逃逸兜底 → 可选依赖语义在 import 期被破坏，无关代码路径被连带拖崩。
- 为何不是"只把异常推迟到 forward"：lazy import 单独使用确实只是把失败点后移；实际修复是组合拳——②（源码重编译）消除 ABI 根因后，forward 内按需 import 才能成功；若只做 lazy import 不重编译，forward 内 import 仍会抛 OSError。lazy import 的价值是把 torch_scatter 可用性检查收敛到真正使用 scatter 的代码路径，模型定义/构建阶段不再被该可选依赖硬绑定，可用性问题不再连带拖垮无关模块的导入。

## Change

- pointcept/models/default.py 改 lazy import：模块级不再 import torch_scatter（记 `torch_scatter=None`），forward 内按需 import。

## Verification

- 2.6 实验栈下模型构建不再被 torch_scatter 导入问题阻塞，训练正常启动运行（原始贡献者记录"训练正常"，与双重注册修复、wheel 重编译属同一链路复验；实际训练步数未记录）。

## Limits

- forward 内按需 import 在每次调用处有一次分支判断（Python import 缓存下开销可忽略，热路径高频调用仍需留意）。
- 原始记录未附 forward 内 import 失败时的降级行为细节（是否走 None 分支的完整逻辑未留档）。
- 根因消除依赖 torch_scatter 源码重编译（见 `torch26-torch-scatter-abi-rebuild.md`）；两处需配套实施。
