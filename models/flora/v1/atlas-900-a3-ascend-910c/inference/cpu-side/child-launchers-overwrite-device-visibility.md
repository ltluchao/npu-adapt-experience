---
type: Experience
kind: fix
id: flora/v1/atlas-900-a3-ascend-910c/inference/cpu-side/child-launchers-overwrite-device-visibility
title: Rewarder 并行脚本覆盖外层设备选择，DEV_BASE/LIST 已串联主启动、驱动与补跑（合成回归通过、待 NPU 全链路复跑）
summary: 子进程写死 ASCEND_RT_VISIBLE_DEVICES=0..N−1 会覆盖外层排除坏 die 的设置；新增 FLORA_DEV_BASE/FLORA_DEV_LIST 后 base=1 或列表 0,2..7 的 7 副本达到 111/111、零补跑。2026-12-24 进一步让 pipeline 双入口传列表、retry 默认取列表首 die、内部补跑走 pick_dev/每副本 die 数并加入格式与长度校验；新修订仅通过 CPU mock 控制面回归，待 NPU 全链路复跑。
model: flora
version: v1
target: atlas-900-a3-ascend-910c
stage: inference
side: cpu-side
category: launcher
status: draft
tags: [rewarder, ascend-visible-devices, device-selection, launcher, repair, draft]
stack_npu: Ascend 910_9392 (A3 / 910C; 7–8 logical dies)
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

- 场景：Rewarder 并行脚本在容器内为每个副本设置 `ASCEND_RT_VISIBLE_DEVICES`。有人先在外层导出 `ASCEND_RT_VISIBLE_DEVICES=1,...,7` 以避开 local0/die0，但脚本仍给子进程写死 `0..N−1`，把外层选择覆盖。
- 结果：被排除/占用的 die 仍被用作副本，8 副本中一个因 51 GiB Rewarder 加载 OOM，触发缺片与补跑；这类故障在运行输出里混入，浪费了整轮墙钟。
- 目标：让每个副本的设备由显式 base 或允许列表选择，并与外层设备可见性一致。

## Analysis

- 两层都设置 `ASCEND_RT_VISIBLE_DEVICES` 时，内层脚本的赋值覆盖外层；仅靠容器 `-e` 传环境变量不够。此外补跑路径另起设备变量，若仍用 `% N`，会重新打到已排除的设备。
- 需要的抽象是统一 `pick_dev(i)`：base 模式下取 `base+i`，list 模式下取第 i 个允许 id；主启动和补跑共用同一函数，并对长度/格式不合法 fail fast，而不是让空字符串变成“看到所有 die”。
- 这是 CPU 侧 launcher 的设备枚举缺陷，不归因到 NPU 算子或模型数值。

## Change

- `tools/rewarder_parallel.sh` 新增 `FLORA_DEV_BASE`（默认 0）与 `FLORA_DEV_LIST`（逗号分隔）；`pick_dev()` 按 base+i 或列表索引得到 local die，子进程用 `ASCEND_RT_VISIBLE_DEVICES=$devs` 启动。
- 最初的验证用法：

```bash
# 跳过 local0，使用 local1..7 组成 7 个副本
FLORA_DEV_BASE=1 ... rewarder_parallel.sh
# 或排除已占用的 local1，显式列出其余 7 个 local die
FLORA_DEV_LIST=0,2,3,4,5,6,7 ... rewarder_parallel.sh
```

