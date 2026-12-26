---
type: Experience
kind: optimization
id: alpamayo/1.5+custom.v3.r1/atlas-900-a3-ascend-910c/training/npu-side/hccl-buffsize-allgather-scaling
title: Alpamayo 11 机 910C 训练 AllGather 随规模失速：HCCL_BUFFSIZE 200→2048 MB，稳态步时 3.17→2.63 s
summary: 176 rank、BF16 ZeRO-2 训练中，同步 AllGather 从 1 机约 67 ms 增至 11 机约 527 ms，占 11 机步时增量 82.6%；仅把 HCCL_BUFFSIZE 从默认 200 MB 调到 2048 MB，30 步稳态步时 3.1697→2.6264 s、扩展效率 79.06%→95.41%，100 步复测为 2.6339 s、95.14%。
model: alpamayo
version: 1.5+custom.v3.r1
target: atlas-900-a3-ascend-910c
stage: training
side: npu-side
category: performance
status: verified
tags: [alpamayo, hccl, allgather, hccl-buffsize, scaling, distributed-training]
stack_npu: Ascend 910_9392 (A3 / 910C; 11 nodes × 16 die = 176 rank)
stack_os: Ubuntu 22.04.5 LTS aarch64
stack_python: "3.11.15"
stack_cann: "9.0.0 (V100R001C10SPC001B250)"
stack_driver: 26.0.rc1
stack_torch: "2.8.0+cpu"
stack_torch_npu: "2.8.0.post4"
stack_framework: DeepSpeed 0.18.9; Transformers 4.57.1; Alpamayo training stack
updated: 2026-12-26
---

## Context

- 场景：基于 Alpamayo 1.5 的定制版本多机训练，11 台 Ascend 910C、每台 16 die，共 176 rank；BF16、DeepSpeed 0.18.9 ZeRO-2，micro batch 2 / rank，梯度累积 2，global batch 704。
- 基线：1 机 100 次 optimizer step 均值 2.506 s、整组吞吐 25.54 样本/s；11 机为 3.230 s、217.97 样本/s，相对 1 机扩展效率 77.59%，11 机比 1 机多 0.724 s/step。
- 约束：`overlap_comm=false`、`reduce_bucket_size=200,000,000`、`allgather_bucket_size=200,000,000` 不变；优化目标是不引入 overlap 或量化，减少纯通信造成的扩展损失。

## Analysis

- 11 机分阶段计时增量：前向 −0.012 s、反向 +0.111 s、参数更新阶段 +0.599 s；其中 AllGather +0.598 s（0.075→0.673 s），占全部 0.724 s 步时增量的 82.6%。
- 覆盖 11 台节点的 12 个 rank（首节点 2 个 local rank，其余节点各 1 个 local rank）NPU profiler 显示：每 optimizer step 有 4 次 AllGather，对应 VLM 1.304648192B、动作专家 0.503362048B 两组主参数和两个小投影组；两组主 AllGather 约 550 ms（跨 rank 532.7–569.4 ms）和 183 ms（173.3–204.2 ms），AllReduce 24 次合计约 100–185 ms。非重叠通信 0.88–0.97 s/step，`Overlapped=0`；没有持续落后的单 rank。
- 查 DeepSpeed 0.18.9 源码：当前 PyTorch 提供 `torch.distributed.all_gather_into_tensor`，`all_gather_dp_groups()` 进入 `all_gather_into_tensor_dp_groups()`，对每个参数组直接调用一次 AllGather，不读取 `allgather_bucket_size`；4 次 AllGather 与 4 个参数组吻合，调大该桶大小不能减少这两组主通信。
- 隔离通信算子后，纯 `torch.distributed.all_gather_into_tensor`（bfloat16，两张大张量，每个 rank 先校验输出正确）的两组合计 p50 在 1/2/11 机分别约 66.67/139.00/527.49 ms。双流并发 11 机仅快 1.6%；已有 `overlap_comm` 开关的收益也只有 1.70–2.21%（低于 3% 门槛，且伴随短测数值变化和开环评测风险），因此保持关闭。
- 检查 HCCL 环境变量发现 `HCCL_BUFFSIZE` 未设置，默认 200 MB；HCCL 缓冲区大小为每个通信域 2×`HCCL_BUFFSIZE`，数据量超过缓冲区时可能降速。两个主 AllGather 的参数量分别约 2.61 GB 和 1.01 GB（BF16），均远大于 200 MB。11 机扫频：200/512/1024/2048/4096 MB 对应两组 AllGather p50 527.49/211.98/121.56/86.69/63.67 ms，176 rank 输出正确性全部通过。

