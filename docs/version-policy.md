# 版本、工具链与兼容性策略

本文档说明《现代 Rust 开发手册（凌霄版）》（当前开发版本 `0.1.0-dev`）如何区分并管理 **Rust Edition**、**MSRV（`rust-version`）**、**固定开发工具链**、**Cargo Resolver**、**锁文件**及 **标准库 / 平台 / Feature 边界**。所有技术表述均按依据性质注明来源，不将单一工具版本的现状包装为永久语言承诺。

---

## 1. 当前项目版本基线

| 维度 | 当前基线值 | 权威来源文件 | 说明 |
| --- | --- | --- | --- |
| 手册开发版本 | `0.1.0-dev` | [`现代 Rust 开发手册（凌霄版）.md`](../%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md) | 规范正文开发版本，尚未进入稳定发布 |
| 基础样板 Rust Edition | `2024` | [`Cargo.toml`](../Cargo.toml) (`[workspace.package]`) | 由 Rust 1.85.0 正式稳定 |
| 基础样板目标 MSRV | `1.85.0`（清单声明 `rust-version = "1.85"`） | [`Cargo.toml`](../Cargo.toml) (`[workspace.package]`) | 最低支持编译器版本，必须由真实 `1.85.0` 工具链实测 |
| 固定开发工具链 | `1.100.1` | [`rust-toolchain.toml`](../rust-toolchain.toml) | 用于日常格式化、Clippy、精确诊断与完整校验 |
| Cargo Resolver | `3` | [`Cargo.toml`](../Cargo.toml) (`[workspace]`) | 启用 MSRV 感知依赖解析策略 |
| 示例 crate 版本 | `0.1.0`（`publish = false`） | [`examples/retry-config/Cargo.toml`](../examples/retry-config/Cargo.toml) · [`examples/label-catalog/Cargo.toml`](../examples/label-catalog/Cargo.toml) · [`examples/quota-ledger/Cargo.toml`](../examples/quota-ledger/Cargo.toml) · [`examples/state-gate/Cargo.toml`](../examples/state-gate/Cargo.toml) | 根纯标准库样板内部版本，与手册版本号解耦 |
| 隔离生态工作区 | `0.1.0`（`publish = false`、`MSRV 1.85.0`） | [`ecosystem/Cargo.toml`](../ecosystem/Cargo.toml) · [`ecosystem/Cargo.lock`](../ecosystem/Cargo.lock) | 隔离验证 `tokio 1.54.2`（`async-lifecycle`）与 `serde 1.0.230` / `serde_json 1.0.157`（`serde-contract`），不污染根纯标准库基线 |

> 当前研究与设计基准日期为 `2026-12-15`。截至该日期，Rust 官方发布通道状态经核对为：Stable `1.100.1`（发布于 `2026-11-27`）、Beta `1.101.0-beta.6`、Nightly `1.102.0-nightly`。

---

## 2. Edition 与编译器版本的区别

