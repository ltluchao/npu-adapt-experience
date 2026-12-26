# 知识分类与目录规范

本文件定义 `models/` 的目录、唯一内容模板和机器校验字段。本知识库面向 AI 检索与复用：**一条经验只回答一个明确问题，结构固定，不收录图片、长报告或重复的模型故事。**

## 0. 收录范围（硬性准入）

本库只收录**在真实 NPU 模型适配过程中产生、能够复验的工程经验**。每篇必须如实标记为以下一种 `kind`，否则禁止提交：

- **`fix`（适配问题）**：在迁移到 NPU、训练或推理过程中**实际遇到**的阻塞、报错、崩溃、精度/指标异常、兼容性或环境问题，且有定位过程及已验证的修复或规避方案。
- **`optimization`（适配优化点）**：在已经能运行的 NPU 适配链路上，针对吞吐、延迟、显存、启动时间等实际瓶颈做出的优化；必须有基线数据、瓶颈/改动依据、同口径前后对比和正确性回归验证。

以下内容**不属于收录范围，禁止提交**（包括以 PR、issue、模板示例、测试数据或 README 补充的形式）：

- 与具体模型 NPU 适配无关的通用教程、编程入门、API 手册、框架介绍、论文笔记、新闻、路线图或宣传材料；
- 没有在本次适配中实际发生的问题、凭空假设的故障、纯理论推导或无法复现的猜测；
- 只有“可以试试”“理论上更快/更省”的优化点子，没有基线指标、实测结果或正确性验证；
- 泛泛的最佳实践清单、经验口号、学习笔记、个人感想、会议记录，或没有具体问题/优化依据的内容；
- 单纯的上游版本发布说明、漏洞公告、功能请求、debug 过程流水账而没有沉淀成可复用的问题或优化结论；
- 与本库模型、版本、硬件目标或阶段/侧无关的代码片段、配置摘抄、工具使用说明；
- 需要本地或内网环境才能复现、又无法给出任何脱敏证据或可复核判据的内容。

**不符合范围的内容不要提交 PR。** 不确定某个主题是否符合时，先在 issue/discussion 中说明“实际遇到的问题或已实测的优化点”并征得维护者确认，再写正文。维护者应关闭/拒收不符合范围的 PR，不能因为格式通过校验就合并。`draft` 只表示范围符合但证据尚待补充，不表示可以收录无关内容。

## 1. 定位顺序

```text
模型 → 版本 → 硬件目标 → 训练 / 推理 → CPU 侧 / NPU 侧
```

- **模型**：稳定的模型族标识，例如 `flashocc`。
- **版本**：模型版本号，例如 `v1`、`2.0` 或 `flashoccv2`。
- **硬件目标**：实际完成适配验证的硬件平台/加速器，例如 `atlas-900-a3-ascend-910c`。同一版本可在多个硬件目标上验证，每个目标独立目录。
- **阶段**：只取 `training` 或 `inference`。
- **侧**：只取 `cpu-side` 或 `npu-side`，指经验的主要落点，不表示只有这一侧受影响。

## 2. 模型准入

按开源模型家族归类，保留实际适配版本。定制工程中可公开复用的经验也可收录。

- `model` 是检索入口。复用了开源组件时在 `Context` 写明组件。仅借鉴架构时明确写“架构关联”，避免暗示直接派生。
- `version` 区分实际验证的工程版本，例如 `custom.driving.r1`。没有确认上游版本时不要将框架版本或工程修订号标成官方版本。
- 多模型组合按主要相关模块归档一次，其他相关模型用 `tags` 标注。`Verification` 保留原实测，`Limits` 说明迁移前提。定制版的 `verified` 只覆盖该定制版。
- 只收录可公开的适配方法和验证边界。内部仓库地址、私有源码和业务数据不得写入。

## 3. 目录布局

```text
models/
├── index.md
└── <model-slug>/
    ├── index.md
    └── <version-slug>/
        ├── index.md
        ├── metadata.json
        └── <hardware-target-slug>/
            ├── index.md
            ├── training/
            │   ├── index.md
            │   ├── cpu-side/
            │   │   ├── index.md
            │   │   └── <experience-slug>.md
            │   └── npu-side/
            │       ├── index.md
            │       └── <experience-slug>.md
            └── inference/
                ├── index.md
                ├── cpu-side/
                │   ├── index.md
                │   └── <experience-slug>.md
                └── npu-side/
                    ├── index.md
                    └── <experience-slug>.md
```

