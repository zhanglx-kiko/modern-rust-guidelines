# 变更日志（Changelog）

本文件仅记录《现代 Rust 开发手册（凌霄版）》真实发生的开发变更。当前项目处于开发阶段（`0.1.0-dev`），尚未发布任何稳定版本。

## [Unreleased] - 0.1.0-dev

### Windows 诊断验证

- 修复 Cargo 返回 8.3 短路径时对正确编译产物和主诊断位置的误判。为深目录沙箱缩短构建输出路径，避免 MSVC 链接六步语义探针时触发 `LNK1104`。
- 保留多阶段夹具的首个非零退出码，防止探针成功覆盖 Clippy 的失败。补充长短路径、同名文件、异常清理和退出码回归测试。

### P4-R1 + P5（首次提交前整改）

- Tokio 监督者在满载时继续响应取消。有限批次等待队列容量，显式关闭汇总所有已接受任务，区分排队取消、业务失败、任务 panic 和监督者异常。
- 规则按实际证据登记，双工具链按名称核对必需测试。新增永久编号保护、英文来源复核、统计派生和生成文件归属检查。
- 修正共享切片安全前提、Serde 代码和示例来源。Skill 索引可独立定位。站点新增生产 HTML 链接、双语搜索、语言切换及 Chromium 回归。

以下记录中的数量为对应阶段的历史快照。当前统计见 [README](./README.md)。

### Added

