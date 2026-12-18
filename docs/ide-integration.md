# IDE 接入指南（RustRover 与 VS Code + `rust-analyzer`）

- **适用手册版本**：`0.1.0-dev`
- **推荐工程基线**：`Edition 2024` / `MSRV 1.85.0` / 固定开发工具链 `1.100.1` / `Cargo Resolver 3`

> **范围与诚实声明**：
> 1. 本项目**不开发**自研 IntelliJ IDEA / RustRover 插件、自研 VS Code 扩展或自研 Clippy 编译器插件；所有静态检查与格式化规则均来自标准 `Cargo.toml`、`rustfmt.toml`、`rust-toolchain.toml` 与官方生态工具。
> 2. 本文档为基于工具链配置与标准能力整理的接入指南；**桌面 GUI 界面中的鼠标交互步骤未纳入无头 CLI 自动化实机验收**，所有最终门禁一律以命令行 `cargo` 与 `python -B scripts/verify.py` 为准。

---

## 1. 通用前置条件（不限 IDE）

1. 通过 `rustup` 安装仓库 [`rust-toolchain.toml`](../rust-toolchain.toml) 指定的固定开发工具链（本仓库为 `1.100.1`，附带 `rustfmt` 与 `clippy` 组件）。如需本地验证 MSRV，同时安装 `1.85.0`：
   ```bash
   rustup toolchain install 1.100.1 --profile minimal --component rustfmt --component clippy
   rustup toolchain install 1.85.0 --profile minimal
   ```
2. 确认终端在仓库根目录执行 `rustc -Vv` 时，由 `rust-toolchain.toml` 自动生效到 `1.100.1`（避免被目录级 `rustup override` 劫持）。
3. 记住 IDE 的职责是**即时反馈**，而唯一最终判定依据是命令行（与 CI 对齐）：
   - `cargo +1.100.1 fmt --all -- --check`
   - `cargo +1.100.1 clippy --workspace --all-targets --locked -- -D warnings`
   - `cargo +1.100.1 test --workspace --all-targets --locked`
   - `cargo +1.100.1 test --workspace --doc --locked`

---

## 2. RustRover 接入配置

### 2.1 打开工程与识别工具链

1. 使用 RustRover 直接打开仓库根目录（包含根虚拟 Workspace [`Cargo.toml`](../Cargo.toml) 与 [`rust-toolchain.toml`](../rust-toolchain.toml)）。
2. 打开 **Settings -> Rust -> Toolchain**：
   - 确认 Toolchain location 指向当前机器的 `rustup` / Cargo 工具目录，并且 RustRover 识别到了由 `rust-toolchain.toml` 锁定的 `1.100.1`（不依赖本机全局 `stable` 别名）。
   - 确认标准库来源（Standard library）由 `rustup` 管理的 `rust-src` 或对应工具链提供。

### 2.2 接入 Clippy 外部检查与 `rustfmt`

1. **External Linter（Clippy）**：
   - 打开 **Settings -> Rust -> External Linters**；
   - 选择 **Clippy**，勾选 **Run external linter on the fly**（按机器性能可选保存时触发）；
   - Additional arguments 建议与仓库门禁对齐：`--workspace --all-targets --locked -- -D warnings`（使 `[workspace.lints.clippy]` 中的 `unwrap_used = "deny"` 与 `expect_used = "deny"` 即时标红）。
2. **Rustfmt**：
   - 打开 **Settings -> Rust -> Rustfmt**；
   - 勾选 **Use rustfmt instead of the built-in formatter**，并按需勾选 **Run rustfmt on Save**；
   - 确认读取仓库根目录的 [`rustfmt.toml`](../rustfmt.toml)（`edition = "2024"`、`style_edition = "2024"`、`newline_style = "Unix"`）。

### 2.3 运行测试与文档测试

- 在 `src/lib.rs`、`tests/*.rs` 或 `///` 文档注释旁的运行图标上可直接触发单个单元测试、集成测试或 doctest。
- 涉及 `RS-NUM-001` / `RS-NUM-002` 的 `--release` 模式验证或 MSRV `1.85.0` 验证时，请在 RustRover 内置终端直接执行完整命令或 `python -B scripts/verify.py --workspace` / `--msrv`。

