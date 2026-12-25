---
type: Experience
kind: fix
id: bev-e2e-prelabel/unversioned+custom.parking.r1/atlas-900-a3-ascend-910c/training/cpu-side/mapannos-store-mmap
title: map_annos 10.36GiB blob 全量驻留 shm + COW 泄漏：mmap 懒加载治理
summary: 容器 MEM 85%、/dev/shm +14.4GiB/h 泄漏（约 17h 撞满→HCCL 死锁）；根因 map_annos 10.36GiB blob 全量驻留共享内存 + 浅拷贝写回共享 info 触发 COW；MapAnnosStore mmap 只读懒加载 + O_EXCL 锁 + 不写回共享 info。泄漏 1.4→0.055 GiB/h/rank，数据预处理 2.5h→14min。
model: bev-e2e-prelabel
version: unversioned+custom.parking.r1
target: atlas-900-a3-ascend-910c
stage: training
side: cpu-side
category: data
status: verified
tags: [mmap, shm-leak, copy-on-write, dataloader]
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

- BEV 泊车 e2e 长训：容器 MEM 85%、/dev/shm 用 90G 且以 +14.4GiB/h 泄漏（约 17h 撞满 → HCCL 死锁）；数据预处理每次 2.5h。

## Analysis

- map_annos blob 10.36GiB（index (1348176,2) int64，avg 8.06KiB/帧，79142 空标注帧占 5.87%）全量驻留共享内存（dataloader workers 间共享）。
- `curr = dict(info, map_annos=...)` 浅拷贝写回共享 info 触发 copy-on-write——shm 泄漏头号嫌疑。

## Change

- 新建 mmdet3d/datasets/utils_mapannos_store.py = MapAnnosStore：mmap 只读懒打开，`__getstate__/__setstate__` 可 pickle；build_store 用 O_EXCL 锁串行化各 rank，stale lock >30min 接管（MAX_TAKEOVERS=3），每 10 万帧 os.utime 续期；cache_key = include 内容 md5 + kwargs + `_VERSION='v1'`。
- desay_parking_dataset.py process_single_clip 改薄包装返回 `(full_clip_name, clip_results)`，`all_clip_results.sort(key=lambda x: x[0])` 修 imap_unordered 跨 rank 顺序错位（blob index 与 data_infos 对不齐）。
- get_data_info 改 `self.map_annos_store[index]` 且绝不写回共享 info。

## Verification

- rank0 Private_Dirty 28.11→1.14GiB、Pss 31.29→6.91GiB；容器 MEM 85%→59%；泄漏增速 1.4→0.055 GiB/h/rank；数据加载 2.5h→14min。

## Limits

- RSS 不降（pymalloc/glibc arena 不归还，死重量 ≈16 rank×22G≈350G）——mmap 治理的是 shm 与 COW，不是 RSS。
- 映射消费点唯一（pipelines/loading.py:5853），改造面收敛；换数据管线需重新定位消费点。

