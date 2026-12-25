---
type: Experience
kind: fix
id: occ-ptv3/pointtransformerv3+custom.occ-prelabel.r1/atlas-900-a3-ascend-910c/training/npu-side/npu-fusion-attention-varlen
title: 无 flash_attn：先缩配置止血，终态 npu_fusion_attention varlen 直传 cu_seqlens
summary: flash_attn 不可用 → SerializedAttention 退化为标准 attention，显存 O(K²)（bs8/grid0.03/patch128 记录到 59.42/61.27GiB，OOM 在解码器 shortcut+point.feat）。演进①enable_flash=False + patch_size 1024→128、bs 8→2、grid 0.03→0.06、upcast False、empty_cache True 止血；②终态 torch_npu.npu_fusion_attention varlen 模式直传 cu_seqlens（"BNSD" layout，去掉 q/k/attn 的 .float() 中间拷贝）。组合调整后训练可运行、路径稳定（无本条独立量化口径）；单卡第 1 epoch mIoU=0.3843 为单点记录，无基线对照。
model: occ-ptv3
version: pointtransformerv3+custom.occ-prelabel.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: reproduced
tags: [attention, varlen, npu-fusion-attention, oom]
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

- NPU 无 flash_attn，SerializedAttention 退化为标准 attention 后显存爆，原始配置无法启动训练。

## Analysis

- 标准 attention 显存 O(K²)：batch_size=8 / grid 0.03 / patch 128 时实测 59.42/61.27GiB，OOM 位置在解码器 shortcut+point.feat；upcast_attention/softmax 转 float32 又加倍显存。
- 上述显存数据为原始记录留存的现象证据；两项改动（①缩配置、②换 attention 实现）未分别留存显存前后对照。

## Change

- 演进①（止血）：`enable_flash=False`（原 patch L1489-1490；行号为内部补丁记录，仅示意位置）+ config 调整：patch_size 1024→128、bs 8→2、grid 0.03→0.06、upcast_attention/softmax False、empty_cache True。
- 终态②：`torch_npu.npu_fusion_attention` varlen 模式直接传 cu_seqlens（原 patch L1589-1599，"BNSD" layout），去掉 q/k/attn 的 .float() 中间拷贝与多余 .contiguous()；varlen 补丁改写行已随交付补丁留存（含 cu_seqlens 向量化与删 .float() 改动），可复核。最小调用骨架：

  ```python
  # 依据原始 patch 记录整理的可核对骨架；scale=1.0/math.sqrt(D)、
  # keep_prob=1.0 的推导依据已随精度测试脚本留存（NPU npu_fusion_attention
  # 对 CPU fp32 golden 的对比脚本），使用前仍建议按实际签名核对。
  attn_out = torch_npu.npu_fusion_attention(
      q, k, v,
      head_num,                # 注意力头数，与 SerializedAttention 配置一致
      "BNSD",                  # layout
      cu_seqlens=cu_seqlens,   # varlen：直接传 cu_seqlens
  )[0]                         # 返回 tuple，取 [0]
  ```

## Verification

- 组合调整（①+②）后训练可运行、npu_fusion_attention 路径稳定（事后观察，无量化口径）；原始记录未留存本条独立的显存前后对照与稳定运行步数/时长。`unique-rewrite-sort-cumsum.md` 中的 3.4→1.8s/iter 属算子层优化（unique 重写）的证据，不作为本条验证。
- 单卡第 1 epoch mIoU=0.3843：单点记录，无基线/验收阈值对照，不作为精度等价证据；单卡 mIoU=0.3843 有文档记录，但 GPU 基线对齐在当时记录中未完成。
- 终态配置：原始记录未留存终态配置快照；按演进顺序推断保留 patch128、bs 2、grid 0.06（推断，未留存证据）。
- 去掉 .float() 前后的 loss/mIoU 对照：未留存。
- 证据级别：原始贡献者实测（单次，无量化口径）。

## Limits

- npu_fusion_attention 返回 tuple，需取 [0]。
- cu_seqlens 侧仍留小 for 循环（batch 少时开销可忽略）。
- 本条无独立量化验证（显存、时长、精度回归均未留存）；性能数字引用以 `unique-rewrite-sort-cumsum.md` 的口径为准，勿与本条混淆。
