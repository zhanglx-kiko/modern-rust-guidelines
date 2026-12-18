---
title: 项目内 Agent Skill
description: 项目内分发的 modern-rust-guidelines Agent Skill 结构、渐进加载参考切片与使用说明。
---

# 项目内 Agent Skill（`skills/modern-rust-guidelines/`）

本仓库随代码库一同维护项目级 Agent Skill，帮助支持 Agent Skills 规范的编程助手按需渐进加载全部现代 Rust 开发规则。

## 目录结构

```text
skills/modern-rust-guidelines/
├── SKILL.md                      # 精简工作流入口（前置探测、冲突裁决、高危红线与验证纪律）
└── references/                   # 由 scripts/generate.py 从中文主手册单源派生的 9 份切片
    ├── 00-rule-index.md          # 全量规则速查总表
    ├── 01-core-coding.md         # 第一篇 基础编码规约（第 1–4 章）
    ├── 02-types-traits-errors.md # 第二篇 类型与抽象设计（第 5–7 章）
    ├── 03-memory-resources.md    # 第三篇 内存与资源管理（第 8–9 章）
    ├── 04-concurrency-async.md   # 第四篇 并发与异步（第 10–12 章）
    ├── 05-unsafe-ffi-macros.md   # 第五篇 底层与跨语言工程（第 13–15 章）
    ├── 06-api-cargo-governance.md# 第六篇 API 与工程治理（第 16–17 章）
    ├── 07-enterprise-testing.md  # 第七篇 企业工程实践（第 18–21 章）
    └── 08-ai-collaboration.md    # 第八篇 AI 智能体协同编码（第 22 章）
```

## 使用方式与诚实边界

- 本仓库**不会**擅自向用户全局目录安装 Skill；用户可按需将 `skills/modern-rust-guidelines/` 复制到目标业务仓库或个人技能目录。
- 所有 `references/*.md` 均受 `python -B scripts/generate.py --check` 零漂移保护，无漏编 ID、无幽灵 ID、无个人机器路径。
- AI 依据 Skill 审阅代码**不能替代** `rustc`、Clippy、双工具链运行期测试、Miri 或人工安全评审。

查看源文件：[GitHub `skills/modern-rust-guidelines/`](https://github.com/zhanglx-kiko/modern-rust-guidelines/tree/main/skills/modern-rust-guidelines)。
