# Project-Local Agent Skill（`skills/`）

本目录随《现代 Rust 开发手册（凌霄版）》（`v0.1.0-dev`）仓库分发项目内 **Agent Skill**：[`modern-rust-guidelines/`](./modern-rust-guidelines/SKILL.md)。

## 结构说明

- [`modern-rust-guidelines/SKILL.md`](./modern-rust-guidelines/SKILL.md)：精简工作流入口，定义前置探测、冲突裁决、渐进加载与高危反模式拦截。
- [`modern-rust-guidelines/references/`](./modern-rust-guidelines/references/00-rule-index.md)：由 `python -B scripts/generate.py` 从根中文手册单源派生的 总索引 `00-rule-index.md` 和按篇分组的参考切片，严禁手工单独编辑。

## 如何在你的下游环境中使用

本仓库默认**不向用户全局目录自动安装 Skill**。如需在 Codex、Claude Code 或其他支持 Agent Skills 规范的工具中使用，请将 `skills/modern-rust-guidelines` 整体复制到目标工作区或个人技能目录（路径依具体工具约定）：

```bash
# 示例：复制到下游 Rust 仓库的项目级技能目录（按实际宿主约定调整目标路径）
cp -r path/to/modern-rust-guidelines/skills/modern-rust-guidelines <target-repo>/.agents/skills/modern-rust-guidelines
```

只须复制 `modern-rust-guidelines/` 这个目录。先从 `references/00-rule-index.md` 按永久 ID 定位到具体规则。切片中的原规范仓库路径、样板和验证命令只说明证据出处。下游检查须取自目标工程的清单、工具链和 CI。

## 维护与零漂移校验

- 修改中文主手册后，运行 `python -B scripts/generate.py` 刷新全部 `references/*.md`。
- 在 CI 与本地校验中，运行 `python -B scripts/generate.py --check`（或 `python -B scripts/verify.py --generated`）确保正式规则无漏编、无幽灵 ID、无元数据漂移。