- **唯一的内容文档类型是 `Experience`**，直接放叶子目录。没有 `Profile`、`Case Study`、`Host Advice` 文档类型。
- **没有 `assets/`、`case-studies/` 或长迁移报告。** 图片、时间线、项目背景、流程方法不进入 AI 知识库；留在仓库外的原始归档。
- 模型、版本与硬件目标用小型 `metadata.json` 表达，不另写版本或硬件档案。
- 硬件目标目录名使用小写 ASCII，表达可复现的平台/加速器。
- 一个版本可以有多个硬件目标目录，各目标经验不能混写。
- 一个跨侧问题只设一个**主侧**；其他侧的影响用文字或经验链接说明。
- 上图展示生成后的 OKF 目录。**普通投稿只提交经验正文，不提交各级 `index.md`。** 新模型、版本或硬件目标还需版本元数据。CI 在临时副本生成并校验索引，合入 main 后自动刷新。收录历史通过 git 查询。
- `main` 是投稿源，保留既有索引中的目录说明。AI 使用 `okf` 分支的 `models/index.md` 作为入口，在同一快照下读取正文与元数据。

## 4. 四个叶子

| 叶子 | 主要判断对象 | 典型问题 |
|---|---|---|
| `training/cpu-side` | 训练进程的宿主机/控制与数据供给 | DataLoader、NFS 与数据路径、启动入口、框架参数、HCCL 控制面与拓扑选择 |
| `training/npu-side` | 训练中的设备执行与数值 | 自定义算子/autograd、dtype、HCCL 数据面、HBM、损失与训练数值 |
| `inference/cpu-side` | 推理/评估的数据与口径 | 权重和样本清单、GT 版本、预处理/后处理、评估指标与统计口径 |
| `inference/npu-side` | 推理/评估中的设备执行 | 推理算子路径、dtype/allocator、分布式评估集合通信、数值与性能偏差 |

判断顺序：先确认是否模型基线差异 → 是否依赖硬件目标 → 训练还是推理/评估 → 直接执行点或主要根因在宿主机控制/数据/启动路径还是设备执行/算子/通信数据面。错误栈最先出现在哪侧不等于根因在哪侧。

## 5. 唯一固定模板：Experience

### 5.1 frontmatter（字段固定，全部必填）

```yaml
---
type: Experience
kind: <fix|optimization>
id: <model>/<version>/<target>/<stage>/<side>/<experience-slug>
title: <可检索的标题：对象 + 现象或根因>
summary: <一句话：在什么条件下发生什么，如何解决>
model: <model-slug>
version: <version-slug>
target: <hardware-target-slug>
stage: <training|inference>
side: <cpu-side|npu-side>
category: <launcher|data|collective|operator|dtype|numerics|evaluation|performance|environment>
status: <draft|reproduced|verified|deprecated>
tags: [<tag>, <tag>]
stack_npu: <硬件/数量/拓扑，或 unknown>
stack_os: <OS/架构或 unknown>
stack_python: <版本或 unknown>
stack_cann: <版本或 unknown>
stack_driver: <版本或 unknown>
stack_torch: <版本或 unknown>
stack_torch_npu: <版本或 unknown>
stack_framework: <相关框架/扩展与版本，或 unknown>
updated: YYYY-MM-DD
---
```

字段约束：

- `id` 必须等于概念相对 `models/` 的路径去掉 `.md`；`model`、`version`、`target`、`stage`、`side` 必须与目录一致。
- `kind` 固定词表：`fix`（适配中实际遇到的错误、兼容性或环境问题及修复/规避）或 `optimization`（有基线、实测和正确性回归的优化点）。两者是硬性收录范围，不是风格选项；调优经验常用 `category: performance`，`category` 与 `kind` 正交。
- `category` 固定词表：`launcher`（启动/参数）、`data`（数据/存储/IO）、`collective`（集合通信/网络）、`operator`（算子/autograd）、`dtype`（dtype 提升/转换）、`numerics`（数值/精度/尺度）、`evaluation`（评测口径）、`performance`（吞吐/延迟/显存/启动优化）、`environment`（依赖/运行时环境）。
- `status`：`draft` 线索未完成；`reproduced` 现象可重复；`verified` 有实测修复/规避与验证；`deprecated` 不再推荐。`verified` 不等于所有环境保证，也不自动等于本仓库独立复跑。
- `tags` 为非空字符串列表；`updated` 为 `YYYY-MM-DD`。
- 八个平铺键 `stack_npu`、`stack_os`、`stack_python`、`stack_cann`、`stack_driver`、`stack_torch`、`stack_torch_npu`、`stack_framework` 必须全部存在（使用平铺标量以兼容 OKF 的 YAML 子集）。归档没有记录的项写 `unknown`，不能省略或猜测；多组件版本可写在同一字符串。
- 不设 `severity`、`domain`、`description`、`timestamp` 等冗余键；主题检索由 `category`、`tags`、`title`、`summary` 和路径完成。

