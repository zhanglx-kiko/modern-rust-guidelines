# Clippy 配置边界与分层治理说明

《现代 Rust 开发手册（凌霄版）》（`v0.1.0-dev`）不额外放置无实质内容的空 `clippy.toml` 占位文件，而是严格区分三层 Clippy 控制机制的真实职责：

## 1. 三层机制的职责分工

| 配置位置 | 负责什么 | 不负责什么 |
| --- | --- | --- |
| `Cargo.toml`（`[workspace.lints.clippy]` + 成员 `[lints] workspace = true`） | **声明 lint 严重级别**（`allow` / `warn` / `deny` / `forbid`），例如 `unwrap_used = "deny"`、`expect_used = "deny"` | 不定义复杂度上限、MSRV 覆盖阈值或禁用方法清单 |
| `clippy.toml`（按需在项目根目录添加） | **配置 lint 的行为参数与阈值**，例如 `msrv = "1.85.0"`、`too-many-arguments-threshold = 7`、`disallowed-methods = [...]` | **不能**用来启用或提升 lint 级别 |
| CI 命令行（`cargo clippy --workspace --all-targets --locked -- -D warnings`） | 将全部生效的 `warn` 提升为构建失败门禁，防止新告警堆积 | **不应**用来暗中硬塞 `-D clippy::unwrap_used` 掩盖缺失的 `Cargo.toml` 配置 |

## 2. 按场景差异化建议

- **应用程序（`APP`）与基础设施（`INFRA`）**：
  - 必配 `unwrap_used = "deny"`、`expect_used = "deny"` 与 crate 根 `#![forbid(unsafe_code)]`（确需 FFI/底层模块时改为受控隔离模块）；
  - 结合 `clippy.toml` 可按需使用 `disallowed-methods` 禁止生产路径误用高危 API（如异步服务中禁止 `std::thread::sleep`）。
- **公共库（`LIB`）**：
  - 在基线之上按需评估 `missing_docs`、`missing_errors_doc`、`missing_panics_doc` 等公开文档检查；
  - 始终保持 `rust-version` 与 `clippy.toml` 中的 MSRV 策略一致，避免 Clippy 建议超出 MSRV 的新语法/API。
- **测试代码（`TEST` / `tests/` / `#[cfg(test)]`）**：
  - 优先使用 `assert!`、`assert_eq!`、`let Ok(val) = ... else { panic!(...) };` 或返回 `Result<(), Box<dyn Error>>` 清晰表达测试失败原因，而不是在测试文件顶部一刀切放开 `#![allow(clippy::all)]`；
  - 若第三方测试宏或极少量夹具确需豁免，限定在最小测试函数粒度并注明 `reason`。

## 3. 明确禁止的做法

- 禁止整组开启 `restriction = "deny"`（包含互斥和过度苛刻的 lint）；
- 禁止添加全仓 `#[allow(warnings)]` 或 `#[allow(clippy::all)]`；
- 禁止忘记在 Workspace 成员中写 `[lints] workspace = true` 却误以为根配置已生效。

参考规则：[`RS-CARGO-002`](../../现代%20Rust%20开发手册（凌霄版）.md#rs-cargo-002通过-workspacelints-与成员继承统一静态检查基线按场景务实选择-clippy-分组与有据局部例外)、[`RS-ERR-002`](../../现代%20Rust%20开发手册（凌霄版）.md#rs-err-002可恢复错误处理路径不得依赖-unwrap-或-expect-触发-panic)。