依据：`OFFICIAL`（[The Rust Edition Guide](https://doc.rust-lang.org/edition-guide/)、[Rust 1.85.0 发布说明](https://blog.rust-lang.org/2025/02/20/Rust-1.85.0/)）。

- **Edition（版次，如 `2018`、`2021`、`2024`）** 是 crate 级显式选择（opt-in）的语言演进机制，用于引入可能改变既有语法解析、保留关键字、prelude 或临时值作用域规则的变更，同时保证不同 Edition 的 crate 可以在同一个依赖图中无缝互操作。
- **编译器版本（如 `1.85.0`、`1.88.0`、`1.100.1`）** 按六周节奏发布，持续引入新的向后兼容语言特性、标准库 API、编译器优化、错误诊断改进和 Clippy / rustfmt 变更。
- **核心区别**：
  1. 声明 `edition = "2024"` 要求编译器版本至少达到稳定该 Edition 的 `1.85.0`，但**并不意味着**代码可以使用 `1.85.0` 之后才稳定的特性；
  2. 反过来，升级编译器到 `1.100.1` 也不会自动把旧 crate 切换到 Edition 2024，旧 Edition crate 依然按其声明的 Edition 语义编译；
  3. 某些新语言特性既依赖特定编译器版本，也依赖特定 Edition（见第 7 节案例）。

---

## 3. `rust-version`（MSRV）与固定开发工具链的区别

依据：`OFFICIAL`（[Cargo `rust-version` 字段说明](https://doc.rust-lang.org/cargo/reference/rust-version.html)、[rustup overrides 文档](https://rust-lang.github.io/rustup/overrides.html)）、`INDUSTRY`（Microsoft `M-MSRV`）。

- **`rust-version`（MSRV）** 声明的是**兼容下界**：承诺该 crate（及其对外支持的构建路径）可以在不低于该版本的稳定编译器上编译并通过验证。Cargo 会检查当前编译器是否低于 `rust-version`，但**高版本编译器（如 `1.100.1`）不会阻止你意外写出只在高版本才可用的语法或标准库 API**。
- **固定开发工具链（`rust-toolchain.toml` 中的 `1.100.1`）** 固定的是**日常开发与静态检查环境**：不同开发者的全局 `stable` 通道可能随更新时间而指向不同版本；通过 `rust-toolchain.toml` 固定版本，可确保团队与 CI 使用一致的 `rustfmt`、Clippy lint 集合与 `rustc` JSON 诊断格式，避免格式化抖动或诊断漂移。同时，最低支持版本（MSRV）与开发工具链独立维护并分别真实验证，开发工具链升级须经过兼容性评审。
- **因此两者必须成对验证**：
  - 用固定开发工具链 `1.100.1` 执行格式化、Clippy、精确诊断、全量测试与文档检查；
  - 用真实 MSRV 工具链 `1.85.0` 执行 `check`、单元测试、集成测试和文档测试。
  - **禁止**用高版本开发工具链的编译通过代替 MSRV 实测，也**禁止**依赖泛化的 `+stable` 别名代替显式版本号。

---

## 4. Stable、Beta 与 Nightly 的关系

依据：`OFFICIAL`（[Rust 发布说明归档](https://blog.rust-lang.org/releases/)、[rustdoc 不稳定特性文档](https://doc.rust-lang.org/rustdoc/unstable-features.html)）。

- **Stable**：面向生产与长期工程基线的稳定通道，受 Rust 稳定性承诺保护（除极少数已声明的 soundness 修复与明确边界情况外保持向后兼容）。本手册的所有正式条款与基础样板均以固定 Stable 版本为准。
- **Beta**：下一个 Stable 版本的发布候选分支，用于提前暴露回归问题，不作为本项目开发或生产基线。
- **Nightly**：包含实验性语言特性、不稳定标准库 API、不稳定 `rustfmt` 选项与不稳定 `rustdoc` 标志。**当前基线不引入 Nightly 工具链**，也不得在 `rustfmt.toml` 或稳定样板中启用 Nightly 专属配置。凡引用不稳定特性或 RFC 草案时，必须显式标注 `UNSTABLE` 或 `RFC`，不得写成已稳定能力。

---

## 5. Cargo Resolver 3 与依赖 MSRV 的关系

依据：`OFFICIAL`（[Cargo Dependency Resolver 文档](https://doc.rust-lang.org/cargo/reference/resolver.html)）。

- Cargo `resolver = "3"` 自 Rust `1.84.0` 引入，在 `edition = "2024"` 的包中作为默认解析器；对于虚拟 Workspace（根 `Cargo.toml` 无 `[package]`），必须在 `[workspace]` 下显式声明 `resolver = "3"`。
- `resolver = "3"` 将 `incompatible-rust-versions` 的默认策略从 `"allow"` 切换为 `"fallback"`，启用 **MSRV 感知（MSRV-aware）依赖解析**：
  1. 解析候选依赖版本时，Cargo 优先选择 `rust-version` 与当前包声明的 `rust-version`（若未声明则回退到当前工具链版本）兼容的版本；
  2. 当所有兼容候选都无法满足版本约束时，`"fallback"` 策略会回退到更高 `rust-version` 的版本，而不是静默保证一定能在 MSRV 编译。
- **重要边界**：即使启用了 `resolver = "3"`，若某依赖未声明 `rust-version` 或触发回退，仍可能破坏 MSRV 构建。因此 `resolver = "3"` 是降低依赖 MSRV 漂移的重要机制，但**不能替代真实 `1.85.0` 工具链的 CI 验证**。

---

## 6. `Cargo.lock` 与版本范围的关系

依据：`OFFICIAL`（[Cargo Workspaces 文档](https://doc.rust-lang.org/cargo/reference/workspaces.html)、[Cargo SemVer 兼容性文档](https://doc.rust-lang.org/cargo/reference/semver.html)）。

- `Cargo.toml` 中的依赖声明表示允许的 SemVer 兼容范围，而根 `Cargo.lock` 锁定整个 Workspace 实际解析出的精确依赖图（当前基础样板仅使用 Rust 标准库，无第三方 crate 依赖，但仍由 Cargo 正常生成并保留 `Cargo.lock` 以锁定本 Workspace 的包解析状态）。
- 本仓库包含可执行二进制程序（`examples/retry-config`）与独立生态验证工作区（`ecosystem/`），因此分别提交并维护根 `Cargo.lock` 与 `ecosystem/Cargo.lock`，并在校验与 CI 命令中统一使用 `--locked` 防止隐式改写依赖解析图（注意：`Cargo.lock` 与 `--locked` 锁定的是**依赖解析版本图**，本身并不自动保证跨机器、跨操作系统或跨路径的字节级完全一致二进制产物）。
- 对于未来面向外部发布的纯库项目（`LIB` 场景），应同时评估下游使用者不会读取库自带 `Cargo.lock` 的事实：库的兼容性承诺取决于 `Cargo.toml` 版本约束与真实最低依赖组合，而非仅凭一份锁定文件。

---

## 7. 为什么 `edition = "2024"` + `rust-version = "1.85"` 不能直接使用高版本特性

以下两个经官方发布说明核实的例子，具体说明为何“处于 Edition 2024 且能在开发工具链 `1.100.1` 编译”不代表满足 `MSRV 1.85.0`：

### 案例一：`let chains`（Rust `1.88.0` 稳定，且要求 Edition `2024`）

- **官方依据（`OFFICIAL`）**：[Rust 1.88.0 发布说明（2025-06-26）](https://blog.rust-lang.org/2025/06/26/Rust-1.88.0/)。
- **技术事实**：`if let` / `while let` 条件中通过 `&&` 链接多个模式绑定与布尔表达式的 `let chains` 语法于 **Rust `1.88.0`** 正式稳定，且官方明确限定仅在 **Edition 2024** 中可用（因其依赖 Edition 2024 对 `if let` 临时值析构作用域的语义调整）。
- **对本项目的约束**：虽然本项目已声明 `edition = "2024"`，且开发工具链 `1.100.1` 支持 `let chains`，但基础样板 MSRV 为 **`1.85.0`**（早于 `1.88.0`）。在基础样板或其最低版本支持路径中使用 `let chains` 将导致 `rustc 1.85.0` 编译失败，因此**当前基础样板禁止使用 `let chains`**。

### 案例二：`str::trim_prefix`（Rust `1.100.0` 稳定）

- **官方依据（`OFFICIAL` / `STD`）**：[Rust 发布说明归档](https://blog.rust-lang.org/releases/)、[Rust 1.100.1 `str` 固定版本标准库文档](https://doc.rust-lang.org/1.100.1/std/primitive.str.html) 与 [Rust 1.85.0 `str` 固定版本标准库文档](https://doc.rust-lang.org/1.85.0/std/primitive.str.html)：
  - `str::trim_start_matches`（Rust **`1.30.0`** 稳定）：重复移除字符串开头所有匹配前缀，返回剩余 `&str`；
  - `str::strip_prefix`（Rust **`1.45.0`** 稳定）：仅移除一次匹配前缀并返回 `Option<&str>`（前缀不匹配时返回 `None`）；
  - `str::trim_prefix`（Rust **`1.100.0`** 稳定）：匹配时移除一次前缀，不匹配时返回原字符串切片 `&str`。
- **对本项目的约束**：开发工具链 `1.100.1` 可以直接编译 `str::trim_prefix`，但该方法在 `1.85.0` 中并不存在。因此基础样板必须仅使用 `1.85.0` 及以前已稳定的标准库方法（例如 `retry-config` 使用 Rust `1.30.0` 稳定的 `str::trim_start_matches('0')` 剥离全部前导零），并通过真实 `1.85.0` 工具链验证。

---

## 8. Feature、目标平台与标准库 API 稳定化版本

- **Feature 边界**：启用不同 Cargo Features 可能改变编译代码路径、传递依赖及其最低编译器要求；条款或样板涉及非默认 Feature 时，必须明确声明所需 Feature 并在对应组合下实测。
- **目标平台边界**：涉及操作系统原生接口（例如命令行 `OsStr` / `OsString` 的非 UTF-8 构造测试）时，须区分 `windows`（UTF-16 宽字符序列，可能含孤立代理项）与 `unix`（任意字节序列），并通过 `#[cfg(...)]` 与跨平台 CI 验证。
- **官方文档版本口径**：`doc.rust-lang.org/std/` 与 `clippy.rust-lang.org/stable/` 等默认 URL 指向随时间前进的 `latest` 稳定版，不能把这类可变页面描述为永久对应某个固定版本。凡涉及具体稳定化版本、lint 行为或编译器差异的条款，应结合发布说明、源码或固定版本实测记录。

---

## 9. 升级策略与变更评审

### 9.1 固定开发工具链升级（如 `1.100.1` -> 未来 Stable）

1. 在隔离分支更新 `rust-toolchain.toml` 与相关文档中的固定工具链版本；
2. 全量运行 `python -B scripts/verify.py`，核对 `rustfmt` 格式变化、Clippy 新增/调整的 lint 诊断以及 `fixtures/` 结构化 JSON 诊断是否仍精确匹配；
3. 更新 `CHANGELOG.md` 与本策略文档中的核验日期和版本号；
4. 不得通过关闭既有 `deny` 规则或放宽诊断匹配条件来回避工具链升级暴露的真实问题。

升级工具链时，在根工作区和生态工作区分别核对 `required_cases.py` 登记的测试名与 rustdoc 项目名，并验证 `runner.py` 的横幅、源路径、围栏行号和汇总识别。保留跳过、删除、错误包与错误模式的拒绝回归。详见[验证矩阵](./verification.md)。

### 9.2 提高 MSRV（如 `1.85.0` -> 更高版本）的影响与评审要求

依据：`INDUSTRY`（Microsoft `M-MSRV`）、`LINGXIAO`。

- 提高 MSRV 属于影响下游兼容边界的重要决策，应保守推进。
- 提议提高 MSRV 必须同时满足：
  1. 说明无法在当前 MSRV 下合理替代的具体语言、标准库或依赖动因；
  2. 同步评估手册版本基线声明、所有受影响条款、根 `Cargo.toml`、`docs/version-policy.md`、`README.md` 与 `.github/workflows/verify.yml`；
  3. 使用新的目标 MSRV 真实工具链执行全套构建、单元、集成与文档测试，并在变更日志中显式记录。
- **禁止**在未获维护者评审同意的情况下，为了迁就单条语法糖或高版本 API 擅自抬高 `rust-version`。