- 建立仓库基础治理、开源许可与工程配置：[`LICENSE`](./LICENSE)（Apache License 2.0）、[`AGENTS.md`](./AGENTS.md)、[`README.md`](./README.md)、[`CONTRIBUTING.md`](./CONTRIBUTING.md)、[`docs/version-policy.md`](./docs/version-policy.md)、[`.gitattributes`](./.gitattributes)、[`.gitignore`](./.gitignore)、[`Cargo.toml`](./Cargo.toml)（集中声明 `license = "Apache-2.0"`）、[`Cargo.lock`](./Cargo.lock)、[`rust-toolchain.toml`](./rust-toolchain.toml)、[`rustfmt.toml`](./rustfmt.toml)。
- 建立中文权威手册 [`现代 Rust 开发手册（凌霄版）.md`](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md)（`0.1.0-dev`），定义凡例、约束等级、适用场景、依据分类、冲突裁决、AI 前置执行协议，以及首批五条正式规则（`RS-OWN-001`、`RS-ERR-001`、`RS-ERR-002`、`RS-API-001`、`RS-AGT-001`），明确采用现有 RustRover / VS Code（`rust-analyzer`）/ Clippy / `rustfmt` 生态而非自研插件。
- 实现纯标准库合规工程样板 [`examples/retry-config/`](./examples/retry-config/)（`0.1.0`，`publish = false`，`license.workspace = true`，`#![forbid(unsafe_code)]`），覆盖库逻辑、非 Unicode 安全的命令行入口、单元测试、契约与 CLI 子进程集成测试及 rustdoc 文档测试。
- 建立 [`fixtures/`](./fixtures/) 独立正反例夹具（全部显式继承 `edition`/`rust-version`/`license`/`lints`），覆盖所有权借用正例、移动后使用（`E0382`）、错误处理传播正例、`clippy::unwrap_used`、`clippy::expect_used` 以及绕过静态检查的语义违规反例（`bad_default_fallback`）。
- 实现基于 Python 3.11+ 标准库的全仓一致性、Apache-2.0 许可全文 SHA-256 完整性、目标身份与 `build-finished` 事件顺序诊断、全夹具 lint 继承、六步有序语义契约、结构化手册元数据与验证命令能力映射、统一 CLI 参数校验（拒绝重复与冲突参数）、必需 Rust 集成测试目标（`contract` / `cli`）在双工具链上的真实执行保障（子进程隔离规范化 Cargo 终端输出，不受外部颜色/静默/详细环境变量误导）、区分父方法整体跳过与部分 `subTest` 跳过的可靠自测运行器（`--self-tests`）及 MSRV 校验器 [`scripts/verify.py`](./scripts/verify.py) 与回归测试 [`scripts/tests/`](./scripts/tests/)。
- 编写 GitHub Actions 验证工作流 [`.github/workflows/verify.yml`](./.github/workflows/verify.yml)（Linux 与 Windows 开发任务显式安装 `1.100.1` 与 `1.85.0` 并在验证步骤设置 `RUSTUP_AUTO_INSTALL=0`，另保留独立的 Rust `1.85.0` MSRV 任务）。
- 完成所有权、借用、生命周期与克隆语义专题建设（P2-A）：完善 `RS-OWN-001`（细化 `Copy`/`Move`/`Clone` 语义边界与 `C-CALLER-CONTROL` 引用），新增 `RS-OWN-002`【推荐】、`RS-OWN-003`【强制】、`RS-OWN-004`【推荐】与 `RS-OWN-005`【推荐】（全仓共 9 条正式规则），同步第五部分自动化门禁映射表与第六部分权威参考资料。
- 新增纯标准库合规业务样板 [`examples/label-catalog/`](./examples/label-catalog/)（`0.1.0`，`publish = false`，`license.workspace = true`，`#![forbid(unsafe_code)]`）并纳入根 Workspace，覆盖所有权转移、查询键与返回视图生命周期解耦、先读后改、原样字符串契约、独立 `String` 快照隔离与 `Rc`/派生 `Clone` 共享句柄运行期对照测试（含单元测试、`ownership` 集成测试与 rustdoc 文档测试）。
- 在 [`fixtures/ownership/`](./fixtures/ownership/) 下新增 6 组独立正反例夹具（全仓共 12 组），精确核验 `E0502`、`E0515`、`E0597` 编译诊断（零非预期错误、精确 target 身份与 primary span 行号）及其对应的合规对照样例（含过度绑定签名自身可编译的场景 A 与解耦后的场景 C）。
- 适配多成员 Workspace 与细粒度验证能力映射：`scripts/verify.py` 独立解析 Workspace 成员（`--workspace` 与 `--msrv` 不再依赖 `--rules` 先行），将 `label-catalog::ownership` 纳入双工具链必需集成测试目标，细化每条新增规则的诊断与包级测试能力校验（拒绝跨包误归属、缺夹具与 `--no-run` 顶替），并扩展 `scripts/tests/` 回归测试覆盖。
- 完成数值表示、转换与溢出策略专题建设（P2-B）：在中文手册中新增第五章与两条正式规则 `RS-NUM-001`【推荐】与 `RS-NUM-002`【强制】（全仓共 11 条正式规则），涵盖整数类型与 `usize`/固定宽度边界、`From`/`TryFrom` 与 `as` 截断/按位重解释语义、`M-STRONG-TYPES` 企业实践参考、`checked_*`/`saturating_*`/`wrapping_*`/`overflowing_*` 领域分工以及除零与 `iN::MIN / -1` 边界，并同步第五部分门禁映射与第六部分权威参考资料。
- 新增纯标准库合规业务样板 [`examples/quota-ledger/`](./examples/quota-ledger/)（`0.1.0`，`publish = false`，`license.workspace = true`，`#![forbid(unsafe_code)]`）并纳入根 Workspace，提供 `ByteCount`、`QuotaError`、`QuotaLedger` 与 `try_byte_count_to_usize`，配套单元测试、`numeric-conversion` 与 `numeric-overflow` 两个独立集成测试目标及 rustdoc 文档测试。
- 扩展验证器能力映射与双构建模式测试保障：将 `quota-ledger::numeric-conversion`（`rust_numeric_conversion_debug_tests` / `rust_numeric_conversion_release_tests`）与 `quota-ledger::numeric-overflow`（`rust_numeric_overflow_debug_tests` / `rust_numeric_overflow_release_tests`）严格按构建模式拆分并纳入 `1.100.1` 与 `1.85.0` 双工具链的默认 debug/test 及 `--release` 必需集成测试执行校验，单次 `--release` 命令不可兼得默认 debug 能力。
- 完成 P2-B 审核定向整改：在手册 `RS-NUM-002` 中严格区分有效 `overflow-checks` 语言条件、`debug-assertions` 与 `overflow-checks` 的独立覆写机制、其他构建中实现可 panic 或静默回绕的语言边界、Cargo Profile 默认配置与固定工具链实测观察，独立阐述 `<<`/`>>` 移位计数边界（区分移位计数掩码与算术结果补码回绕，不把编译器 panic 文案写成语言保证），逐项核实并更新标准库各方法稳定版本说明（明确 Rust `1.90.0` `u{n}::*_sub_signed` 与 `1.91.0` `strict_*` 不得进入 `MSRV 1.85.0` 路径），将 `overflowing_*` 通用布尔结果术语统一修正为“溢出标志”；在 `quota-ledger::numeric-overflow` 中以有效 `overflow-checks` 状态驱动移位 panic 验证并在 `test_workspace_runner.py` 补齐 `debug-assertions=true, overflow-checks=false` 与 `debug-assertions=false, overflow-checks=true` 双工具链独立覆写回归；在 `test_manual_and_repo.py` 补齐 `RS-NUM-001` 与 `RS-NUM-002` 的 debug-only / release-only 双向负向解析自测。
- 完成 P3 全书规范体系初稿与基础验证体系升级（仍为 `0.1.0-dev`，尚未发布稳定版本）：
  - 完成三项审核问题定向修复：`P3-FIX-01` 统一 runner 调度矩阵（`scheduled_required_rust_test_runs`）与 `--workspace` 静态能力矩阵，消除 `--list-rules --json` 中非 release 目标的虚假 `*_release` 能力；`P3-FIX-02` 使用真实 `ByteCount`/`QuotaError`/`QuotaLedger` 重写 `RS-NUM-002` 算术溢出反例并在 `examples/quota-ledger/tests/numeric-overflow.rs` 中完成私有可编译运行对照；`P3-FIX-03` 修正 `RS-NUM-002` 中编译期 `arithmetic_overflow` lint 与运行期动态移位、`panic` 线程展开边界与全进程中止以及显式 `wrapping_add` 在开启溢出检查时永不 panic 的技术表述。
  - 完成根中文手册 [`现代 Rust 开发手册（凌霄版）.md`](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md) 八篇二十二章完整中文初稿（共计 95 条永久编号正式规则：强制 53 条、推荐 34 条、参考 8 条；保留原有全部 11 条基线规则 ID、等级与最低自动化能力；新增覆盖命名格式、浮点/端序、UTF-8/切片/集合/迭代器、代数类型/模式匹配、Trait/泛型、错误层次、智能指针/RAII/内存布局、并发与异步运行时/取消/超时/重试/背压、Unsafe/FFI/宏、公共 API/SemVer/Cargo Features/依赖、Web/Serde/数据库、可观测性、性能分析、测试质量门禁与第 22 章 12 条 AI 协同编码专项规约，附全书可点击目录、六列可执行附录映射表与权威参考对照）。
  - 升级单源规则解析器与字典导出（`scripts/verify_lib/manual.py`、`scripts/verify.py`）：诚实支持六类验证方式（`编译诊断`、`静态检查`、`运行期测试`、`文档测试`、`性能基准` [未接入拒绝]、`人工评审` [强校验 `检查对象：`、`判定条件：`、`提交证据：`]），禁止纯人工规则伪造自动化命令或基线规则降级，拒绝未接入工具（`miri`/`nextest`/`criterion`/`bench`/`+nightly`），并在 `--list-rules --json` 输出重叠统计提示与篇章定位字段；补齐 `scripts/tests/` 全套回归测试。
  - 扩展纯标准库代表性工程验证：新增第四套 Workspace 合规样板 [`examples/state-gate/`](./examples/state-gate/)（有界许可门控、RAII 异常展开回收、显式可失败 `release`/`close`、`PoisonError` 显式映射与基于 `Barrier` 的零 `sleep` 多线程并发测试）；在 `examples/label-catalog/` 补充 MSRV `1.85.0` 安全的 `safe_utf8_prefix`、`iter()` 及 `text-and-collections` 集成测试；在 `examples/quota-ledger/` 补充浮点特殊值/`total_cmp` 与 `P3-FIX-02` 可编译算术反例对照测试；均纳入 `1.100.1` 与 `1.85.0` 双工具链验证。
  - 新增 [`docs/project-architecture.md`](./docs/project-architecture.md) 明确中文单源到英文速查、下游 AI 指引、Agent Skill 与在线文档站的派生架构及目录职责，并同步更新 `README.md`、`CONTRIBUTING.md`、`AGENTS.md` 与 `docs/version-policy.md`。
