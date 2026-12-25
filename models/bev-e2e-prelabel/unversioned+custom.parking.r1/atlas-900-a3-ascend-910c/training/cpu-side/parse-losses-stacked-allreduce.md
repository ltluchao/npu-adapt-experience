---
type: Experience
kind: optimization
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/parse-losses-stacked-allreduce
title: 逐标量同步风暴：_parse_losses 27 次零载荷 allreduce 合并为一次堆叠
summary: mmdet _parse_losses 对 27 个 loss 项逐个 count=1 allreduce + .item()，torch 2.1 foreach 白名单不含 npu 使 AdamW 每 step 2044 次 .item()（46.9ms gap）；覆写 Base3DDetector._parse_losses 用 stack+一次 all_reduce，grad_norm 每 50 iter 才取。单机 mean 1.497→1.304s（−12.9%），双机 −15.2%。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: performance
status: verified
tags: [parse-losses, allreduce, sync-storm, profiling]
stack_npu: Atlas 900 A3 / Ascend 910C（7 卡 14 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: unknown
stack_framework: mmdet3d 1.0.0rc4 + mmcv 1.5.2~1.8.0 + mx-driving 1.0.0
updated: 2026-12-22
---

## Context

- BEV 泊车 e2e 性能剖析：主步 1417.4ms 中 Communication 占 24.65%；32 次 count=1 零载荷 allreduce 共 289.3ms（占通信 86.5%）；最大单次同步 225.44ms——host 栈 `aten::is_nonzero → aten::item → aten::_local_scalar_dense` 包住 allreduce。

## Analysis

- mmdet BaseDetector._parse_losses 对 26 个 loss 项 + 1 个总 loss 逐个做 count=1 allreduce + .item()——逐标量同步模式在 NPU 上被放大成串行同步风暴。
- 配合因素：torch 2.1 foreach 白名单 `torch._utils._get_foreach_kernels_supported_devices()` 实测 `['cuda','xpu','privateuseone']` 不含 npu → AdamW 退化为单张量路径，每 step 2044 次 .item()（46.9ms gap）；mmcv OptimizerHook 每 iter float(grad_norm)（13.7ms gap）。

## Change

- 覆写 Base3DDetector._parse_losses（必须放在有继承关系的基类上）：首 iter 校验 log_var_length 后
  ```python
  stacked = torch.stack([log_vars[n].detach() for n in names])
  stacked.div_(dist.get_world_size())
  dist.all_reduce(stacked)
  log_vars = OrderedDict(zip(names, stacked.tolist()))
  ```
- NpuOptimizerHook 仅 `runner.iter % 50 == 0` 时 float(grad_norm)。

## Verification

- 单机 mean 1.497→1.304s（−12.9%），双机 −15.2%；>1.8s 慢窗口 9.1%→0%；无 NaN。

## Limits

- grad_norm 日志在间隔内重复上次值（观测口径变化，非缺陷）。
- 覆写放 BEVMultiTaskE2E（无继承关系）不生效，已回退——必须覆写在实际继承链的基类上。
- find_unused_parameters 不能关：DN/时序分支动态启用，iter2 报 `Expected to have finished reduction in the prior iteration...`。

