---
title: 快速开始与本地验证
description: 安装固定 Rust 工具链、运行统一验证入口并将配置、AI 指引与 Agent Skill 引入下游 Rust 项目。
---

# 快速开始与本地验证

本指南帮助你在本地复验《现代 Rust 开发手册（凌霄版）》（`v0.1.0-dev`），并将配套配置、AI 指引与 Agent Skill 落地到自己的 Rust 工程。

## 1. 环境准备

1. 通过 `rustup` 安装固定开发工具链 `1.100.1` 与 MSRV 工具链 `1.85.0`：
   ```bash
   rustup toolchain install 1.100.1 --profile minimal --component rustfmt --component clippy
   rustup toolchain install 1.85.0 --profile minimal
   ```
2. 准备 Python `3.11+`（基础校验与派生脚本仅依赖 Python 标准库，无需安装第三方 pip 包或 Node.js）。
3. 仅当需要构建或预览本在线文档站时，准备 Node.js `20+` 与 `npm`。

## 2. 一键运行仓库验证（串行执行）

在仓库根目录执行（请避免并行运行共享 Cargo `target/` 的命令）：

```bash
# 校验全部单源派生文件零漂移（只读，不修改文件）
python -B scripts/generate.py --check

# 导出 正式规则结构化字典
python -B scripts/verify.py --list-rules
python -B scripts/verify.py --list-rules --json

# 运行核心全量校验（规则、派生同步、配置模板、根 Workspace、精确诊断、Python 自测、MSRV 1.85.0）
python -B scripts/verify.py

# 运行隔离生态工作区双工具链校验（Tokio 1.54.2 + Serde 1.0.230）
python -B scripts/verify.py --ecosystem

# 构建并验证 VitePress 文档站（全部站内链接与规则锚点 + 本地搜索索引）
npm --prefix site ci
python -B scripts/verify.py --site
# 本机已有匹配的 Playwright Chromium 时
npm --prefix site run docs:browser
```

## 3. 在下游 Rust 项目中采用

- **工程配置模板**：前往 [工程配置模板](/configs) 复用 `workspace-lints.toml`、`member-inherit.toml`、`standalone-crate.toml`、`rustfmt.toml` 与 VS Code 配置。
- **IDE 接入**：前往 [IDE 接入指南](/ide) 配置 RustRover 或 VS Code + `rust-analyzer`。
- **AI 协同编码**：前往 [下游 AI 指引](/ai) 与 [Agent Skill](/skill) 引入项目级 `AGENTS.md` 与按篇加载的参考切片。
- **全书阅读**：从 [手册总览与凡例](/guide/overview) 或 [附录：规则门禁映射](/guide/appendix) 开始检索。
