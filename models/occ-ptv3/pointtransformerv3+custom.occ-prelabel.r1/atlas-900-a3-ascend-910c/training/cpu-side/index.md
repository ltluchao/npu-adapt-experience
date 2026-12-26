<!-- description: 训练 CPU 侧：启动、环境与数据。 -->

# Concepts

* [CANN 装在版本化路径：train/test 注入 TBE sys.path 与 ASCEND_* 环境变量](cann-tbe-path-injection.md)
* [评测路径缺 pointops 算子库：test.py 空模块 mock + evaluator 原生 fallback](test-pointops-mock-fallback.md)
* [torch 2.6 升级：设备后端自动加载与 torch_npu 双重注册 → 提前设置 TORCH_DEVICE_BACKEND_AUTOLOAD=0](torch26-backend-autoload-conflict.md)
* [torch 2.6 升级：torch_scatter 抛 OSError 逃逸 ImportError 兜底 → lazy import 解耦可选依赖](torch26-scatter-lazy-import-oserror.md)
* [torch 2.6 升级：torch_scatter 预编译 wheel ABI 失配 → 源码重编译](torch26-torch-scatter-abi-rebuild.md)
* [训练数据路径与 GPU 环境不匹配：改容器挂载并重建 pkl 清单](train-data-path-pkl-rebuild.md)