- 原始脚本的首轮已可用新变量；但初版尚未让整个驱动/补跑一致，2026-12-24 继续补齐：
- `tools/pipeline_end2end.sh` 的两个奖励入口（terminal 与 dense）现都把 `FLORA_DEV_LIST=$REWARD_DEVS` 以带引号的 `-e` 传给容器；外层列表不再在进入 `rewarder_parallel.sh` 后被 0..N−1 覆盖。`FLORA_REWARD_DEVS` 的优先级、默认值与可读提示同步修正。
- `pipeline_end2end.sh` 的独立 `retry_missing` 仍按单 die `--devices 1` 调奖励模型，但当 `FLORA_RETRY_DEV` 未显式设置时，默认改为 `FLORA_REWARD_DEVS` 的第一个设备（而不是硬编码 local1）；因此默认重试不会落到已排除的 die。显式 `FLORA_RETRY_DEV` 仍作为人工覆盖保留，不强制属于奖励列表。
- `rewarder_parallel.sh` 内部补跑不再使用 `repair_round % N` 与固定 `--devices 1`：现在按 `pick_dev((round−1)%N × DIES_PER_REPLICA, DIES_PER_REPLICA)` 取整组设备、传同一个每副本 die 数，并透传 `FLORA_JOBS_PER_REPLICA` 对应的 `--limit`；列表/base 语义在主启动和内部补跑一致。
- `FLORA_DEV_LIST` 现在去掉逗号前后空格，拒绝非整数、空项（首尾逗号或连续逗号）与长度少于 `N×DIES_PER_REPLICA` 的列表，启动前 **exit 2**；`FLORA_DEV_BASE` 也要求非负整数。这样不会再把空串/尾逗号交给子进程或静默落回 local0。

## Verification

- 原有 **主启动** NPU 实证仍限于首轮 `rewarder_parallel.sh`：`FLORA_DEV_BASE=1`、7 副本 terminal **78 s、111/111、零补跑**，dense(bf16) **720 s、111/111、零补跑**；`FLORA_DEV_LIST=0,2,3,4,5,6,7`、7 副本 terminal **80 s、111/111、零补跑**。干净 8 副本基线 terminal 76 s、dense 628 s。它们证明主启动的设备选择有效，不是本轮修订后的新实测，也不是新的 NPU 加速。
- **2026-12-24 CPU mock 控制面回归（通过）**：`tools/tests/test_rewarder_parallel_mock.sh` 只把 NPU worker 换为 mock，实际执行 shell/Python。用 `FLORA_DEV_LIST='0, 2, 3, 5'`、`FLORA_DIES_PER_REPLICA=2`、4 die 启动两副本：日志与实际 trace 显示 replica 0→`0,2`、replica 1→`3,5`；注入一集失败后，内部补跑仍用 `0,2` 且 `--devices 2`，最终 `4/4, errors 0, exit 0`、每条有 score。
- 同套回归验证 `0, x`、长度不足的 `0,2,3`（N=4）、以及 `0,`、`,0`、`0,,2` 均在启动前 **exit 2**；带空格合法列表 `0, 2, 3, 5` 可正常解析。另有 `FLORA_JOBS_PER_REPLICA=1` 用例确认 `--limit` 也进入补跑，未能覆盖时返回 exit 4（不冒充完成）。
- 生产入口的 wiring 断言确认 terminal/dense 两条 `docker exec` 都带 `-e FLORA_DEV_LIST=$REWARD_DEVS`；以 `FLORA_REWARD_DEVS='3,4,5'` 验证默认 `RETRY_DEV=3`、`REWARD_N=3`。这属于 CPU/Bash 静态+脚本级检查，未启动 docker/NPU。
- 这些新回归证明的是设备列表解析、主启动与补跑参数传递/失败边界；**未在真实 NPU 上重跑修改后的 pipeline→parallel→repair 全链路**。

## Limits

- 主启动的 base=1 与 list=0,2..7 的 111/111 NPU 结果仍是旧修订的实测；2026-12-24 新增的 pipeline 列表传递、独立 retry 默认首 die、内部补跑用同一 picker/DPR/limit、异常列表校验只有 CPU mock/脚本级证据，不应写成已验证的 NPU 端到端结果。
- `FLORA_DEV_LIST` 仍只校验语法与数量，不检测重复设备，也无法从脚本内知道容器实际可见设备数量；`FLORA_DEV_BASE+idx` 超出硬件可见范围时仍要由真实运行报错。未测隐藏可见性/跨容器调度器改变设备映射的情况。
- 显式 `FLORA_RETRY_DEV` 仍允许操作者指定任意单 die（可不在奖励列表内）；这是保留的覆盖入口，不是默认行为。独立 `retry_missing` 一次只用一个 die，不会像内部补跑那样使用 `DIES_PER_REPLICA` 或跨组轮换。
- 不要把该修复外推到其他并行驱动/其他框架的 `ASCEND_RT_VISIBLE_DEVICES` 行为；因此仍标 `draft`，待真实 NPU 全链路复跑（包括需要补跑的一轮与异常列表拒绝）后再考虑升格。
