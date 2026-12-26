---
type: Experience
kind: fix
id: flora/v1/atlas-900-a3-ascend-910c/inference/cpu-side/incomplete-reward-merge-silent-loss
title: Rewarder 并行合并缺 13/111 却 exit 0：期望 ID 对账、补跑与结果过滤修复（合成回归通过，待 NPU 复跑）
summary: 某副本因设备占用 OOM 没产出分片时，旧合并直接跳过缺片并打印 98/111、errors 0、exit 0。后续补跑版又被发现把原始 repair_shard 任务行与旧 error 行当结果，可能误报 111/111；2026-12-24 收窄结果匹配、过滤旧错误、传播合并失败并补齐补跑设备/上限，CPU mock 控制面回归通过，修订版尚未 NPU 复跑，仍为 draft。
model: flora
version: v1
target: atlas-900-a3-ascend-910c
stage: inference
side: cpu-side
category: data
status: draft
tags: [rewarder, parallel, completeness, silent-loss, repair, draft]
stack_npu: Ascend 910_9392 (A3 / 910C; 7–8 replicas x 1 die)
stack_os: Ubuntu 22.04 aarch64
stack_python: "3.11.14"
stack_cann: 8.5.0
stack_driver: 26.0.rc1
stack_torch: "2.11.0"
stack_torch_npu: "2.11.0"
stack_framework: Transformers 5.22.1
updated: 2026-12-24
---

## Context

- 场景：Rewarder 并行驱动按 shard 启动多个副本，再合并 `out*.jsonl`。一次 8 副本 111 条任务中，replica 0 的 die 被外部作业占用约 22.5 GB，加载 51 GiB Rewarder 时 OOM，没有 `out0.jsonl`。
- 旧 `do_merge` 只数存在的分片，结果打印 **`merged 98/111, errors 0` 且进程 exit 0**；缺失的 13 条（全在 replica0）没有进入补跑。表面上成功结束，但数据已经静默丢失。
- 目标：用订单期望 ID 集校验合并完整性，而不是只数输出文件；缺项自动在可用副本补跑，仍不完整必须非零退出。

## Analysis

- 分片文件存在/记录的 `errors=0` 不等于覆盖了全部输入；只要某 replica 在启动阶段失败，它就会缺失整个 out 文件。当旧合并把“看到的错误行数”为 0 当成功，就制造了静默丢单。
- 完整性不变量应是：最终 ID 集合（来自稳定 `order.txt`）减去成功记录 ID 集合为空。缺失的 ID 应从期望订单重新取原任务，不能在合并阶段用文件数推断。
- 旧错不在 NPU 生成，而在主控侧的合并/退出码/对账。只补“期望 ID 差集 + 缺件补跑”仍然不够：继续审计发现 `repair*.jsonl` 这个宽 glob 会把补跑**输入** `repair_shard.jsonl` 也读进结果；原始任务行只有 `id`、没有 `error`，因此会被当作成功，而且排序在 `repair1.jsonl` 之后，可能覆盖真正带 score 的补跑结果。旧 error 行又在成功行之后追加，同样可能把补跑成功重新标成 error。
- 因此此前根据旧 `do_merge` 得出的“补跑后 111/111”不能当作有效的带分结果证明；它可能只是数到了原始任务行。修复必须同时约束结果文件集合、错误行覆盖顺序、退出码与补跑参数。

## Change

- 保留 `order.txt` 期望集与成功 ID 集对账：缺失打印 `!! INCOMPLETE` 并以 **exit 3** 报缺；自动补跑，仍缺则 **exit 4**。
- **2026-12-24 合并修复**：结果只接受形如 `out<数字>.jsonl` 与 `repair<数字>.jsonl` 的文件，排除 `repair_shard.jsonl` 等输入；成功已存在的 id 不再输出其旧 error 行，只给仍未解决的期望 id 写 error；非“缺件(3)”的合并失败（例如 order 缺失、Python 异常）直接传播非零退出，不再落入补跑后返回 0。
- **补跑参数统一**：每一轮补跑按 `pick_dev` 取完整 `DIES_PER_REPLICA` 设备组并传 `--devices "$DIES_PER_REPLICA"`；传入 `--limit`，所以 smoke cap 不会被补跑悄悄绕过。设备列表的基址/范围校验与生产入口串联由另一条设备选择经验负责。
- 这是本地适配脚本的修订；公开 PR 只记录经验与验证结果，不携带适配源码。修订版尚未在实际 NPU 上复跑。

## Verification

- 真实故障注入记录确实观察到：8 副本缺 1 个分片的 13 条，旧合并仍打印 **98/111、errors 0、exit 0**；这是缺失/静默成功的原始动机。
- **撤回旧验证**：此前记录的“补 13→111/111、exit 0、145 s（dense 1118 s）”等补跑后成功数不能证明 111 条都带有效 score。按旧 `do_merge` 的 glob，`repair_shard.jsonl` 的原始任务行会被当作成功，因此这些完成数可能被污染；本 PR 不再用它们证明修复有效。
- **2026-12-24 CPU mock 控制面回归（通过）**：`tools/tests/test_rewarder_parallel_mock.sh` 用真实 Bash 执行 `rewarder_parallel.sh`、真实 Python 做 JSON/glob/对账，只把 NPU worker 替换为确定性的 mock。4 个任务、2 副本×2 die：初始让 `b` 返回 error，首次合并得到 `merged 3/4, errors 1` 并 exit 3；补跑后 `merged 4/4, errors 0`、exit 0，最终 4 条都有 `score/job_s`，不再含原始任务行或 `b` 的旧 error。另验证：order 缺失的非缺件合并错误 exit 1；`FLORA_JOBS_PER_REPLICA=1` 时补跑也受限，仍有缺项则 exit 4，不会假成功。全套 5 组断言通过（同时覆盖设备列表/入口的部分见另一条经验）。
- 这些是新修订代码的**离线控制面证据**，不等价于真实 NPU 模型产分的端到端复跑。

## Limits

- 当前主要限制是**修订后尚未做真实 NPU 端到端复跑**：mock 证明控制面在注入缺项/旧 error/原始输入泄漏时的行为，不证明真实 Rewarder 经过补跑 1:1 产分、下游 `annot_to_reward` 使用合并结果时没有别的字段/协议问题。
- `FLORA_JOBS_PER_REPLICA` 是每副本上限；如果上限让任务总数无法覆盖，补跑受限后最终必须返回 exit 4，这是有意行为，不应把它当全量成功。
- resume 会复用既有编号结果，旧 error 行会被成功集合过滤，`repair_shard.jsonl` 也不再被误读；但 resume 与真实 NPU 组合尚未端到端验证。
- 作业 worker 自己若错误地输出只有 `id` 没有 `error` 的原始任务行，仍会被协议视为成功；控制面只能修结果文件与错误优先级，不能替模型产物做字段内容校验。
- 因此仍标 `draft`。下一步必须在真实 NPU 上复跑缺片/补跑场景，检查最终 OUT 的每个期望 id 都有 score、无原始任务行、下游无 error/None、退出码符合预期，再考虑升格；不得沿用旧的补跑后 111/111 作为证明。
