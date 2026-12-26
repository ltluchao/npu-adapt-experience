# 贡献指南

本仓库面向 AI 检索：请提交**原子、短小、可复验、可公开**的经验，而不是长篇报告。先读 [TAXONOMY.md](TAXONOMY.md) 与 [提交规范](docs/COMMIT_CONVENTIONS.md)。

**先核对模型准入条件。** 模型必须开源且有公开版本号。请在 PR 中提供模型仓库、适用的开源许可证和版本发布页，说明实际验证的模型版本。仅公开论文、提供 API 或开放下载但没有开源许可的模型不收录。定制模型还须公开派生实现和版本，不能以开源上游替代私有模型。

**只允许提交两类内容：**

- `kind: fix`：真实 NPU 适配过程中实际遇到的问题，以及已验证的修复或规避；
- `kind: optimization`：已运行适配链路上的优化点，带基线、同口径前后实测和正确性回归。

通用教程、论文笔记、新闻、泛泛最佳实践、假设出来的问题、没有实测的优化点子等**禁止提交 PR**。不确定是否在范围内，先发 issue/discussion 说明具体问题或实测依据并等待维护者确认；详见 [TAXONOMY.md 的硬性收录范围](TAXONOMY.md#0-收录范围硬性准入)。

## 新增或修改经验

1. 按 `模型 → 版本 → 硬件目标 → 训练/推理 → CPU 侧/NPU 侧` 定位；目录命名与版本来源按 [TAXONOMY.md](TAXONOMY.md)。
2. 复制 [TAXONOMY.md](TAXONOMY.md#5-唯一固定模板experience) 的固定模板，填全 frontmatter 与 `Context`、`Analysis`、`Change`、`Verification`、`Limits` 五个标题；不增加其他二级标题，未知环境写 `unknown`。
3. 把经验正文放到对应叶子目录。先按 [模型来源规范](TAXONOMY.md#6-metadatajson) 核对版本目录下的 `metadata.json`。通过准入的版本新增普通经验无需重复填写。缺少许可或版本依据时先补证，不得填写占位值。
4. **已有合规版本只提交经验正文，不提交任何一级 `index.md`。** 新增模型、版本或硬件目标时还须提交相应的 `metadata.json`。索引在正文合入 main 后由 GitHub Actions 统一刷新。
5. 在仓库根目录预检。命令在临时副本生成索引、验证完整知识库并运行测试，不修改工作区。

   ```bash
   python scripts/check_submission.py --tests
   python scripts/check_commit_message.py --kind commit --range origin/main..HEAD
   ```

## 多人投稿与合并冲突

- **新模型或新版本**先提交版本 `metadata.json` 和首篇有验证的经验。等它合入后再从最新 main 创建其余投稿，避免重复建立同一版本。
- **同一目录多人投稿**时，每人使用独立的经验文件名。同一批相关经验可以放在一个 PR，每篇只记录一个根因或修复决策，逐篇说明证据和限制。
- **旧分支带有索引改动**时，从最新 main 建立干净分支，仅复制本次正文及必要的元数据。不要把旧索引一并复制。正文或 metadata 存在分歧时仍需人工核对。
- CI 拒绝将自动索引与其他文件混在同一个 PR。维护者单独修正索引时，所有链接必须与生成结果一致。
- **合并后无需再提索引 PR。** GitHub Actions 从最新 main 生成、验证并发布到 [okf 分支](https://github.com/npu-adapt/npu-adapt-experience/tree/okf/models)。请不要从 okf 创建投稿分支。若发布延迟，请查看 [Publish OKF](https://github.com/npu-adapt/npu-adapt-experience/actions/workflows/refresh-indexes.yml)。

## 内容底线

- **一条经验一个根因或修复决策**；建议不超过约 150 行。长日志、时间线、图片、背景放仓库外。
- `kind` 只能取 `fix` 或 `optimization`。`Context` 写场景、条件、失败或调优目标/基线；`Analysis` 区分事实与推断，写根因或性能瓶颈依据；`Change` 给修复或优化代码/命令；`Verification` 写对照、规模、统计口径、证据级别；`Limits` 写未验证版本、硬件、模式与失效条件。格式校验通过不等于范围合格，维护者仍需按准入规则复核。
- 数字必须有基线/口径，不编造；`verified` 需要实测依据，不代表独立复跑或适用于所有环境。
- **禁止在经验正文里添加隐藏超链接**：不写 `[显示文字](目标)`、`![图片](目标)`、引用式链接、原始 HTML 链接/图片/iframe 或 `autolink`。内部引用只用反引号包住相对路径（如 `` `../npu-side/xxx.md` ``）；外部来源只能用完整、原始、可见的纯文本 URL，禁止短链/重定向和欺骗性锚文本。自动校验会拒绝 Markdown 链接/图片及 HTML 链接标签。
- 脱敏：投稿前逐项对照 [TAXONOMY.md 的禁止公开信息红线](TAXONOMY.md#8-禁止公开的信息红线)，尤其注意凭据、人名/个人隐私、私有仓库与依赖识别信息、内网拓扑、客户/项目代号和受限模型/数据/日志；不确定就先删除或问维护者。发现误公开先限制可见性、撤销并轮换凭据，再清理历史。

## 提交与评审

- 不直接推送 `main`；每个提交和 PR 标题都符合 `<type>(<scope>): <subject>`，细节见 [docs/COMMIT_CONVENTIONS.md](docs/COMMIT_CONVENTIONS.md)。
- **PR 必须关联真实 issue**：在描述中写 `Closes #N`、`Fixes #N`、`Resolves #N` 或 `Refs #N`；没有合适的 issue 时先创建一个（PR 编号不能当作 issue），自动检查会拒绝缺失、无效或不存在于当前仓库的关联。
- 一个 PR 聚焦一件事；描述写影响范围、证据/验证、已知限制与公开边界检查。
- 合并要求见 [docs/MERGE_POLICY.md](docs/MERGE_POLICY.md)：非作者批准、必需检查、对话解决、线性历史、Squash only、自动合并关闭。
- 参与讨论与评审请保持尊重、对事不对人；不得骚扰、歧视或泄露他人隐私。
- 提交贡献即表示同意以 [Apache License 2.0](LICENSE) 发布，并确认有权贡献；AI 辅助整理须人工核对事实与授权，不能把生成内容伪装成实验证据。
