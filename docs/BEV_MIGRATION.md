# BEV 定制工程的旧路径与经验 ID 对照

按开源模型家族查找经验，按工程修订号判断验证范围。下表的路径相对于 `models/`，同时也是经验 `id` 的前缀。迁移时只替换对应前缀，保留硬件、阶段、执行侧和文件名。

| 旧前缀 | 新前缀 | 篇数 | 关联依据 |
|---|---|---:|---|
| `bevfusion-od-autolabel/unversioned+custom.od-autolabel.r1/` | `bevfusion/custom.od.r1/` | 7 | 检测工程复用 BEVFusion 系稀疏编码与融合组件 |
| `bevfusion-od-autolabel/unversioned+custom.od-autolabel.r2/` | `bevfusion/custom.od.r2/` | 2 | 同一检测工程的权重转换和加载 |
| `bev-e2e-multitask/unversioned+custom.multitask.r1/` | `bevfusion/custom.multitask.r1/` | 2 | 多任务检测分支采用 BEVFusion 系组件，地图与占用分支关联 MapTR 和 FlashOCC |
| `bev-e2e-prelabel/unversioned+custom.driving.r1/` | `maptr/custom.driving.r1/` | 4 | 行车地图预测头采用 MapTR 风格 |
| `bev-e2e-prelabel/unversioned+custom.parking.r1/` | `maptr/custom.parking.r1/` | 7 | 泊车地图预测头采用 MapTR 风格 |

## 如何解读

- `version.relationship` 为 `component` 表示复用了相关组件，`architecture` 表示架构关联。后者没有确认从上游代码直接派生。两种情况下都应先核对正文里的触发条件。
- `r1` 和 `r2` 标识工程修订。未核实具体上游版本时，保留 `upstream_version: null` 和 `base_verified: false`。实测值只适用于各篇记录的环境。
- 多模型组合只归档一次。可通过 `tags` 或 `version.related_models` 找到其他关联模型。框架、数据加载和通信类经验可能适用于更多模型，复用时先检查 `Limits`。

## 更新本地引用

外部索引按上表更新 22 个旧 ID，并重新读取新正文。若以 ID 为主键，替换旧记录以免重复召回。旧分支投稿从最新 main 建分支，按新路径更新 `id`、`model`、`version` 和正文中的相对引用，保留原始验证范围。
