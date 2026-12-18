# 现代 Rust 开发手册（凌霄版） / Modern Rust Guidelines

> **当前状态**：`0.1.0-dev`（全书中文初稿，开发阶段尚未发布稳定版本） · **开源许可**：[Apache License 2.0](./LICENSE)。

《现代 Rust 开发手册（凌霄版）》（Modern Rust Guidelines）是一个面向 Rust 研发团队、公共库维护者与 AI 编程助手的独立开源开发规范与可验证工程样板项目。项目以根中文手册作为唯一事实源（SSOT），将现代 Rust 工程规则、Cargo Workspace 配置、合规业务样板、精确编译/Clippy 诊断反例与结构化一致性校验器绑定为可复验闭环。

## 快速阅读入口

- **权威中文规范正文（SSOT）**：[`现代 Rust 开发手册（凌霄版）.md`](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md)
- **English Entry & Rule Reference**：[`README_EN.md`](./README_EN.md) · [`site/en/rule-reference.md`](./site/en/rule-reference.md)
- **可复用工程配置与 IDE 接入**：[`configs/README.md`](./configs/README.md) · [`docs/ide-integration.md`](./docs/ide-integration.md)
- **下游 AI 指引与项目内 Agent Skill**：[`ai/AGENTS.md`](./ai/AGENTS.md) · [`skills/README.md`](./skills/README.md)
- **隔离生态专题验证（Tokio / Serde）**：[`ecosystem/README.md`](./ecosystem/README.md)
- **验证体系、版本策略与架构文档**：[`docs/verification.md`](./docs/verification.md) · [`docs/version-policy.md`](./docs/version-policy.md) · [`docs/project-architecture.md`](./docs/project-architecture.md)
- **参与贡献与变更日志**：[`CONTRIBUTING.md`](./CONTRIBUTING.md) · [`CHANGELOG.md`](./CHANGELOG.md)

---

## 全书章节导航

点击任意篇章或章节可直接跳转到中文手册对应位置（完整逐条元数据可通过 `python -B scripts/verify.py --list-rules` 或 `--json` 查询）：

