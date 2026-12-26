<!-- description: 训练 CPU 侧：启动、环境与数据。 -->

# Concepts

* [bev_infos None 异常帧跳过 + 日志反查剔除坏 clip](bev-infos-none-frame-filter.md)
* [HCCL 16 die 组网缺少一个 rank 时以 14 die 配置恢复训练](hccl-connect-timeout-16die.md)
* [loss log variables are different across GPUs：tensor([0.0]) 判 False](log-vars-key-mismatch-ranks.md)
* [map_annos 10.36GiB blob 全量驻留 shm + COW 泄漏：mmap 懒加载治理](mapannos-store-mmap.md)
* [双机 NPU 训练重启前确认旧任务退出和资源回落](restart-hygiene-fork-storm.md)
* [多卡 DataLoader 报 Bus error 时排查容器共享内存](shm-bus-error-dataloader.md)
