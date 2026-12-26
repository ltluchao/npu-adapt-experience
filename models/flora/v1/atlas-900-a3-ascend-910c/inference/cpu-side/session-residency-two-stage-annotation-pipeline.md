---
type: Experience
kind: optimization
id: flora/v1/atlas-900-a3-ascend-910c/inference/cpu-side/session-residency-two-stage-annotation-pipeline
title: Session 常驻两阶段：外挂 daemon 综合观测 wall 4.3→2.77 h，生产 CLI 全量日志补证复用、但不证明纯加速
summary: 每任务重启会重复付 TempSeg/Captioner 加载成本；外挂 daemon + Session wrapper 观测到 4.3→2.77 h，但捆绑队列、角色分工与 supervisor，旧 1.46× 成功数含过期金丝雀。12-05 B2 生产 CLI 原始日志补证 111/111：TempSeg 1 load+110 reuse、3 个 Captioner 各 1 load+36 reuse；但该全量同时用 FLA 与静态分片、wall≈4.4h，不能证明 1.44×，仍为 draft。
model: flora
version: v1
target: atlas-900-a3-ascend-910c
stage: inference
side: cpu-side
category: performance
status: draft
tags: [annotation, session, model-reuse, two-stage, persistent-process, draft]
stack_npu: Ascend 910_9392 (A3 / 910C; 1 TempSeg + 3 Captioner dies)
stack_os: Ubuntu 22.04 aarch64
stack_python: "3.11.14"
stack_cann: 8.5.0
stack_driver: 26.0.rc1
stack_torch: "2.11.0"
stack_torch_npu: "2.11.0"
stack_framework: Transformers 5.22.1; custom annotation pipeline
updated: 2026-12-24
---

## Context

- 场景：Flora 标注先 TempSeg 后 Captioner。早期每个任务独立进程，每次重新加载模型；成功任务中加载占约 **48.6%**，111 条累计约 3.2 h，单个成功任务每次加载约 104 s。
- 单 die 只有 61.3 GiB，装不下 TempSeg 约 18 GiB 加 Captioner 约 51 GiB，因此不能在同一 die 同时常驻两个模型。目标是跨任务复用会话（Session），并用角色分工的两阶段常驻流水线减少重载。

## Analysis

- `Session.load(kind)` 对同 kind 且模型仍驻留的调用直接复用并记录 `model_reuse`；`close()` 清 `_resident_kind`。模块级 Session 配合 `segment_stage()` / `caption_stage()` 可让一个进程处理多任务而只加载一次。
- 单 die 容量不允许两模型同时驻留，所以两阶段在不同角色 die 上运行；配套还包括文件队列、原子领取、supervisor 重启、逐条容错与 --intermediate。它们是同一个部署方案的多项工程配套，不是纯 Session 缓存。
- 原始 1.46× 实验由外挂 daemon + 进程内 Session 缓存 wrapper 完成，不是固化后的 `FLORA_RESIDENT_SESSION=1` CLI；该次 daemon 日志 `model_reuse=0` 仍是 wrapper 绕过事件路径的事实。但“生产 CLI 全量日志缺失”的旧判断需要更正：12-05 B2 全量重跑归档了固化 CLI 的原始日志与 111 份产物（见 Verification），只是配置/目标不同。

## Change

- `captioner/batch_utils/models.py` 的 `Session.load` 按 kind 幂等复用，`close` 清驻留；`pipeline.py` 增加 `FLORA_RESIDENT_SESSION=1` 模块级 Session 与 `segment_stage` / `caption_stage`。`cli.py` 增加 `--stage all|segment|caption`、`--intermediate`，默认仍 all/关闭常驻。
- 批循环逐条 `try/except`，单条失败不拖死；supervisor 负责进程回收/指数退避。配套的队列/角色脚本属于整个部署方案，不应等价于“只加缓存一行”。本轮是证据审计和口径更正，没有新的代码改动。
- 当前可复用的是一个部署方案，不是已验证无风险的单变量优化；只能作为提示实现的基础。