### 5.2 正文（五个固定二级标题，顺序固定）

```markdown
## Context

## Analysis

## Change

## Verification

## Limits
```

- **Context**：场景、适用条件、工作负载与目标。对 `fix` 可写触发条件、出现阶段、可直接搜索的报错关键字（无报错时说明观察到的异常）；对 `optimization` 写清要优化的指标/工作负载，不强行编造“故障”。只留关键日志。
- **Analysis**：`fix` 写机制、dtype/调用链、直接证据、已排除假设；`optimization` 写瓶颈定位、profiling/对照证据和优化依据。始终区分事实与推断。
- **Change**：`fix` 写通过验证的最小修复或规避，`optimization` 写实际优化改动；包含准确命令、配置或代码骨架及取舍，多个替代方案可简短对比。
- **Verification**：对照条件、样本/规模/口径、具体结果、证据级别（原始贡献者实测/独立复跑/尚未验证）。调优必须同时写正确性回归与同口径性能前后对比，不能只报更快或更省。
- **Limits**：已验证范围、未验证版本/硬件/模式、失效条件、风险或回滚；可链接同目标的其他经验。
- 正文不得出现其他 `##` 标题；代码块内的 `#` 注释不算标题。没有内容的项写“未验证/未记录”，不要删掉固定标题。
- 一条经验只讲一个根因或一个修复/优化决策；出现两个独立问题时拆成两条，用相对链接互相引用。
- **经验正文禁止任何隐藏超链接**（详见 8.7）：不写 Markdown 内联/引用式链接、图片、HTML 链接或 `autolink`。内部交叉引用只写反引号包裹的相对文件路径；外部来源如需保留，只写完整、原始、可见的纯文本 URL。
- 建议单条不超过约 150 行；长背景、长日志、完整时间线、图片和原始数据放仓库外。命令与数值必须能在原文证据中找到，不能编造。

## 6. metadata.json

每个版本目录一份，已有目录新增经验无需修改。示例目录为 `models/demo/v1/`。

```json
{
  "schema_version": 2,
  "model": {"slug": "demo", "name": "Demo"},
  "version": {"slug": "v1"},
  "targets": {
    "atlas-900-a3-ascend-910c": {
      "display": "Atlas 900 A3 SuperPoD / Ascend 910C"
    }
  }
}
```

`model.slug` 和 `version.slug` 与对应目录名一致，`targets` 列出硬件目录。

## 7. 质量与演进

1. 发布前检查：目录字段一致、模板固定、metadata 版本信息有效、所有相对链接可达、OKF 索引一致、不含凭据/私有信息。
2. `verified` 需要 `Verification` 中的实测依据；只做静态分析或引用他人结论要标明，不升格为已验证。
3. 新增版本或硬件目标时建立对应目录。
4. 整版迁移通过单独结构 PR，更新正文引用和旧路径对照。运行 `python scripts/sync_indexes.py` 同步索引，合并后刷新发布快照。
5. 过时内容不静默删除：保留文件，`status: deprecated`，在 `Limits` 写替代版本或不再推荐原因。
6. 原始图片、完整迁移报告、工作日志属于仓库外证据；如果其中独有的事实重要，应提炼为符合本模板的文字与验证数字，而不是把长文搬进 `models/`。

## 8. 禁止公开的信息（红线）

以下内容**不得进入公开仓库的任何文件、示例、测试数据、提交信息或 PR 描述**。自动检查只能拦截其中一部分，投稿者与评审人必须逐项人工确认。

### 8.1 凭据与秘密

- 密码、口令、PIN、验证码、API key、access token、cookie、session、OAuth secret、webhook secret、签名 URL、带用户名/密码或 token 的连接串。
- 私钥、证书、SSH key、`.env`、凭据配置文件、云账号访问密钥、许可证激活码。
- 已撤销或已过期的凭据同样禁止；不要用“看起来是假”的 token 格式绕过检查。

### 8.2 个人身份信息与隐私

- 人名、真实姓名、昵称、工号、邮箱、手机号、即时通讯账号、住址、身份证件号、头像、签名及其他可识别个人的信息。
- 真实日志、截图或提交中的用户名、终端提示符、个人目录（如 `/home/<name>`）、邮箱、机器归属人、设备序列号/MAC/资产编号。
- 他人隐私或未经同意的聊天记录、会议信息、工单内容、内部联系人列表。

### 8.3 依赖与代码仓库识别信息

