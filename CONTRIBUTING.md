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
4. 在仓库根目录运行 `python scripts/sync_indexes.py`，提交正文及命令列出的索引改动。脚本按文件名排序，保留目录说明。无需改动日志或测试统计数。
5. 本地运行：

   ```bash
   python scripts/sync_indexes.py --check
   python scripts/validate_repo.py
   python -m unittest discover -s tests -v
   python scripts/check_commit_message.py --kind commit --range origin/main..HEAD
   ```

## 多人投稿与合并冲突

- **新模型或新版本**先提交一份 PR，包含版本 `metadata.json`、首篇有验证的经验和自动生成的索引。先把正文放到真实硬件目录下的训练或推理叶子目录，脚本会补齐同一目标下的各级索引。等它合入后，其他贡献从最新 main 开始。
- **已有目录**只需编写经验正文并运行上述命令。同模型、版本和硬件目标的一批相关经验可以放在一个 PR，仍须每篇只记录一个根因或修复决策，并逐篇说明证据和限制。
- **更新分支时遇到冲突**先人工核对正文和元数据。若剩余冲突只涉及索引里的自动链接列表，运行 `python scripts/sync_indexes.py --resolve` 从当前文件重建。检查 `git diff`，确认两边的经验都已收录，再逐个暂存已核对的索引并重新运行校验。脚本不会暂存、提交或推送。手写说明发生冲突时先人工合并说明。
- `--check` 只报告需要更新的索引，不写文件。CI 会通过单元测试检查目录和正文的对应关系。索引仍随正文合入 main，AI 可以直接读取。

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
