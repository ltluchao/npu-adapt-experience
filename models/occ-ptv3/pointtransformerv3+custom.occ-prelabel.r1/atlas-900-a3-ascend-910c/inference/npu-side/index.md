<!-- description: 推理 NPU 侧：算子与运行时适配。 -->

# Concepts

* [pointops CUDA 扩展的纯 torch 替换库与推理入口 bootstrap](pointops-torch-npu-bootstrap.md)
* [torch_scatter.segment_csr 无 NPU kernel → 强制 CPU 回退](segment-csr-cpu-fallback.md)
* [spconv 5D 卷积权重布局差异 → 装载前 permute(1,2,3,4,0)](spconv-5d-weight-permute-load.md)
