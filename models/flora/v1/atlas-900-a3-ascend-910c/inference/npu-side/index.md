<!-- description: Flora Rewarder 推理 NPU 侧的算子、数值、量化与解码经验。 -->

# Concepts

* [Flora Rewarder GDN prefill 的 solve_triangular 路径慢约 19×，改用显式前代](gdn-forward-substitution-for-slow-triangular-solve.md) - Flora Rewarder 的 Qwen3.5 Gated DeltaNet 在昇腾上走 torch.linalg.solve_triangular 分支比同一函数的显式前代分支慢约 19×；纯 PyTorch 路径切到前代后 T=3995 单次 573.6→28.7 ms，Rewarder 300 集分数 299/300 一致，但并非逐位等价。
* [FLA 读不到 192 KiB UB 而回退 64 KiB，显式告知容量后单算子 20.4→12.2 ms](fla-ub-capacity-override-avoids-64kib-fallback.md) - Ascend 910 的 venv 中 FLA 因无法导入 tbe 把 UB 容量回退为 64 KiB；在导入 FLA 前设置 ASCEND_UB_CAPACITY_BITS=1572864，T=3995 的 GDN 单算子 20.4→12.2 ms，原始日志仅确认 absmax 相同。
* [显式前代后改用 FLA/Triton 近似 GDN，Rewarder prefill 单算子再快 1.41–1.81×](fla-triton-approximate-gdn-kernel.md) - 在已能运行的 Rewarder 纯 PyTorch GDN 路径上启用 FLA/Triton 内核，T=2822/3995 的 GDN 调用由显式前代 21.9/28.7 ms 降到 12.1/20.3 ms，但输出是近似的；300 集分数 298/300 相同，不能当作无损替换。
* [Qwen3.5 增量解码显式传 M-RoPE position_ids，避免缓存长度与单 token 错位](explicit-mrope-position-ids-for-incremental-decode.md) - 手写单 token greedy 循环在非空 KV cache 上调用 Qwen3.5 时，默认 position_ids 由整段 attention mask 生成，与长度 1 的输入不匹配；按三路 M-RoPE 显式传 cache 长度加 rope_delta 后 300 集可出分，但原始报错日志缺失，暂为 draft。
* [accelerate.dispatch_model 多 die 前向出现层 16 指数放大与 NaN，改用手写连续层块流水线](replace-accelerate-dispatch-with-contiguous-layer-pipeline.md) - Rewarder 在 4 die 上使用 accelerate.dispatch_model 时 BF16 从层 16 起数值逐层放大并出现 NaN；改用手写连续层块 PP、只跨卡搬前向输入后恢复有效输出，300 集 score 与 4 副本 300/300 相同。
* [Rewarder terminal 用 score-prefix 只解一个数字 token，单集 job_s 2.05→1.50 s](terminal-score-prefix-constrained-decoding.md) - terminal 输出格式固定为 Score 加 1–5 一个数字；把 Score 前缀拼入 prompt 并把 lm_head 收窄到五个数字，20 集同口径 job_s 2.05→1.50 s、整数分 20/20 相同；300 集 296/300 同分，但概率并非 full-vocab 等价。
* [Rewarder terminal 只量化 192 个 MLP Linear：HBM 51→35 GiB，单集 job_s 约降 7%](terminal-w8a8-mlp-quantization-for-memory-and-latency.md) - terminal 是 prefill 主导负载，把 64 层 MLP 的 gate/up/down 共 192 个 Linear 转为 W8A8，显存 51.0→35.0 GiB、300 集 job_s 均值约降 7.1%；整数分 293/300 相同但概率/连续奖励大量变化，不是精度提升或输出等价。
* [Rewarder dense 开启 W8A8 后 5/5 输出漂移，过程奖励保持 bf16、不要沿用 terminal 量化](dense-reward-w8a8-output-drift-keep-bf16.md) - dense 过程奖励在 bf16 与 W8A8 下各自 100% 确定，但同输入跨精度 5/5 条都有字段变化、4/5 质量串改变、mean 最大下降 0.6503；没有 GT，不能叫“更不准”，但已足以建议 dense 保持 bf16、不要沿用 terminal 量化，尚未做代码级强制禁用。
* [Rubric 跨任务合并 KV cache 批解码仅 4 步 token 一致，150 步第 7 步发散](rubric-cross-job-kv-cache-merge-batching-probe.md) - 探针把两个 rubric 作业的 KV 与 GDN 状态克隆后沿 batch 合并，4 步 argmax 无 token 差异但 logit 差 1.10；150 步时一个作业第 7 步翻转并级联，未合并且同批宽的对照也同点翻转；仅 draft，未进生产。
