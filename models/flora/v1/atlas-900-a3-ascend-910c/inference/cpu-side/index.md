<!-- description: Flora Rewarder 推理 CPU 侧的多 die 部署、no-thinking 与解析经验。 -->

# Concepts

* [Rewarder 多 die 并行选择：整模型放得下时用数据并行提吞吐，PP2×2 仅作 4 相机 rubric 的容量探针](rewarder-parallelism-pipeline-capacity-data-parallel-throughput.md) - terminal 与 dense 的每卡可容纳完整副本，4 副本×1 die 数据并行实测 159/247 s 完成全量；4 相机 rubric 的 PP2×2 只有单集、0 个有效解析样本的 job_s 探针，不能当作已验证吞吐或正确性。
* [Rewarder rubric 的 --no-thinking opt-in：单集 job_s 401→6.2 s，10/10 可解析但仅 7/10 同分](rubric-no-thinking-decode-and-parser-fallback.md) - 在 rubric 用 chat template 关闭思考链并只在 no-thinking 模式整段回退解析，bf16/3072 同配置跨 run 的 10 集单集 job_s 均值 400.9→6.22 s、解析样本 20/30→30/30；7/10 同分、2 集由无效转有效、1 集变差且无 GT，不能叫更准。
