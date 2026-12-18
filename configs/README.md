# 可复用工程配置模板（`configs/`）

本目录提供面向下游现代 Rust 业务与库仓库的可直接复用配置模板，配套《现代 Rust 开发手册（凌霄版）》（`v0.1.0-dev`）使用。

> **定位声明**：本项目**不开发**自研 IntelliJ IDEA / RustRover 插件、自研 VS Code 扩展或自研 Clippy 编译器插件，而是依托标准 `cargo`、`clippy`、`rustfmt`、**RustRover** 与 **VS Code + `rust-analyzer`** 落地工程门禁。

## 目录清单与适用场景

| 文件 | 适用场景 | 核心作用 |
| --- | --- | --- |
| [`cargo/workspace-lints.toml`](./cargo/workspace-lints.toml) | 多 crate Workspace 根目录 | 统一 `resolver = "3"`、`[workspace.package]` 与 `[workspace.lints]`（`unwrap_used`/`expect_used = "deny"`） |
| [`cargo/member-inherit.toml`](./cargo/member-inherit.toml) | Workspace 子 crate | 通过 `.workspace = true` 与 `[lints] workspace = true` 真实继承根配置 |
| [`cargo/standalone-crate.toml`](./cargo/standalone-crate.toml) | 单 crate 独立工程 | 无 Workspace 时直接在单包中声明 Edition 2024、MSRV 与核心 Clippy lint |
| [`rustfmt/rustfmt.toml`](./rustfmt/rustfmt.toml) | 任意稳定版 Rust 仓库 | 显式锁定 `edition = "2024"`、`style_edition = "2024"` 与 `newline_style = "Unix"`（零 Nightly 选项） |
| [`clippy/README.md`](./clippy/README.md) | 应用 / 库 / 测试分层治理 | 说明 `Cargo.toml` lint 级别、`clippy.toml` 行为阈值与 `-- -D warnings` 的职责边界 |
| [`vscode/settings.json`](./vscode/settings.json) | VS Code + `rust-analyzer` | 将保存格式化与保存检查接入 `rustfmt` 与 `clippy`，对齐 CLI 门禁 |

## 选型原则（禁止项）

1. **禁止整组开启 `clippy::restriction`**：该分组包含彼此冲突的极端 lint，必须像本模板一样按风险逐条精选。
2. **禁止全局 `#[allow(warnings)]` 或 `#[allow(clippy::all)]`**：确需局部豁免时在最小语句粒度标注 `#[expect(..., reason = "...")]` 或带 `reason` 的 `#[allow(...)]`。
3. **禁止在稳定版 `rustfmt.toml` 中混入 Nightly 专属键**：保持固定稳定工具链（如 `rust-toolchain.toml`）与 CI 结果完全一致。
4. **验证生效**：本仓库通过 `python -B scripts/verify.py --configs` 在独立临时消费工程中实测 Cargo、rustfmt 与 Clippy 模板，证明合规代码通过、违反 `unwrap_used`/`expect_used` 的代码被真实配置文件拒绝（不靠命令行硬塞 `-D clippy::unwrap_used`）。VS Code 设置只做静态比对，未运行 IDE。

更多 IDE 接入细节请阅读 [`docs/ide-integration.md`](../docs/ide-integration.md)。
