---
title: 可复用工程配置模板
description: Cargo Workspace lints、成员继承、独立单 crate、rustfmt、Clippy 分层边界与 VS Code 配置模板。
---

# 可复用工程配置模板（`configs/`）

《现代 Rust 开发手册（凌霄版）》（`v0.1.0-dev`）提供一套不依赖任何自研插件的标准工具配置模板，`python -B scripts/verify.py --configs` 静态检查 VS Code 设置，在独立临时工程中实测 Cargo、rustfmt 和 Clippy（证明合规代码通过、违规 `.unwrap()` / `.expect()` 经由配置文件真实拒绝）。

## 模板清单

| 仓库路径 | 适用场景 | 核心配置 |
| --- | --- | --- |
| `configs/cargo/workspace-lints.toml` | 多包 Workspace 根 `Cargo.toml` | `resolver = "3"`、Edition 2024、`rust-version = "1.85"`、`unwrap_used = "deny"`、`expect_used = "deny"` |
| `configs/cargo/member-inherit.toml` | Workspace 子成员 `Cargo.toml` | `.workspace = true` 与必需的 `[lints] workspace = true` |
| `configs/cargo/standalone-crate.toml` | 单 crate 独立工程 | 单包直接声明 Edition 2024、MSRV 与核心 Clippy lint |
| `configs/rustfmt/rustfmt.toml` | 稳定版 Rust 版式配置 | `edition = "2024"`、`style_edition = "2024"`、`newline_style = "Unix"`（零 Nightly 选项） |
| `configs/clippy/README.md` | Clippy 分层治理说明 | 区分 `Cargo.toml`（lint 级别）、`clippy.toml`（行为阈值）与 `-- -D warnings` |
| `configs/vscode/settings.json` | VS Code + `rust-analyzer` | 保存自动 `rustfmt` 与 `clippy --locked -- -D warnings` 检查 |

## 核心纪律

1. **禁止整组启用 `clippy::restriction`**：只按风险逐条精选（如 `unwrap_used`、`expect_used`）。
2. **禁止成员漏写 `[lints] workspace = true`**：也不要在 CI 命令行硬塞 `-D clippy::unwrap_used` 掩盖缺失的配置文件。
3. **禁止在稳定版 `rustfmt.toml` 中开启 `unstable_features = true`**。

查看仓库源文件：[GitHub `configs/` 目录](https://github.com/zhanglx-kiko/modern-rust-guidelines/tree/main/configs)。
相关条款：[RS-FMT-002](/guide/chapter-01#rs-fmt-002)、[RS-ERR-002](/guide/chapter-07#rs-err-002)、[RS-CARGO-001](/guide/chapter-17#rs-cargo-001)、[RS-CARGO-002](/guide/chapter-17#rs-cargo-002)。
