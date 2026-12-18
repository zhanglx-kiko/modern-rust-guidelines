---
title: IDE 接入指南（RustRover 与 VS Code）
description: 使用 RustRover 与 VS Code + rust-analyzer 接入固定工具链、rustfmt、Clippy、测试与隔离夹具。
---

# IDE 接入指南（RustRover 与 VS Code + `rust-analyzer`）

> **边界声明**：本项目**不开发**自研 IntelliJ IDEA / RustRover 插件、自研 VS Code 扩展或自研 Clippy 编译器插件。本文整理标准 IDE 与工具链的推荐接入步骤；桌面 GUI 交互未在无头 CI 中自动点击实测，最终门禁一律以命令行 `cargo` 与 `python -B scripts/verify.py` 为准。

## 1. RustRover 接入要点

1. 打开包含根 `Cargo.toml` 与 `rust-toolchain.toml` 的项目根目录，在 **Settings -> Rust -> Toolchain** 确认识别到固定工具链 `1.100.1`。
2. 在 **Settings -> Rust -> External Linters** 启用 **Clippy**，参数对齐 `--workspace --all-targets --locked -- -D warnings`，确保 `[workspace.lints.clippy]` 实时标红。
3. 在 **Settings -> Rust -> Rustfmt** 启用 **Use rustfmt instead of the built-in formatter**，遵循根目录 `rustfmt.toml`。
4. **不要**将故意违规夹具 `fixtures/*/Cargo.toml` 附加到主 Workspace；需要浏览生态专题时，可按需显式 Attach `ecosystem/Cargo.toml`。

## 2. VS Code + `rust-analyzer` 接入要点

1. 安装官方 `rust-lang.rust-analyzer` 扩展。
2. 复用 [`configs/vscode/settings.json`](https://github.com/zhanglx-kiko/modern-rust-guidelines/blob/main/configs/vscode/settings.json) 中的检查与保存格式化配置（零个人机器路径）。
3. 保持默认加载根 `Cargo.toml`，避免把 `fixtures/` 加入 `rust-analyzer.linkedProjects`。

## 3. 常见排障

- **IDE 未报红 `unwrap()` 但 CLI 报错**：检查成员是否声明 `[lints] workspace = true`，并确认检查器命令为 `clippy` 而非 `check`。
- **保存后与 `cargo fmt --check` 冲突**：确认 IDE 调用与 `rust-toolchain.toml` 一致的工具链版本。
- **MSRV 差异**：编辑器按 `1.100.1` 补全的高版本标准库 API 可能不兼容 `1.85.0`，务必以 `python -B scripts/verify.py --msrv` 为准。

完整原文见仓库 [`docs/ide-integration.md`](https://github.com/zhanglx-kiko/modern-rust-guidelines/blob/main/docs/ide-integration.md)。
