---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/cpu-side/train-data-path-pkl-rebuild
title: 训练数据路径与 GPU 环境不匹配：改容器挂载并重建 pkl 清单
summary: GPU 训练配置中的数据集路径在 NPU 容器内不存在（环境挂载差异）→ 数据路径改至容器挂载 /occ_train，用 create_pkl.py 重新生成数据清单 pkl（train 28300 / val 7076，5% 调试集 1415/353），训练以新清单启动。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [dataset, pkl, data-path, training-entry]
stack_npu: Atlas 900 A3 / Ascend 910C（8 卡 16 die）
stack_os: Ubuntu 22.04（GPU 基线 20.04）
stack_python: "3.11（GPU 3.10）"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0（升级实验 2.6.0+cpu；GPU 基线 2.1.0a0+fe05266）"
stack_torch_npu: "2.1.0.post17（升级实验 2.6.0.post5）"
stack_framework: Pointcept（自研定制）
updated: 2026-12-25
---

## Context

- GPU 训练配置中的数据集路径指向 GPU 侧存储挂载，在 NPU 训练容器内不存在；训练启动前需将数据供给切换到容器内实际挂载并重建清单。

## Analysis

- 根因是环境挂载差异，不是数据内容问题：清单 pkl 内记录的绝对路径随环境失效，需要按容器内挂载重新生成，而不是改读取逻辑。

## Change

- 数据路径改至容器挂载 `/occ_train`。
- `create_pkl.py` 按新挂载重新生成数据清单 pkl：train 28300 / val 7076，另按 5% 抽取调试集 1415/353。

## Verification

- 以新清单完成训练启动并完成 60ep 全量训练与 GPU/NPU 对比（见 `../npu-side/perf-env-tuning.md`）。证据级别：原始贡献者实测（链路级）；样本数与调试集比例来自原始贡献者记录，未附清单校验脚本输出。

## Limits

- `/occ_train` 为交付容器约定挂载点，复用需按实际挂载调整。
- 未记录 pkl 清单生成后的逐一校验（如样本可读性抽检）结果。