### 2.4 处理隔离目录（`fixtures/` 与 `ecosystem/`）

- **`fixtures/`（故意违规诊断夹具）**：故意**不**列入根 Workspace `members`，其中包含会触发 `E0382`/`E0502`/`E0515`/`E0597` 与 Clippy 拒绝的源码。**不要**在 RustRover Cargo 工具窗口手动将 `fixtures/*/Cargo.toml` 附加（Attach）到主 Workspace，以免制造大量预期报错噪音；诊断夹具统一通过 `python -B scripts/verify.py --diagnostics` 在隔离沙箱验证。
- **`ecosystem/`（独立生态专题工作区）**：拥有独立的 [`ecosystem/Cargo.toml`](../ecosystem/Cargo.toml) 与 `ecosystem/Cargo.lock`。如需在 RustRover 中浏览或调试 `async-lifecycle` / `serde-contract`，可在 Cargo 工具窗口显式 Attach `ecosystem/Cargo.toml`，或通过 `python -B scripts/verify.py --ecosystem` 运行。

---

## 3. VS Code + `rust-analyzer` 接入配置

### 3.1 推荐扩展与配置模板

1. 安装官方 `rust-lang.rust-analyzer` 扩展（以及按需安装的 `tamasfe.even-better-toml`）。
2. 将 [`configs/vscode/settings.json`](../configs/vscode/settings.json) 复制或合并到你的下游项目 `.vscode/settings.json`：
   ```json
   {
     "rust-analyzer.check.command": "clippy",
     "rust-analyzer.check.allTargets": true,
     "rust-analyzer.check.extraArgs": ["--locked", "--", "-D", "warnings"],
     "rust-analyzer.cargo.allTargets": true,
     "rust-analyzer.rustfmt.extraArgs": [],
     "[rust]": {
       "editor.defaultFormatter": "rust-lang.rust-analyzer",
       "editor.formatOnSave": true
     }
   }
   ```
3. 检查实际打开的工作区、工具链和格式化结果。模板键名参照 [rust-analyzer 配置文档](https://rust-analyzer.github.io/book/configuration.html)。`--configs` 静态核对上述设置，扩展版本、项目识别、保存时格式化和 GUI 诊断须在编辑器内另行复验。

### 3.2 多工作区与 `fixtures/` 注意事项

- 在本规范仓库中，默认保持 `rust-analyzer.linkedProjects` 未设置（自动加载根 `Cargo.toml`），绝不要把 `fixtures/*/Cargo.toml` 加入 `linkedProjects`（它们依赖运行期沙箱注入根 `[workspace.lints]`）。
- 如需同时编辑 `ecosystem/`，可在本地临时将 `linkedProjects` 设为 `["./Cargo.toml", "./ecosystem/Cargo.toml"]`（注意不要将个人机器绝对路径提交进仓库）。

---

## 4. 常见排障清单

| 现象 | 常见原因 | 解决方法 |
| --- | --- | --- |
| IDE 里 `unwrap()` 没有报红，但 CLI Clippy 报错 | 成员 `Cargo.toml` 缺少 `[lints] workspace = true`，或 IDE 仍在跑 `cargo check` 而非 `clippy` | 补齐 `[lints] workspace = true`，并确认 External Linter / `rust-analyzer.check.command` 已设为 `clippy` |
| 保存格式化后与 CI `cargo fmt --check` 冲突 | IDE 使用了不同版本的全局 `rustfmt` 或未启用 `rustfmt.toml` | 确认 `rust-toolchain.toml` 生效，且 IDE 调用同一工具链的 `rustfmt` |
| 出现 `target/` 文件锁争用或构建卡顿 | IDE 后台 `clippy` 与终端 `cargo test` 同时写同一个 `target/` | 遵循串行原则：执行大验证前暂停手动保存触发，或为 IDE 指定独立检查目标目录（勿污染仓库提交配置） |
| 编辑器提示新标准库方法可用，但 `--msrv` 失败 | IDE 按 `1.100.1` 补全了 `1.85.0` 之后才稳定的 API（如 `floor_char_boundary`） | 以 [`docs/version-policy.md`](./version-policy.md) 与 `python -B scripts/verify.py --msrv` 为准 |