- 私有或内部依赖的仓库名、Git URL/SSH remote、包名、内部模块名、分支/tag/commit、私有 fork、submodule 地址、内部制品库或镜像仓库、内部依赖版本锁定文件。
- 私有代码目录结构、内部 commit 信息、内部代码审查链接、私有 issue/PR、内部 CI 任务名、构建机、签名配置、代码所有者或客户定制分支。
- 带凭据的仓库 URL、maven/nexus/artifactory 等内部坐标、私有 pip/conda/npm 源、内网镜像 tar 名、模型 checkpoint 的内部存储路径。
- 对公开依赖只保留**复现所必需的公开包名与最小版本信息**；不写私有镜像、带签名的下载链接、贡献者私人信息或未获授权的代码/补丁。若一个依赖名本身会暴露内部项目，改用“内部自研 CUDA 扩展”这类脱敏描述，并说明无法公开复现的部分。

### 8.4 内部基础设施与组织信息

- 真实主机名、内网域名、内网 IPv4/IPv6、网卡/交换机/机架/集群/租户/Kubernetes namespace 名称、内部服务地址和未公开端口。
- 真实路径中的组织名、共享盘名、工单号、Jira/内部 Wiki/知识库链接、内部文档标题、内部实验编号、镜像与容器名。
- 客户名称、厂商/团队内部代号、项目代号、未公开产品路线图、合同、报价、营收、产能等商业信息。

### 8.5 受限数据、模型与内容

- 未获授权公开的模型权重、checkpoint、训练代码、数据集、样本图像、标注、GT 清单、tokenizer、日志、性能数据或评测结果。
- 受 NDA、出口管制、内部保密制度或第三方许可证限制的内容；有版权或许可证的材料不得整段复制，只能按许可证给出必要引用。
- 真实密钥、账号或隐藏配置的截图；即使裁剪/打码也可能残留在图片元数据、其他窗口或原始附件中，图片默认不入库。
- 未修复漏洞的可利用细节、攻击脚本或会直接破坏生产系统的命令。

### 8.6 安全写法

- 用明确的占位符和与实际环境无关的示例，例如 `<HOST_MOUNT_POINT>`、`<CONTAINER_NAME>`、`<NFS_SERVER>:<NFS_EXPORT>`、`<BUSINESS_NET_IF>`；不要填真实值。
- 硬件型号、公开软件名与版本（如 Ascend 910C、CANN 8.5.0、torch_npu 2.6.0）属于可公开的复现环境，可以保留；前提是版本本身不在受限名单内。
- 不确定是否敏感时**先删除或替换并询问维护者**；不能以“已经脱敏”代替逐项核对。误提交后发现泄露，应先撤销/轮换凭据并限制可见性，再清理历史，不能只删除最新文件。

### 8.7 经验正文禁止隐藏超链接

所有 `Experience` 正文禁止任何渲染后隐藏真实目标的超链接。包括：

- Markdown 内联链接 `[显示文字](目标)`、自动链接 `<https://...>`、引用式链接 `[文字][id]` 及链接定义 `[id]: 目标`；
- Markdown 图片 `![描述](目标)`，以及任何通过 `src`/`href`/`action`/`data` 等属性加载目标的原始 HTML 标签（`<a>`、`<img>`、`<iframe>`、`<object>`、`<embed>`、`<form>`、`<link>`、`<meta>`、`<script>`、`<svg>` 等）；
- `javascript:`、`data:`、文件路径伪装、短链/重定向站、使用 Unicode 混淆或欺骗性显示文字的任何链接；
- 在代码块或行内代码中伪装成示例但被渲染为可点击链接的写法。

允许的安全写法：

- **内部交叉引用只写反引号中的相对路径**，例如 `` `../npu-side/hccl-float64-allreduce.md` ``；不要写成 `[文字](../...)`。路径由工具/人工核对存在性。
- **外部来源只写完整、原始、可见的纯文本 URL**（如 `https://example.org/path`），并明确其用途；不得使用短链、重定向、追踪参数或隐藏锚文本。外部链接不能作为本库经验的必需前置操作，不能要求读者下载/执行未知内容；涉及证据的核心结论必须在本条正文中自足。
- 固定的自动生成 `index.md` 导航不属于手写 `Experience` 正文，不受本条限制。

自动检查：`python scripts/validate_repo.py` 会拒绝任何 Experience 正文中的 Markdown 链接/图片、引用式链接定义、自动链接和原始 HTML 链接标签；代码片段中的示例不会被当作实际链接。格式检查之外，评审人仍需人工确认纯文本 URL 安全、直接、与主题相关。