- 完成 P3-R1 全书集中技术整改与 P4 完整工程配套建设（仍为 `0.1.0-dev`，尚未发布稳定版本）：
  - **并发与技术精度整改（P3-R1-01 ~ P3-R1-07）**：将 `examples/state-gate` 的 `completed` 计数合并入单把 `Mutex<GateState>` 彻底消除关闭/释放竞态，移除生产公开的 `with_lock_for_test` 钩子并将锁中毒测试收口至私有单元测试，补充 3 组零 `sleep` `Barrier` 并发关闭/释放回归测试；恢复永久规则 `RS-API-001`【参考】原始职责（按调用方需求选择错误表达方式，真实引用 `RetryConfigError`），保留 `#[non_exhaustive]` 讨论在 `RS-TYPE-004`；重构 `RS-FFI-003` 安全作用域 `with_c_bytes` 示例及 Unsafe/FFI 精度表述；核实稳定版 `rustdoc` `compile_fail,E0382` 不校验精确错误码的实测边界（`RS-TEST-002`）；使用 `f64::from_bits` 构造正负静默 NaN；修正全书非 Rust 工程实证标签（`【工程实证】`）、`RS-OBS-001` 404 链接、CLI 退出码（`0`/`2`/`64`）、`bad_default_fallback`（`unwrap_or_default()` 覆盖为 `Ok(0)`）描述，清除全书未测量性能百分比与倍速表述并明确 `black_box` 为 best-effort。
  - **单源确定性派生体系与严格能力治理（P3-R1-04 / P4-A）**：升级 `scripts/verify_lib/manual.py` 实现包作用域 doctest/unit 能力（`rust_doctests:<pkg>` / `ecosystem_doctests:<pkg>`）、附录能力集合精确相等校验、占位符与虚假自动化/Miri/基准声明拦截；新增统一确定性派生脚本 [`scripts/generate.py`](./scripts/generate.py)（支持只读 `--check`），单源生成并校验 37 份产物零漂移（手册附录映射表、`site/en/rule-reference.md`、`ai/AGENTS.md` 速查表、`skills/modern-rust-guidelines/references/` 9 份切片与 `site/guide/` 22 独立章节）。
  - **隔离生态验证工作区（P4-G）**：新增 [`ecosystem/`](./ecosystem/README.md) 独立工作区（兼容 `MSRV 1.85.0`），交付 [`ecosystem/async-lifecycle/`](./ecosystem/async-lifecycle/)（Tokio `1.54.2`）与 [`ecosystem/serde-contract/`](./ecosystem/serde-contract/)（Serde `1.0.230` / `serde_json 1.0.157`，复用 `retry-config`），接入 `python -B scripts/verify.py --ecosystem` 双工具链验证。
  - **可复用配置模板、IDE 指南、英文入口、下游 AI 指引、Agent Skill 与双语在线文档站（P4-B ~ P4-F / P4-H）**：新增 [`configs/`](./configs/README.md) 及独立消费工程实测（`--configs`）、[`docs/ide-integration.md`](./docs/ide-integration.md)、[`docs/verification.md`](./docs/verification.md)、[`README_EN.md`](./README_EN.md)、[`docs/i18n/rules-en.json`](./docs/i18n/rules-en.json)、[`ai/AGENTS.md`](./ai/AGENTS.md)、项目内 [`skills/modern-rust-guidelines/`](./skills/modern-rust-guidelines/SKILL.md) 及基于 VitePress 的双语文档站 [`site/`](./site/)（含定制 Rust/中英文 MiniSearch 分词器与构建后 95 条锚点及 13 组搜索查询自动验证 `--site`）；同步扩展 `.github/workflows/verify.yml`（全量采用 `@v7` Actions）与 `scripts/tests/` 全套负向/漂移回归测试。
