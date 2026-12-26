---
type: Experience
kind: optimization
id: flora/v1/atlas-900-a3-ascend-910c/inference/npu-side/rubric-cross-job-kv-cache-merge-batching-probe
title: Rubric 跨任务合并 KV cache 批解码仅 4 步 token 一致，150 步第 7 步发散
summary: 探针把两个 rubric 作业的 KV 与 GDN 状态克隆后沿 batch 合并，4 步 argmax 无 token 差异但 logit 差 1.10；150 步时一个作业第 7 步翻转并级联，未合并且同批宽的对照也同点翻转；仅 draft，未进生产。
model: flora
version: v1
target: atlas-900-a3-ascend-910c
stage: inference
side: npu-side
category: performance
status: draft
tags: [rewarder, rubric, kv-cache, batching, gdn-state, decode, draft]
stack_npu: Ascend 910_9392 (A3 / 910C; 1 die)
stack_os: Ubuntu 22.04 aarch64
stack_python: "3.11.14"
stack_cann: 8.5.0
stack_driver: 26.0.rc1
stack_torch: "2.11.0"
stack_torch_npu: "2.11.0"
stack_framework: Transformers 5.22.1; custom npu_engine
updated: 2026-12-24
---

## Context

- 场景：Flora Rewarder rubric 的 decode 每步约千次 kernel 启动，长输出时解码主导。同一 prompt 的 n 个样本已经可以批解码，但不同 rubric 作业各跑各的会重复付出小 batch 的启动开销。
- 假设：两个作业各自完成 prefill 后，把它们的 KV cache 和 GDN 循环状态合并成一个 6 行 batch，沿轨迹一起 decode；若数值行为可接受，就能把每步成本摊给更多序列。
- 这条只记录跨任务状态合并的探针，不是已经可用的生产优化；目标是给出机制边界和需要补的证据。

## Analysis

- 两个 rubric 作业的原始 prompt 长度不同；探针先各自左填充到共同长度 L=3817，独立 prefill，再在生成任何 token 之前克隆状态并加宽到 3 个样本，两个作业共 6 行。
- 要沿 batch 维拼接的不只 attention `keys/values`，还包括 GDN 的 `conv_states` 与 `recurrent_states`，并同步 `is_initialized`、`cumulative_length`、`has_previous_state` 等状态；漏掉任一状态都会破坏独立性。
- 同一 prompt 复制成 1/3/6 行的批宽扩展只能说明“同任务批宽的边际开销低”，不能证明跨任务拼接正确；本条验证的是两个不同作业的 cache 合并。
- 先前 `rubric_xjob.log` 探针对齐位置有 bug（6/6 `match=False`，参考与合并序列位置不一致），已作废，不用于结论。不能把它当跨任务合并不正确或加速的证据。

## Change

- 仅探针：`rewarder/scripts/probe_merge_real.py`（错起始 token 的独立性自检用其 `--selftest`），以及不合并批宽对照 `probe_merge_control.py`。生产 `rubric_reward_npu.py` 仍只做同一 prompt 的 n 样本批解码，`npu_engine.py` 的 `generate_batch` 没有跨任务合并入口，也没有 CLI/环境变量开关。
- 探针流程：左填充两作业 → 独立 prefill → 在首步前 clone → 将 attention K/V 与 GDN conv/recurrent 状态沿 batch 维拼接、加宽到 3 样本 → 合并后逐步 decode → 与每个作业独立生成逐 token 比较 logits 和 argmax。
- 独立性自检（`probe_merge_real.py --selftest`）：给其中一个作业错位起始 token，确认合并行仍独立、错误行会发散；这只验证状态隔离，不证明长序列数值等价。

## Verification

- 原始 `merge_real2.log`（单 die、W8A8-MLP、rubric、2 作业×3 样本=6 行、4 步）：无 token mismatch，但 `worst|dlogit|=1.1016`；脚本的 `merge OK` 只检查 argmax token，**不是逐位相同或分数级通过**。
- 同一设置跑到 150 步：作业 1 在 **step 7** 出现 `tok=579`、独立参考 `ref=32570`、logit 差约 0.812，随后级联发散；末尾 `merge MISMATCH worst|dlogit|=36.2500`。作业 1 只有 45/450 行 token 对齐（10%）；作业 0 在 step 18 首次不一致，仍有 447/450 对齐。并非“两个作业都在第 7 步翻转”。
- 负向对照：**不合并**、只把同一作业 1 的 6 行加宽运行 150 步，也在第 7 步同一 token 翻转（90/900 对齐，10%）。这说明至少该作业的翻转来自 batch 与单行的数值差异，不是 concat 独有缺陷；但只有单作业对照，不能外推为所有合并数值等价。
- 同 job 批宽探针（W8A8、12 步去前 2 步）：1/3/6 行每步 **124.3/129.3/132.0 ms**，折合每序列 **124.3/43.1/22.0 ms**；这只是同 prompt 加宽，不是跨任务合并的端到端收益。另一旧 `rubric_batch_scaling.log` 在 6 行处 `NameError`，6 行数据取自有字段的受控脚本。
- 证据为原始贡献者探针日志与 JSONL 重算；无独立复跑、无 rubric 分数级 A/B、无 GT、无端到端墙钟。
- **2026-12-24 复核**：生产 `rewarder/batch_utils` 仍没有跨任务 cache 合并入口；证据目录只有早期 probe 日志/脚本，没有新的生产实现、分数级对照或端到端墙钟。当前可用 CPU 环境无 NPU，也不能补原栈的 rubric 分数 A/B。因此保持 draft；该 PR 不能以现有探针升格，后续需先解决“不合并的同批宽对照也发散”的数值稳定性，再做生产集成。

## Limits

- **未进入生产代码，没有开关**；两个作业、单 die、W8A8、单模型/两种任务的短探针不足以支持上线。
- 4 步仅 token 级一致，logit 已差 1.10；150 步发生级联发散。未合并的同批宽对照也发散，说明当前批解码数值本身不稳定；不能归因于单一 concat 或声称已修复。
- 未测分数、medoid、各 rubric 字段或人工 GT，不知道 token 差异是否改变奖励；也未测显存、总墙钟、加载或合并开销。
- 需要先做生产集成、跨任务分数级 A/B、长序列一致性、单行/多行/合并的受控阶梯和端到端墙钟，才能升 `reproduced`/`verified`；当前 `draft` 仅供后续研究，不应作为 PR-ready 优化提交。
