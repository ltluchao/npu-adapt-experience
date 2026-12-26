<!-- description: 训练 NPU 侧：算子、数值与通信。 -->

# Concepts

* [HCCL EJ0003 端口绑定失败（重启后）：清 /dev/shm 残留 + 延时重启 + 超时加固](hccl-port-residue-ej0003.md)
* [16die 进程静默消失（日志止于 Start Training）：推断单 die OOM，降 bs/grid 后跑通](silent-exit-single-die-oom.md)
* [spconv → mx_driving.spconv 接口层替换 + replace_feature monkey-patch](spconv-mx-driving-replacement.md)
* [torch.unique 109ms×15=1636ms/iter：sort+diff+cumsum+scatter_add_ 重写消除](unique-rewrite-sort-cumsum.md)
