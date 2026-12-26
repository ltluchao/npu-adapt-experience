---
type: Experience
kind: fix
id: maptr/custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/mapannos-store-mmap
title: map_annos 10.36GiB blob 全量驻留 shm + COW 泄漏：mmap 懒加载治理
summary: 多个 DataLoader worker 共享大对象时观察到内存持续增长。用只读 mmap 按需读取 map_annos，避免写回共享对象，rank 0 的 Private_Dirty 从 28.11 GiB 降到 1.14 GiB。
model: maptr
version: custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [mmap, shm-leak, copy-on-write, dataloader, maptr, architecture-related, bevdepth]
stack_npu: Atlas 900 A3 / Ascend 910C（7 卡 14 die）
stack_os: unknown
stack_python: "3.11.14"
stack_cann: "8.5.0"
stack_driver: unknown
stack_torch: "2.1.0"
stack_torch_npu: unknown
stack_framework: mmdet3d 1.0.0rc4 + mmcv 1.5.2~1.8.0 + mx-driving 1.0.0
updated: 2026-12-26
---

## Context

- 泊车地图预标注定制工程使用 MapTR 风格的地图预测头和 BEVDepth 系视角变换。与 MapTR 的关系为架构关联，未确认直接派生。
- BEV 泊车训练时容器内存占用达到 85%，共享内存占用持续增加。

## Analysis

- map_annos blob 10.36GiB（index (1348176,2) int64，avg 8.06KiB/帧，79142 空标注帧占 5.87%）全量驻留共享内存（dataloader workers 间共享）。
- `curr = dict(info, map_annos=...)` 浅拷贝写回共享 info 触发 copy-on-write——shm 泄漏头号嫌疑。

## Change

- 新建 mmdet3d/datasets/utils_mapannos_store.py = MapAnnosStore：mmap 只读懒打开，`__getstate__/__setstate__` 可 pickle；build_store 用 O_EXCL 锁串行化各 rank，stale lock >30min 接管（MAX_TAKEOVERS=3），每 10 万帧 os.utime 续期；cache_key = include 内容 md5 + kwargs + `_VERSION='v1'`。
- 构建索引时确保标注顺序和样本顺序一致，避免读取错位。
- get_data_info 改 `self.map_annos_store[index]` 且绝不写回共享 info。

## Verification

- rank0 Private_Dirty 28.11→1.14GiB、Pss 31.29→6.91GiB；容器 MEM 85%→59%。这些指标是组合改动后的观测，未对各项分别计量。

## Limits

- 实测限于该定制工程，未在原版 MapTR 上复验。复用前检查标注索引与样本顺序是否一致，以及多进程是否会修改映射对象。
- RSS 没有同步下降。这里报告 rank 0 的私有脏页、PSS 和容器内存占比，不对其他 rank 做线性外推。
- 映射消费点唯一（pipelines/loading.py:5853），改造面收敛；换数据管线需重新定位消费点。

