<!-- description: 推理 NPU 侧：算子与运行时适配。 -->

# Concepts

* [NPU 架构号查 GPU shm_size_dict 落空 → 硬编码 cuda_capability 绕过](cuda-capability-shm-size-hardcode.md)
* [DCNv4 CUDA 扩展 → 纯 torch drop-in 重写（grid_sample 路径）](dcnv4-torch-pure-dropin.md)
* [推理入口绕开 MMDataParallel 包装（CUDA 语义阻断 NPU 迁移）](mmdataparallel-bypass-capability-hardcode.md)
