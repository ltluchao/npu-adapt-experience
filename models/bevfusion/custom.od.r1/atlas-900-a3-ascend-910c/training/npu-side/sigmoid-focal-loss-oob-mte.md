---
type: Experience
kind: fix
id: bevfusion/custom.od.r1/atlas-900-a3-ascend-910c/training/npu-side/sigmoid-focal-loss-oob-mte
title: mmcv NPU 版 SFL 背景标签越界写致 MTE 段错误：monkey-patch 纯 PyTorch 规避
summary: 多卡 iter 19000~31000 反复崩（单次存活约 10h）。日志误导：ACL stream synchronize failed, error code:507035 / The vector core execution is abnormal / EE9999 ... rtEventQueryStatus execution failed, reason=vector core exception，指向 voxelize。真实根因：mmcv NPU 版 sigmoid_focal_loss 用 at::one_hot(target, n_class) 索引写，mmdet 背景标签=target==num_classes（9）→ output[n*9+9] 越界写 → MTE DDR 地址越界，异步延迟到下一同步点（.cpu()/torch.save）才报出——报错点≠出错点。修复：monkey-patch 为纯 PyTorch one_hot(C+1)[:, :C]+BCEwithlogits。与 CUDA 输出数值等价 diff=0.0（交付记录留存，另有独立单测佐证：随机 target 含 -1/C，max|diff|≈2.4e-07）；iter 31000→50000 续训 10.3h 零崩系与 bev-pool-v3 尾块修复（见 `bev-pool-v3-kernel-tail-block.md`）的联合验证，不单独归因本条。mx-driving 同类算子合法输入 SIGSEGV 未修复，见 Limits。
model: bevfusion
version: custom.od.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: operator
status: verified
tags: [sigmoid-focal-loss, mte, out-of-bounds, mmcv, bevfusion, component-reuse, bevdepth]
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
- 多卡训练 iter 19000~31000 反复崩溃（31000 内 8 次），单次存活约 10h；崩溃点不固定、发生频率随训练时长增加；单卡训练未复现该崩溃。

## Analysis

- 日志表象误导（报错链有原始日志留存）：崩溃报 `ACL stream synchronize failed, error code:507035`、`The vector core execution is abnormal`、`EE9999 ... rtEventQueryStatus execution failed, reason=vector core exception`，报错栈指向 voxelize 相关算子；改写 voxelize 后无效。
- 真实根因：mmcv NPU 版 sigmoid_focal_loss 在 GPU 实现基础上把 one_hot 换成 `at::one_hot(target, n_class)` 直接索引写 output；mmdet 背景标签语义为 target==num_classes（本模型 9），输出按 n_class（9）分配 → output[n*9+9] 越界写 → MTE DDR 地址越界；异常异步上报，延迟到下一个同步点（如 .cpu()/torch.save）才报出——报错点≠出错点，这是崩溃点漂移、日志误导的来源。
- dump 实测（开 DEBUG_DUMP_SFL_INPUT 抓取输入）：cls.shape=(1800,9)；tgt.shape=(1800,)，min=0、max=9；越界样本数 num_oob=1748（约 97%，极不平衡下背景标签占绝大多数属预期）；avg_factor=52.0。
- 修复思路：越界源于 one_hot 少一类（n_class 不含背景），恢复 GPU 版语义 one_hot(C+1) 后再取前 C 类。

## Change

- train_e2e.py 对 mmdet 的 sigmoid_focal_loss 做 monkey-patch，纯 PyTorch 实现：

```python
def sigmoid_focal_loss(pred, target, gamma=2.0, alpha=0.25, weight=None, reduction="mean"):
    # 示意代码仅处理 0..C，负值和越界标签要先按训练约定过滤或掩码。
    num_class = pred.size(1)                # C=9（不含背景）
    target_onehot = F.one_hot(target, num_class + 1)  # 含背景位，消除越界
    target_onehot = target_onehot[:, :num_class].to(pred.dtype)      # 截去背景位
    ...
    return F.binary_cross_entropy_with_logits(pred, target_onehot, ...)
```

- NPU 上无条件启用该路径（不保留原算子分支）：mx-driving 同类算子对合法输入也不可靠（见 Limits）。

## Verification

- 数值等价：monkey-patch 后与 CUDA 参考输出 diff=0.0（SFL 自身可归因）——交付适配记录留存“已验证 5 iter exit 0, focal loss 正常, 数值等价 diff=0.0”（mx-driving patcher 接管后）；另有独立单测（8×10 随机 target 含 -1/C 与越界类）max|npu-ref|=2.38e-07，bug 版 max|diff|=7.94e-01。
- SFL 可归因的崩溃消除：修复前的误导报错链有原始日志留存（2026-08-14 8 卡从 iter_19000 断点续训后崩溃，报 507035/vector core exception/EE9999、栈指向 voxelize，改写 voxelize 无效——即本条“报错点≠出错点”现象的留存实例）；“最小样本集 2 样本×50 iter、修复前必崩/修复后 50/50”数对的原始运行记录未留存，不再作为记录数据引用；修复后训练推进至 iter 31015 才再崩，且该崩经定位为另一独立根因 bev_pool_v3 越界读（见 `bev-pool-v3-kernel-tail-block.md`），反向佐证两个根因独立存在。
- 联合验证（不单独归因）：iter 31000→50000 续训 10.3h 零崩——该 run 同时包含 bev_pool_v3 尾块修复，属 SFL+bev_pool_v3 联合验证，本条不对该段单独主张。

## Limits

- 实测针对定制检测工程，未在原版 BEVFusion 上复验。对照类别数、背景标签和忽略标签约定后再验证替代实现。
- mx-driving 自带的 sigmoid_focal_loss_cann 对合法输入也 SIGSEGV（dn loss 路径复现），独立问题、未修复；当前以无条件纯 PyTorch 实现规避。该问题的 SIGSEGV 栈原文与 plog 未在留存记录中复得（留存记录中唯一 SIGSEGV 属另一算子 aclnnSort 案例，与本条无关），故保留为现象级记录、不作栈级断言。focal loss 计算量占比小，替换无性能感知影响。按交付记录建议：向算子库维护方反馈该问题（附复现路径）。
- 崩溃点漂移的排查手段（复用价值）：PYTHONFAULTHANDLER=1 + DEBUG_ONLY_SAMPLES 设最小样本集复现 + DEBUG_DUMP_SFL_INPUT dump SFL 输入（实测 tgt.max=9、num_oob=1748 佐证越界根因）。
- 越界写的实际影响范围（是否波及相邻张量数据）未做逐字节分析，记录为现象层。