## Change

- 只设置环境变量，默认值 200 MB 改为 2048 MB：

```bash
export HCCL_BUFFSIZE=2048
```

- 不改模型、数据、训练代码、DeepSpeed 配置、通信桶、并行策略和 `overlap_comm=false`。
- 2048 MB 是性能与 HBM 的折中候选；上线出问题时删除该环境变量即可回退到默认 200 MB。内存余量不足时改回 1024 MB；不要采用 4096 MB。

## Verification

- 原始贡献者实测：同一初始权重、同一训练配方和数据顺序，11 机 176 rank、30 个 optimizer step，第 6–30 步为稳态；每个 rank 用 Trainer 回调记录同步后的 step wall time，`npu-smi` 每 5 s 在所有 die 上采样 HBM。

| HCCL_BUFFSIZE（MB） | 稳态均值（s） | P95（s） | 吞吐（样本/s） | 扩展效率 | 稳态峰值 HBM（MB） |
|---:|---:|---:|---:|---:|---:|
| 200（默认） | 3.1697 | 3.2805 | 222.10 | 79.06% | 46,362 |
| 1024 | 2.6751 | 2.7109 | 263.17 | 93.67% | 49,657 |
| 2048 | 2.6264 | 2.6529 | 268.05 | 95.41% | 53,753 |
| 4096 | 2.5946 | 2.6434 | 271.33 | 96.58% | 61,947 |

- 2048 MB 另做一次 100 步复测：第 6–100 步均值 2.6339 s、中位数 2.6364 s、P95 2.6826 s、吞吐 267.28 样本/s、扩展效率 95.14%、运行峰值 HBM 53,754 MB。100 步运行的前 30 步与 30 步运行的均值差 0.0098 s（0.37%）。
- 与原始 11 机 3.230 s / 217.97 样本/s / 77.59% 相比，2048 MB 的 100 步结果对应步时 −18.5%、吞吐 +22.6%、扩展效率 +17.55 个百分点；与 1 机 2.506 s 相比仍差 0.120 s（4.8%）。
- 正确性回归：11 机纯 AllGather 微基准中 176 个 rank 输出正确；训练日志中 200 MB 对 2048 MB 的共同日志点最大 loss 绝对差 0.0007、grad_norm 最大相对差 1.03%。同配置 2048 MB 的 30 步和 100 步运行在前 30 步也有 loss 0.0004、grad_norm 0.64% 的差异，差异与同配置重跑同量级；不是逐位一致。证据级别：原始贡献者实测，本仓库未独立复跑。

## Limits

- 只验证了表中的 Ascend 910_9392 / CANN / PyTorch / torch_npu / DeepSpeed 栈、11 机 176 rank、BF16 ZeRO-2、micro batch 2 × 累积 2；其他节点数、拓扑、版本或推理场景需重新验证。
- 当前训练级验证从给定初始化权重起跑 30/100 步，尚未完成生产 checkpoint 上的长跑、权重对比和 512 条 clip 的 ADE/FDE 精度门禁；不能把本条的短跑数值一致性当作长期精度结论。
- `HCCL_BUFFSIZE` 可能改变 HCCL 选取的算法或归约顺序，输出不保证逐位相同。4096 MB 只快约 1.2%，但峰值 HBM 61,947 MB（容量 65,536 MB，仅剩 3,589 MB），未采用；2048 MB 剩余 11,783 MB，生产仍需逐 die 监控 HBM，接近约 58,000 MB、出现 OOM 或重试时回退到 1024 MB。
- 未验证 GPU/其他加速器；没有使用量化、算子替换或通信计算重叠。升级 CANN、torch_npu 或 HCCL 后，应重测同规模的 AllGather 曲线和峰值 HBM。