- [凡例、规则依据与冲突裁决](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#三凡例与规则体系) · [AI 前置执行协议](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#四ai-前置执行协议)
- **[第一篇 基础编码规约](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第一篇-基础编码规约)**
  - [第1章 命名、格式、模块与工程组织](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第1章-命名格式模块与工程组织) · [第2章 基础类型、数值表示与类型转换](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第2章-基础类型数值表示与类型转换) · [第3章 所有权、移动、借用与生命周期](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第3章-所有权移动借用与生命周期) · [第4章 字符串、切片、集合与迭代器](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第4章-字符串切片集合与迭代器)
- **[第二篇 类型与抽象设计](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第二篇-类型与抽象设计)**
  - [第5章 结构体、枚举与模式匹配](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第5章-结构体枚举与模式匹配) · [第6章 Trait、泛型、关联类型与抽象](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第6章-trait泛型关联类型与抽象) · [第7章 Option、Result、错误传播与 panic](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第7章-optionresult错误传播与-panic)
- **[第三篇 内存与资源管理](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第三篇-内存与资源管理)**
  - [第8章 智能指针、内部可变性与资源生命周期](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第8章-智能指针内部可变性与资源生命周期) · [第9章 内存分配、复制、克隆与成本控制](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第9章-内存分配复制克隆与成本控制)
- **[第四篇 并发与异步](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第四篇-并发与异步)**
  - [第10章 并发、Send、Sync、锁与原子操作](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第10章-并发sendsync锁与原子操作) · [第11章 Future、异步运行时与任务管理](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第11章-future异步运行时与任务管理) · [第12章 取消、超时、重试、背压与资源释放](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第12章-取消超时重试背压与资源释放)
- **[第五篇 底层与跨语言工程](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第五篇-底层与跨语言工程)**
  - [第13章 Unsafe Rust、安全抽象与不变量](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第13章-unsafe-rust安全抽象与不变量) · [第14章 FFI、ABI 与跨语言集成](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第14章-ffiabi-与跨语言集成) · [第15章 宏、过程宏与代码生成](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第15章-宏过程宏与代码生成)
- **[第六篇 API 与工程治理](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第六篇-api-与工程治理)**
  - [第16章 公共 API、库设计与兼容性](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第16章-公共-api库设计与兼容性) · [第17章 Cargo、Workspace、Features 与依赖治理](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第17章-cargoworkspacefeatures-与依赖治理)
- **[第七篇 企业工程实践](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第七篇-企业工程实践)**
  - [第18章 Web 服务、序列化与数据库工程](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第18章-web-服务序列化与数据库工程) · [第19章 日志、可观测性与故障处理](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第19章-日志可观测性与故障处理) · [第20章 性能分析与优化](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第20章-性能分析与优化) · [第21章 测试、文档测试与质量门禁](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第21章-测试文档测试与质量门禁)
- **[第八篇 AI 智能体协同编码](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第八篇-ai-智能体协同编码)**
  - [第22章 AI 智能体协同编码专项规约](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第22章-ai-智能体协同编码专项规约)
- **[附录：可执行规则字典与自动化门禁映射](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#附录可执行规则字典与自动化门禁映射)** · **[权威参考资料汇总](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#权威参考资料汇总)**

---

## 当前真实具备的能力（`0.1.0-dev`）

<!-- GENERATED:STATS:START -->
8 篇 · 22 章 · 95 条正式规则。【强制】53 条、【推荐】34 条、【参考】8 条。自动化或混合验证 36 条，纯人工评审 59 条。

按验证方式统计（可重叠）有编译诊断 `5`、静态检查 `6`、运行期测试 `28`、文档测试 `10`、性能基准 `0`、人工评审 `94`。
<!-- GENERATED:STATS:END -->

1. **多成员 Cargo 虚拟 Workspace 与可复用工程配置**：根 [`Cargo.toml`](./Cargo.toml) 集中声明 `edition = "2024"`、`rust-version = "1.85"`、`resolver = "3"`、`license = "Apache-2.0"` 与 `[workspace.lints.clippy]`（显式 `unwrap_used = "deny"`、`expect_used = "deny"`），固定开发工具链 `1.100.1` 与稳定版 [`rustfmt.toml`](./rustfmt.toml)；[`configs/`](./configs/README.md) 提供可直接复用的下游 Cargo/rustfmt/Clippy/VS Code 模板。`--configs` 在独立工程中实测 Cargo、Clippy 和 rustfmt，静态核对 VS Code 设置。
2. **四套纯标准库合规工程样板（`examples/`，零外部依赖、`#![forbid(unsafe_code)]`）**：
   - [`examples/retry-config`](./examples/retry-config/)：可复用重试配置库 + 非 Unicode 安全命令行入口（退出码 `0`/`2`/`64`），覆盖错误处理、`RetryConfigError` 枚举契约、状态原子保持与 CLI 集成测试；
   - [`examples/label-catalog`](./examples/label-catalog/)：内存标签目录与安全 UTF-8 截断库，覆盖所有权转移、生命周期解耦、独立快照与 `Rc`/`RefCell` 共享对照（`ownership` 测试），以及中文/4 字节 UTF-8 边界、`Cow`、`BTreeMap` 有序输出与三态迭代器（`text-and-collections` 测试）；
   - [`examples/quota-ledger`](./examples/quota-ledger/)：字节配额账本库，覆盖 `From`/`TryFrom` 与 `as` 截断反例、浮点 `f64::from_bits` 正负 NaN 与 `total_cmp` 边界（`numeric-conversion` 测试，含 debug 与 `--release`），以及 `checked_*`/`saturating_*`/`wrapping_*`/`overflowing_*`、除零、`i64::MIN / -1` 与有效 `overflow-checks` 移位边界（`numeric-overflow` 测试，含 debug 与 `--release`）；
   - [`examples/state-gate`](./examples/state-gate/)：多线程有界许可门控库，覆盖单 `Mutex<GateState>` 原子保护全部联动字段、RAII `Drop` 异常展开自动释放、显式可失败 `release()`/`close()`、私有单元测试锁中毒映射（不向生产暴露测试钩子）与基于 `std::sync::Barrier`（零 `sleep`）的多线程并发与关闭竞态验收（`concurrency` 测试）。
3. **独立隔离生态验证工作区（`ecosystem/`，均兼容 `MSRV 1.85.0`）**：
   - [`ecosystem/async-lifecycle`](./ecosystem/async-lifecycle/)（Tokio `1.54.2`）：验证 `drop(JoinHandle)` 仅分离而非取消、`AbortHandle::abort()` 中止、`JoinSet` 并发上限、即时提交 `QueueFull`、批处理等待背压、虚拟时间超时、排空与取消对账；
   - [`ecosystem/serde-contract`](./ecosystem/serde-contract/)（Serde `1.0.230` / `serde_json 1.0.157`）：适配 `retry-config`，验证 `deny_unknown_fields`、`#[serde(try_from)]`、兼容 API 忽略未知字段与真实三态 `PatchField<T>`（缺失 / `null` / 显式值）原子校验。
4. **独立正反例夹具与精确诊断门禁（`fixtures/`，共 12 组）**：在隔离沙箱中复用根 `[workspace.lints]`，通过 Cargo `--message-format=json` 精确校验 `E0382`、`E0502`、`E0515`、`E0597`、`clippy::unwrap_used`、`clippy::expect_used` 的错误码、目标包与 primary span 行号及其合规对照样例，并通过共享六步业务契约检出调用 `unwrap_or_default()` 覆盖为 `Ok(0)` 的语义反例（`bad_default_fallback`）。
5. **单源确定性派生体系、IDE 指南、AI 模板、Agent Skill 与双语在线文档站**：
   - [`scripts/generate.py`](./scripts/generate.py) 从中文主手册单源确定性生成并校验产物零漂移（手册附录映射表、[`site/en/rule-reference.md`](./site/en/rule-reference.md)、[`ai/AGENTS.md`](./ai/AGENTS.md) 速查索引、[`skills/modern-rust-guidelines/references/`](./skills/modern-rust-guidelines/references/00-rule-index.md) 主题切片与 `site/guide/` 独立章节）；
   - [`site/`](./site/) 基于 VitePress 构建中英双语文档站，配备定制 Rust/中英文 MiniSearch 分词器，通过 `--site` 检查 HTML 内部链接、规则锚点与搜索索引，通过 `docs:browser` 在生产构建中验证搜索和语言切换。

---

## 环境与工具链准备

| 组件 | 要求 | 用途 |
| --- | --- | --- |
| `rustup` | 可管理多版本稳定工具链 | 显式按固定版本号调用，不依赖漂移的 `+stable` 别名 |
| Rust `1.100.1` | 含 `rustfmt`、`clippy` 组件（由 [`rust-toolchain.toml`](./rust-toolchain.toml) 声明） | 日常格式化、Clippy、测试、文档测试与结构化诊断校验 |
| Rust `1.85.0` | 最小安装配置即可 | 真实 MSRV（`rust-version = "1.85"`）兼容性实测 |
| Python | `3.11` 或更高版本（仅标准库，无需安装第三方包） | 运行 `scripts/verify.py`、`--list-rules --json` 与 `scripts/tests` |

从零安装所需工具链（不改动全局默认工具链）：

```bash
rustup toolchain install 1.100.1 --profile minimal --component rustfmt --component clippy --no-self-update
rustup toolchain install 1.85.0 --profile minimal --no-self-update
```

> 切勿用 `cargo +stable` 替代显式 `+1.100.1` 或 `+1.85.0`。完整版本边界详见 [`docs/version-policy.md`](./docs/version-policy.md)。

---

## 快速运行与验证四套工程样板

以下全部命令均从仓库根目录执行（全纯标准库，无外部数据库或网络服务依赖）：

### 1. `retry-config`（命令行与错误处理契约）

```bash
# 合法输入（退出码 0，stdout: retries=5 / retries=0）
cargo +1.100.1 run --locked -p retry-config -- 5
cargo +1.100.1 run --locked -p retry-config -- 0

# 非法输入（退出码 2，stderr 输出 InvalidFormat，stdout 为空，无 panic）
cargo +1.100.1 run --locked -p retry-config -- abc

# 缺参调用（退出码 64，stderr 输出 usage 说明）
cargo +1.100.1 run --locked -p retry-config
```

### 2. `label-catalog`（所有权、UTF-8 与集合/迭代器）

```bash
cargo +1.100.1 test --locked -p label-catalog --test ownership
cargo +1.100.1 test --locked -p label-catalog --test text-and-collections
cargo +1.100.1 test --locked -p label-catalog --doc
```

### 3. `quota-ledger`（数值转换、浮点与双模式整数溢出）

```bash
cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion
cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow
cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion
cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-overflow
```

### 4. `state-gate`（RAII 显式关闭、锁中毒与多线程并发上限）

```bash
cargo +1.100.1 test --locked -p state-gate --test concurrency
cargo +1.100.1 test --locked -p state-gate --doc
```

---

## 规则查询与全仓验证命令

### 规则字典查询与 JSON 导出

```bash
# 人类可读格式列出全书正式规则、所属篇章、验证方式与边界
python -B scripts/verify.py --list-rules

# 机器可读稳定 JSON 字典（供后续英文速查、Agent Skill 与文档站单源消费）
python -B scripts/verify.py --list-rules --json
```

### 一键完整验证与专项阶段

```bash
# 校验全部单源派生文件零漂移（只读）
python -B scripts/generate.py --check

# 一键运行核心全仓校验（rules + generated + configs + workspace + diagnostics + self-tests + msrv，不依赖 Node）
python -B scripts/verify.py

# 按需运行专项检查（支持按需组合阶段参数；--list-rules 不可与阶段参数混用）
python -B scripts/verify.py --rules
python -B scripts/verify.py --generated
python -B scripts/verify.py --configs
python -B scripts/verify.py --workspace
python -B scripts/verify.py --diagnostics
python -B scripts/verify.py --self-tests
python -B scripts/verify.py --msrv
python -B scripts/verify.py --ecosystem
npm --prefix site ci && python -B scripts/verify.py --site
# 需要匹配的 Chromium，安装方式见 docs/verification.md
npm --prefix site run docs:browser
```

### 直接运行双工具链 Cargo 命令

```bash
cargo +1.100.1 fmt --all -- --check
cargo +1.100.1 check --workspace --all-targets --locked
cargo +1.100.1 clippy --workspace --all-targets --locked -- -D warnings
cargo +1.100.1 test --workspace --all-targets --locked
cargo +1.100.1 test --workspace --doc --locked
cargo +1.100.1 doc --workspace --no-deps --locked

cargo +1.85.0 check --workspace --all-targets --locked
cargo +1.85.0 test --workspace --all-targets --locked
cargo +1.85.0 test --workspace --doc --locked
```

---

## 已覆盖能力、未覆盖边界与后续路线

当前（`0.1.0-dev`）已完成全书中文初稿、4 套纯标准库合规样板、2 套隔离生态验证样板（Tokio + Serde）、12 组精确诊断/语义夹具、可复用 `configs/` 模板及命令行工具消费实测、RustRover/VS Code 接入文档、英文入口与规则速查、下游 `ai/AGENTS.md`、项目内 Agent Skill 及双语 VitePress 文档站与本地搜索验证；以下内容明确属于**尚未接入、未验证或后续精修阶段**，详见 [`docs/verification.md`](./docs/verification.md) 与 [`docs/project-architecture.md`](./docs/project-architecture.md)：

- **未接入运行期门禁的生态与底层工具**：Web 框架服务、真实关系型数据库事务、原生 C FFI 链接测试、`Miri` 内存模型解释器、`Criterion` 性能基准流水线与 `cargo-nextest`（对应条款在手册中如实标注为 `人工评审` 或边界说明）；
- **跨平台验证**仍缺少 macOS、ARM64 和 32 位目标的实测。Linux 与 Windows x64 的结果可按提交查看 [GitHub Actions](https://github.com/zhanglx-kiko/modern-rust-guidelines/actions/workflows/verify.yml)。
- **桌面 GUI IDE 实机交互**：RustRover 与 VS Code 图形界面交互属于文档指南，未做无头 GUI 自动化实测；
- **规则集中精修与正式发布**：独立审核验收、逐章精修与正式版本（`1.0.0`）发布授权。

> **明确不开发的范围**：本项目**不开发**自研 IntelliJ IDEA / RustRover 插件、自研 VS Code 扩展或自研 Clippy 编译器插件，始终立足现有 Rust 官方与主流 IDE 工具生态。

本项目采用 [Apache License 2.0](./LICENSE) 开源（样板与夹具 crate 的 `publish = false` 仅表示不发布至 crates.io，与开源许可概念独立）。