## Verification

- 原始综合观测：每任务新进程 4 die 基线 **4.3 h** → 1 die TempSeg + 3 die Captioner 常驻流水线 **2.77 h**；成功任务从早期 68/111 变为 63/111（48 失败），不是 111/111。旧 4.3 h 基线还包含两次驱动 bug 修复与重启、长尾；方案另含 TempSeg 排空后把 die 0 中继为第 4 个 Captioner。
- **成功数口径纠正**：pipeline 目录有 64 个 JSON，但其中一例的输出时间早于全量运行起点，且出现在失败名单，是全量前的金丝雀旧输出，不应计入全量成功。清理后全量成功为 **63**；与早期 68 成功的真正交集为 **62**，不是记录中的 63。
- 因而旧“63 条共享成功逐字段一致”超过交集。准确口径是：基线成功集与 pipeline 目录有 **63 个同名文件**（含过期金丝雀），这 63 个文件除 `elapsed_s` 外一致可用于内容自洽；其中真实全量共享成功只有 **62** 条，另 1 条恢复样本在基线是 OOM、没有可对拍成功文件。旧 `1.46×` 使用了把金丝雀算入的 64 成功，不能作为清晰吞吐结论；按 63 成功/2.77 h 重算约 22.7 条/h，相对基线 15.8 约 1.44×，且仍是捆绑变量结果。4.3→2.77 h 只是整套常驻方案相对旧方案的总体墙钟观测。
- **生产 CLI 全量日志补证（2026-12-24 审计 B2 归档）**：12-05 `b2_fla全量重跑` 的 `b2_segment.log` 有 `model_load_start=1`、`model_reuse(tempseg)=110`、`segmentation_complete=111`；三个 `b2_caption_die{0,1,2}.log` 各有 `model_load_start=1`、`model_reuse(captioner)=36`、`annotation_complete=37`，合计 111 条。证据目录有 111 个 `wgo_*.json` 成品，日志显示的是固化两阶段 CLI（`--stage segment/caption`）的生产路径。每个角色进程只需首次加载、其后跨任务复用；总模型加载 1+3 次而非每任务重复。
- 但 B2 并非单变量对照：报告写明同时启用全线 FLA（`FLORA_GDN_KERNEL=fla`）、TempSeg 单 die + Captioner 3 die **静态分片**，执行窗口约 09:40–14:05，报告 wall≈4.4 h；基线是 12-03 ref 的 68/111，而 B2 为 111/111（43 条 OOM 恢复）。所以它能证明生产常驻两阶段在全量任务上实际完成复用与产出，不能证明旧外挂方案 4.3→2.77 h 或吞吐 1.44× / 1.46×。
- 原始 daemon 实验日志中 `model_reuse=0`（wrapper 绕过事件路径）；它与 B2 生产日志分别属于不同配置，不能混为一次运行。证据仍不足以支持性能归因，故维持 `draft`。

## Limits

- 1.46× 不是纯 Session 复用收益，也不能在修正成功数前继续主报；4.3→2.77 h 含角色分工、队列、加载/重启、die 0 中继等整套方案差异，且成功条数不同。
- 不能宣称 64 条全量成功、63 条全量共享成功、111/111 或生产 CLI 已完成全量验证；未验证生产 `FLORA_RESIDENT_SESSION=1` 的同规模实际吞吐。
- 这不是语义精度提升；成功/失败率变化、OOM 边界与 supervisor 行为需在最终定稿时单列。
- 需先把金丝雀旧输出移出统计、做同成功口径与同资源对照，再提升 status。生产 CLI 全量日志缺口已由 B2 补证，但 B2 的配置差异使其不能充当纯 Session 复用的性能对照；不要再称“没有生产 CLI 全量日志”，也不要反过来称“生产 CLI 已验证 1.44×”。
