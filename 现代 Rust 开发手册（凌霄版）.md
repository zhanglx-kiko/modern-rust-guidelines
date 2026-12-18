# 现代 Rust 开发手册（凌霄版）

- **手册版本**：`0.1.0-dev`（全书完整中文初稿，开发阶段尚未发布稳定版本）
- **研究与设计基准日期**：`2026-12-15`（全书初稿核验日期：`2026-12-16`）
- **基础工程基线**：`Edition 2024` / `MSRV 1.85.0`（`rust-version = "1.85"`） / 固定开发工具链 `1.100.1` / `Cargo Resolver 3`
- **开源许可**：[Apache License 2.0](./LICENSE)
- **目标读者**：Rust 研发工程师、代码评审者、公共库与基础设施维护者、AI 编程助手

---

## 一、项目定位与阅读导览

《现代 Rust 开发手册（凌霄版）》（Modern Rust Guidelines）是一套面向现代 Rust 工程实践的独立开源开发规范与可验证样板体系。手册立足 Rust 自身的所有权模型、类型系统、`Result` 错误表达、内存布局与 Cargo 工具链语义，不机械照搬其他语言的 GC、异常、对象继承或运行时版本模型。

本文件是全部正式规则正文、规则编号、约束等级、适用场景、依据分类、验证方式与手册版本的**唯一事实源（SSOT）**，服务三项并行目标：

1. **可读且可判定**：覆盖从基础编码到并发异步、Unsafe/FFI、宏、API/Cargo 治理、企业服务与 AI 协同编码的八篇二十二章完整体系，每条规则均给出明确的工程判定边界、原创理由、示例与合理例外；
2. **诚实的验证边界**：明确区分**编译诊断**、**静态检查**、**运行期测试**、**文档测试**、**性能基准**（当前未接入）与**人工评审**各自能证明与不能证明的范围，绝不把未接入的工具或静态结构检查冒充为行为门禁；
3. **适配人机协作**：为工程师和 AI 编程助手提供前置探测协议、冲突裁决顺序、高频失误拦截条款与结构化规则导出接口（`python -B scripts/verify.py --list-rules --json`），为后续英文速查、下游 AI 指引、Agent Skill 与在线文档站提供单源输入（架构见 [`docs/project-architecture.md`](./docs/project-architecture.md)）。

---

## 二、全书目录

- [三、凡例与规则体系](#三凡例与规则体系)
- [四、AI 前置执行协议](#四ai-前置执行协议)
- [第一篇 基础编码规约](#第一篇-基础编码规约)
  - [第1章 命名、格式、模块与工程组织](#第1章-命名格式模块与工程组织)（`RS-FMT-001`–`RS-FMT-002`、`RS-MOD-001`–`RS-MOD-002`）
  - [第2章 基础类型、数值表示与类型转换](#第2章-基础类型数值表示与类型转换)（`RS-NUM-001`–`RS-NUM-004`）
  - [第3章 所有权、移动、借用与生命周期](#第3章-所有权移动借用与生命周期)（`RS-OWN-001`–`RS-OWN-005`）
  - [第4章 字符串、切片、集合与迭代器](#第4章-字符串切片集合与迭代器)（`RS-STR-001`–`RS-STR-002`、`RS-COL-001`、`RS-ITER-001`–`RS-ITER-002`）
- [第二篇 类型与抽象设计](#第二篇-类型与抽象设计)
  - [第5章 结构体、枚举与模式匹配](#第5章-结构体枚举与模式匹配)（`RS-TYPE-001`–`RS-TYPE-004`）
  - [第6章 Trait、泛型、关联类型与抽象](#第6章-trait泛型关联类型与抽象)（`RS-TRAIT-001`–`RS-TRAIT-004`）
  - [第7章 Option、Result、错误传播与 panic](#第7章-optionresult错误传播与-panic)（`RS-ERR-001`–`RS-ERR-005`）
- [第三篇 内存与资源管理](#第三篇-内存与资源管理)
  - [第8章 智能指针、内部可变性与资源生命周期](#第8章-智能指针内部可变性与资源生命周期)（`RS-RES-001`–`RS-RES-004`）
  - [第9章 内存分配、复制、克隆与成本控制](#第9章-内存分配复制克隆与成本控制)（`RS-MEM-001`–`RS-MEM-003`）
- [第四篇 并发与异步](#第四篇-并发与异步)
  - [第10章 并发、Send、Sync、锁与原子操作](#第10章-并发sendsync锁与原子操作)（`RS-CON-001`–`RS-CON-004`）
  - [第11章 Future、异步运行时与任务管理](#第11章-future异步运行时与任务管理)（`RS-ASYNC-001`–`RS-ASYNC-004`）
  - [第12章 取消、超时、重试、背压与资源释放](#第12章-取消超时重试背压与资源释放)（`RS-ASYNC-005`–`RS-ASYNC-008`）
- [第五篇 底层与跨语言工程](#第五篇-底层与跨语言工程)
  - [第13章 Unsafe Rust、安全抽象与不变量](#第13章-unsafe-rust安全抽象与不变量)（`RS-UNSAFE-001`–`RS-UNSAFE-004`）
  - [第14章 FFI、ABI 与跨语言集成](#第14章-ffiabi-与跨语言集成)（`RS-FFI-001`–`RS-FFI-004`）
  - [第15章 宏、过程宏与代码生成](#第15章-宏过程宏与代码生成)（`RS-MACRO-001`–`RS-MACRO-003`）
- [第六篇 API 与工程治理](#第六篇-api-与工程治理)
  - [第16章 公共 API、库设计与兼容性](#第16章-公共-api库设计与兼容性)（`RS-API-001`–`RS-API-004`）
  - [第17章 Cargo、Workspace、Features 与依赖治理](#第17章-cargoworkspacefeatures-与依赖治理)（`RS-CARGO-001`–`RS-CARGO-004`）
- [第七篇 企业工程实践](#第七篇-企业工程实践)
  - [第18章 Web 服务、序列化与数据库工程](#第18章-web-服务序列化与数据库工程)（`RS-WEB-001`、`RS-SER-001`、`RS-DB-001`–`RS-DB-002`）
  - [第19章 日志、可观测性与故障处理](#第19章-日志可观测性与故障处理)（`RS-OBS-001`–`RS-OBS-003`）
  - [第20章 性能分析与优化](#第20章-性能分析与优化)（`RS-PERF-001`–`RS-PERF-003`）
  - [第21章 测试、文档测试与质量门禁](#第21章-测试文档测试与质量门禁)（`RS-TEST-001`–`RS-TEST-004`）
- [第八篇 AI 智能体协同编码](#第八篇-ai-智能体协同编码)
  - [第22章 AI 智能体协同编码专项规约](#第22章-ai-智能体协同编码专项规约)（`RS-AGT-001`–`RS-AGT-012`）
- [附录：可执行规则字典与自动化门禁映射](#附录可执行规则字典与自动化门禁映射)
- [权威参考资料汇总](#权威参考资料汇总)

---

## 三、凡例与规则体系

### 3.1 规则 ID 与正文结构

- 每条正式规则使用全局唯一的永久编号：**`RS-<领域>-<三位序号>`**（例如 `RS-OWN-001`、`RS-NUM-002`、`RS-ERR-001`、`RS-AGT-001`）。
- 规则 ID 与章节位置解耦，严禁以章节编号作为永久 ID；调整章节或新增规则时，既有规则 ID 保持稳定且不得复用或重编。
- 正文中以非代码围栏下的三级标题 `### RS-<领域>-<三位序号>：<标题>` 唯一定义一条正式规则，下方包含结构化元数据字段与六个固定子节（`要求`、`理由`、`正例`、`反例`、`例外与边界`、`参考资料`）。自动化校验器直接解析本文件，不再另建第二份手工维护的完整 JSON 规则全集。完整格式契约见 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。

### 3.2 约束等级

本手册的约束等级表达工程规范要求，**与 `rustc` 或 Clippy 的告警等级（`allow` / `warn` / `deny` / `forbid`）相互独立**：

- **【强制】**：必须满足的工程要求。已接入工具与测试的部分由自动化门禁阻断，静态工具无法证明的语义边界由专项测试与人工评审闭环。
- **【推荐】**：默认采用的工程实践。在具备清晰技术理由、满足安全与正确性前提并留下可追溯说明时，允许有依据地偏离。
- **【参考】**：需要结合调用方形态、API 演进周期、编译与运行成本综合权衡的可选工程方案。

### 3.3 版本基线与作用域

版本与工具链完整策略详见 [`docs/version-policy.md`](./docs/version-policy.md)。每条规则在“版本作用域”中显式声明适用范围：

- **默认基线**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`（对应根 [`Cargo.toml`](./Cargo.toml) 的 `rust-version = "1.85"`、`resolver = "3"` 与 [`rust-toolchain.toml`](./rust-toolchain.toml)）。
- **关键区分**：`edition = "2024"` 不等价于“可使用 `1.85.0` 之后才稳定的语言特性或标准库 API”。例如 `let chains`（Rust `1.88.0` 稳定且限 Edition 2024）、`u{n}::*_sub_signed`（Rust `1.90.0` 稳定）、`strict_*` 与 `str::floor_char_boundary`（Rust `1.91.0` 稳定）、`str::trim_prefix`（Rust `1.100.0` 稳定）虽可在 `1.100.1` 上编译，但在 `MSRV 1.85.0` 路径下不可使用。
- **扩展限定符**：涉及特定运行时、生态依赖、目标平台或特性时，在版本作用域末尾追加 `Env <名称>`、`Feature <名称>`、`Target <名称>` 或 `MinFeature <说明>`。

### 3.4 适用场景定义

| 场景标签 | 含义与边界 |
| --- | --- |
| `APP` | 最终应用程序、命令行工具、服务端进程或批处理入口，直接面向用户或运维边界。 |
| `LIB` | 公共库、内部复用 crate 及 SDK，对外承担 API 演进、SemVer 兼容与错误消费契约。 |
| `INFRA` | 基础设施、运行时组件、协议编解码、存储/网络适配与底层系统模块。 |
| `TEST` | 单元测试、集成测试、契约测试与文档测试代码。 |
| `EXAMPLE` | 演示性示例、教学样板与文档代码片段。 |

### 3.5 规则依据分类

| 依据分类 | 范围说明与边界约束 |
| --- | --- |
| `LANG` | Rust 语言规范（The Rust Reference）确立的语法、所有权、借用检查与语义规则。 |
| `STD` | Rust 标准库（`core` / `alloc` / `std`）已稳定的类型、trait 与方法契约。 |
| `TOOL` | 官方工具链组件（`rustc` 诊断/选项、`cargo`、`clippy`、`rustfmt`、`rustdoc`）在已核实版本下的实际检查或配置行为；**不得写成语言保证**。 |
| `IMPL` | 特定编译器、标准库版本或目标平台上的具体实现观察；**不得写成永久跨版本保证**。 |
| `UNSTABLE` | 仅在 Nightly 或不稳定标志下可用的实验特性；**不得写成稳定能力**。 |
| `RFC` | Rust RFC 设计文档；在未确认稳定化前，**不得当作已稳定功能**。 |
| `OFFICIAL` | Rust 官方书籍、Edition Guide、API Guidelines、Style Guide、Rustonomicon、Cargo/rustc Book 与官方发布说明。 |
| `ECOSYSTEM` | Rust 主流生态库或社区共识实践（如 Tokio、Serde、Tracing、Criterion 等）；**必须标注所依赖生态前提**。 |
| `INDUSTRY` | 公开企业级工程规范（如 Microsoft Pragmatic Rust Guidelines）；**不得写成 Rust 官方强制语言标准**。 |
| `LINGXIAO` | 本手册基于工程一致性、风险控制与 AI 协作确立的规范约定；**不得伪装成官方语言要求**。 |

### 3.6 验证方式与代码示例分类

每条规则在元数据 `验证方式` 中诚实标注其当前在本仓库已接入的真实校验手段（可组合）：

- **`编译诊断`**：在固定开发工具链 `1.100.1` 下通过 `fixtures/` 与 Cargo JSON 精确核对 `rustc` 错误码、目标身份与 primary span 行号；
- **`静态检查`**：通过 `rustfmt --check`、继承根 `[workspace.lints]` 的 Clippy 精确诊断或 `cargo metadata` / 配置一致性核对；
- **`运行期测试`**：通过真实执行的单元、集成、CLI、并发或共享外部业务契约测试验证最终状态（绝不含 `--no-run` 或 `cargo check`）；
- **`文档测试`**：通过 `cargo test --doc` 实际编译并执行 rustdoc 示例；
- **`性能基准`**：需接入真实基准框架（如 Criterion）并产出测量结果——**本仓库当前尚未接入，任何规则不得虚报该方式**；
- **`人工评审`**：不适合或当前尚未接入自动化验证的设计、架构、生态、Unsafe/FFI 与评审规则，必须提供结构化的 `人工检查要求`（包含 `检查对象：`、`判定条件：`、`提交证据：`），且不得声明虚假的自动化能力。

手册正文中所有代码示例均按以下五类诚实标注来源与验证状态，绝不混淆：

- **【A类·合规样板】**：对应本仓库 `examples/`（基础纯标准库）或 `ecosystem/`（隔离生态专题）中已通过 `1.100.1` 与 `1.85.0` 编译与测试的真实 Rust 源码或其准确摘录；
- **【B类·预期编译/Lint失败】**：对应 `fixtures/` 中已通过精确诊断门禁验证错误码与主 span 的反例（明确区分 `rustc` 编译失败与 Clippy 静态拒绝）；
- **【C类·可编译语义反例】**：已验证可通过编译（甚至通过静态检查），但在业务或契约测试中被证伪的真实反例；
- **【D类·局部设计片段】**：用于阐明接口、trait、异步或 FFI 设计意图的局部 Rust 代码片段，**不宣称为独立运行的完整工程**；
- **【E类·概念示意】**：省略无关样板或依赖外部未接入运行时/数据库/C 头文件的概念示例，明确标注前提条件与未运行状态；
- **【工程实证】**：对应本仓库真实配置（`Cargo.toml`、`rustfmt.toml`、`configs/`）、Python 校验脚本（`scripts/`）、固定开发链 `fixtures/` 正向编译或静态检查对照、工程流程治理实证，不与双工具链编译运行的 Rust 样板混标。

### 3.7 规则冲突裁决顺序

当多条规则在同一变更中存在张力时，严格按下列顺序裁决：

1. **Rust 语言有效性、内存安全与明确的安全前提**（绝不为任何风格或便捷性破坏 soundness）；
2. **业务正确性、权限、数据完整性与副作用契约**；
3. **已有公开 API、协议、MSRV 与平台兼容性**；
4. **其他适用的【强制】条款**；
5. **【推荐】条款**；
6. **【参考】建议与局部风格偏好**。

同等级下适用范围严格更窄者优先；若两条同等级规则仅部分重叠而无法自动裁决，必须交由维护者评审决定，**严禁 AI 编程助手自行拍板**。

---

## 四、AI 前置执行协议

任何 AI 编程助手在遵循本手册编写、修改或审查 Rust 代码前，必须按顺序完成以下四步前置确认，严禁凭记忆或猜测直接改码：

1. **核对真实工程与工具链基线**：读取目标 `Cargo.toml`、根 Workspace `Cargo.toml`、`rust-toolchain.toml`、`Cargo.lock`，核对实际运行的 `rustc` / `cargo` / `clippy` / `rustfmt` 版本、目标平台（Host/Target）及生效 Features；不将 `stable` 别名当作固定版本，也不把开发工具链版本误当作 MSRV。
2. **判定场景角色与外部契约**：明确改动归属 `APP`、`LIB`、`INFRA`、`TEST` 还是 `EXAMPLE`，识别涉及的公开 API、序列化协议、数据库事务或并发不变量。
3. **审查核心语义边界**：确认所有权与借用组织、可恢复错误与 `panic` 界线、数值转换与溢出策略、资源释放与取消语义，遵守第 22 章全部 AI 红线。
4. **诚实验证与交付**：运行与影响面匹配的真实检查，核对实际工作区差异，明确区分**已通过**、**失败**、**未验证**与**不适用**项，严禁以编译或结构校验冒充端到端正确性。

---

## 第一篇 基础编码规约

### 第1章 命名、格式、模块与工程组织

### RS-FMT-001：遵循 Rust 官方命名惯例并保持缩写语义一致

- **规则 ID**：`RS-FMT-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`TOOL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`静态检查`、`人工评审`
- **验证入口**：`examples/retry-config/src/lib.rs`、`examples/quota-ledger/src/lib.rs`、`cargo +1.100.1 clippy --workspace --all-targets --locked -- -D warnings`
- **自动化覆盖**：`rustc` 命名风格 lint 与 Clippy 缩写规范在固定链 `1.100.1` 下检查全 Workspace 源码
- **自动化边界**：`rustc` 默认开启的 `non_camel_case_types`、`non_snake_case`、`non_upper_case_globals` 及 Clippy `upper_case_acronyms` 可检查基础大小写风格；但标识符是否清晰表达领域含义、是否混入空泛词（如 `Manager`、`Helper`）以及泛型单字母命名是否可读，仍须由代码评审把关。

#### 要求

1. 严格遵循 Rust API Guidelines（`C-CASE`）的默认大小写约定：
   - 类型、Trait、枚举变体使用 `UpperCamelCase`（如 `RetryConfig`、`QuotaError`）；
   - 函数、方法、局部变量、模块与 crate 源码标识符使用 `snake_case`（如 `record_usage`、`label_catalog`）；
   - `const` 与 `static` 常量使用 `SCREAMING_SNAKE_CASE`（如 `MAX_RETRIES`）；
   - 生命周期参数简短小写（如 `'a`、`'ctx`），类型参数优先单大写字母或简短 `UpperCamelCase`（如 `T`、`K`、`V`、`Err`）。
2. 首字母缩写词在 `UpperCamelCase` 中按单个单词处理（例如 `HttpClient`、`Uuid`、`Utf8Prefix`，而非 `HTTPClient`、`UUID`），在 `snake_case` 中全小写（`http_client`、`safe_utf8_prefix`）。
3. 命名直接表达领域职责与语义（参考 Microsoft `M-SHORT-NAMES`、`M-WEASEL-WORDS`，属 `INDUSTRY` 参考），避免使用 `DataManager`、`CommonUtil`、`HandleInfo` 等缺乏区分度的空泛命名；转换方法遵守 `as_`（借用转借用，廉价）、`to_`（可能分配或计算）与 `into_`（消费所有权）的官方惯例（`C-CONV`）。

#### 理由

一致的命名惯例能直接传达所有权成本（如 `as_u64` 与 `into_inner` 的区别）与语法角色（类型 vs 值 vs 常量），降低团队阅读成本，并减少与标准库及主流生态交互时的心智摩擦。

#### 正例

【A类·合规样板】在 [`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 与 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 中，类型、转换方法与常量命名清晰区分语义：

```rust
pub struct ByteCount(u64);

impl ByteCount {
    pub const ZERO: Self = Self(0);
    pub const fn as_u64(self) -> u64 { self.0 }
    pub fn try_to_buffer_len(self) -> Result<usize, QuotaError> {
        usize::try_from(self.0).map_err(|_| QuotaError::PlatformLengthOverflow)
    }
}
```

#### 反例

【D类·局部设计片段】混合大小写缩写、误用 `as_` 隐藏堆分配，以及使用语义空泛的类型名：

```rust
pub struct HTTP_DataHelper {
    pub MaxCount: u64,
}

impl HTTP_DataHelper {
    // 反例：以 `as_` 命名却返回新分配的 String，违背 Rust 转换命名惯例。
    pub fn as_formatted_label(&self) -> String {
        format!("count={}", self.MaxCount)
    }
}
```

#### 例外与边界

- **FFI 与外部协议绑定**：与 C 结构体、操作系统 API 或既有二进制协议字段一一映射的绑定层，可在局部使用 `#[allow(non_camel_case_types)]` / `#[allow(non_snake_case)]` 保持与上游头文件一致，并在安全包装层恢复标准 Rust 命名。

#### 参考资料

- [Rust API Guidelines - Naming (`C-CASE`, `C-CONV`)](https://rust-lang.github.io/api-guidelines/naming.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Universal (`M-WEASEL-WORDS`, `M-SHORT-NAMES`)](https://microsoft.github.io/rust-guidelines/guidelines/universal/)（`INDUSTRY`）

---

### RS-FMT-002：使用固定工具链 `rustfmt` 与显式 `edition`/`style_edition` 统一版式

- **规则 ID**：`RS-FMT-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`静态检查`
- **验证入口**：`rustfmt.toml`、`cargo +1.100.1 fmt --all -- --check`
- **自动化覆盖**：固定工具链 `1.100.1` + `edition/style_edition = 2024` 确定性版式门禁
- **自动化边界**：`cargo +1.100.1 fmt --all -- --check` 覆盖 Workspace 全部常规 Rust 源码文件的确定性版式；但 `rustfmt` 不检查文档散文、注释语义清晰度、长函数逻辑拆分合理性或 Markdown 中内嵌代码块的缩进，这些仍须由人工评审把关。

#### 要求

1. 团队与 CI 必须使用固定版本工具链（本项目为 [`rust-toolchain.toml`](./rust-toolchain.toml) 声明的 `1.100.1`）运行 `rustfmt` 统一版式，禁止在无配置约定的情况下以不同版本 `rustfmt` 反复制造全文件格式化抖动。
2. 根目录 [`rustfmt.toml`](./rustfmt.toml) 显式锁定 `edition = "2024"` 与 `style_edition = "2024"`，**严禁在稳定版基线工程中启用 Nightly 专属选项**（如 `unstable_features = true`），确保任意安装稳定版 `rustfmt` 的开发者与 CI 结果一致。
3. 严禁因局部排版偏好随意添加大范围 `#[rustfmt::skip]`；确实需要保留手工对齐的查表常量或矩阵字面量，仅允许标注在最小静态数组或表达式上。

#### 理由

Rust Style Guide 自 Edition 2024 引入显式 `style_edition` 演进机制；将 `rustfmt` 与固定工具链绑定并纳入 CI 门禁，能够彻底消除代码评审中的无意义风格争论，并确保增量 Diff 聚焦真实语义变化。

#### 正例

【工程实证】仓库根目录 [`rustfmt.toml`](./rustfmt.toml) 仅使用稳定版选项并显式锁定版式代际（由 `cargo +1.100.1 fmt --all -- --check` 实测生效）：

```toml
edition = "2024"
style_edition = "2024"
newline_style = "Unix"
```

#### 反例

【E类·概念示意】在稳定版工程的 `rustfmt.toml` 中混入 Nightly 选项，导致稳定版 `rustfmt` 报错或静默忽略配置：

```toml
# 反例：依赖 Nightly 不稳定选项，破坏稳定工具链一致性
unstable_features = true
imports_granularity = "Crate"
```

#### 例外与边界

- **高度结构化的查表常量**（如状态迁移表、协议位图数组）：允许在单个 `const` 声明上使用 `#[rustfmt::skip]` 并附简短注释说明保留手工列对齐的理由。
- **代码生成产物**：由工具自动生成且不纳入人工编辑的文件，可通过目录或生成头标注排除，但不得将普通手写源码排除在门禁之外。

#### 参考资料

- [The Rust Style Guide](https://doc.rust-lang.org/style-guide/)（`OFFICIAL`）
- [rustfmt Repository & Configuration Options](https://github.com/rust-lang/rustfmt)（`TOOL` / `OFFICIAL`）

---

### RS-MOD-001：按职责组织模块树与 `use` 导入，禁止无依据机械分层

- **规则 ID**：`RS-MOD-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：crate 的模块目录结构、`src/lib.rs` / `src/main.rs` 导出关系与 `use` 导入声明；判定条件：模块按高内聚业务或技术职责划分（无单类型套娃目录或照搬外部语言的空洞分层），生产源码不使用非 prelude 的通配符导入 `use foo::*`；提交证据：PR 描述或评审意见确认模块边界与依赖方向清晰。
- **自动化边界**：本条为纯人工评审规则；`rustc` 仅检查路径解析合法性，无法判断模块拆分粒度是否合理或是否存在过度分层。

#### 要求

1. 按领域职责与不变量边界划分模块（如 `parser`、`ledger`、`codec`、`storage`），避免为了追求形式对称把每个结构体拆成独立文件，亦禁止机械照搬 Java 的 `controller/service/serviceImpl/dao/dto/vo` 空洞分层。
2. 优先使用 Edition 2018+ 推荐的扁平模块文件布局（`foo.rs` 配合 `foo/sub.rs`），同一 crate 内保持统一，避免 `foo/mod.rs` 与 `foo.rs` 混用增加导航成本。
3. 生产代码中显式列出 `use` 导入项，避免 `use some_mod::*` 通配符导入污染命名空间、掩盖符号来源或在升级依赖时引入命名冲突。
4. 区分库入口（`src/lib.rs`）与可执行入口（`src/main.rs`）：当程序同时包含可复用领域逻辑与命令行/服务启动编排时，将核心逻辑放在 `src/lib.rs`，让 `src/main.rs` 保持精简入口（如 [`examples/retry-config/`](./examples/retry-config/)），便于集成测试与复用。

#### 理由

Rust 以 crate 和模块作为隐私边界（同模块及其子模块可访问私有字段）。按真实不变量聚合相关类型与方法，能够充分利用模块级封装保护不变量，避免把本应紧耦合的状态硬拆成满是 `pub` 字段的贫血文件；显式导入则让符号归属一目了然（参考 Microsoft `M-BALANCED-MODULES`、`M-NO-PRELUDE`）。

#### 正例

【A类·合规样板】[`examples/retry-config/src/lib.rs`](./examples/retry-config/src/lib.rs) 承载纯领域模型与解析逻辑，[`examples/retry-config/src/main.rs`](./examples/retry-config/src/main.rs) 仅处理命令行参数与退出码，导入项全部显式声明：

```rust
use std::env;
use std::ffi::OsString;
use std::io::{self, Write};
use std::process::ExitCode;

use retry_config::RetryConfig;
```

#### 反例

【D类·局部设计片段】在业务模块中大量使用通配符导入并按“每个类型一个子目录”过度切分：

```rust
// 反例：难以判断 `Config`、`Error`、`validate` 分别来自哪个 crate 或模块
use crate::models::*;
use crate::errors::*;
use crate::helpers::*;
```

#### 例外与边界

- **测试模块与明确约定的生态 Prelude**：在 `#[cfg(test)] mod tests` 内部使用 `use super::*;`（仅当父模块较小且明确），或按特定生态明确文档导入极小范围 trait prelude（如 `std::io::prelude::*`）属于可接受例外，但公共库不应随意自造全量 `prelude` 强制下游 glob 导入。

#### 参考资料

- [The Rust Programming Language - Managing Growing Projects with Packages, Crates, and Modules](https://doc.rust-lang.org/book/ch07-00-managing-growing-projects-with-packages-crates-and-modules.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Libraries UX (`M-BALANCED-MODULES`, `M-NO-PRELUDE`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/ux/)（`INDUSTRY`）

---

### RS-MOD-002：按最小可见性原则选择 `pub`、`pub(crate)` 与 `pub(super)` 并审慎公开 `pub use`

- **规则 ID**：`RS-MOD-002`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有 `pub`、`pub(crate)`、`pub(super)` 项及 `pub use` 重导出声明；判定条件：仅跨 crate 稳定契约标记为 `pub`，crate 内部共享辅助能力限制在 `pub(crate)` 或 `pub(super)`，核心不变量字段保持私有；提交证据：评审记录确认无多余公开内部实现细节或泄露内部依赖的重导出。
- **自动化边界**：本条为纯人工评审规则；`rustc` 会拦截 `private_interfaces` 等可见性错误，但无法判定一个公开项是否本应仅限 `pub(crate)`。

#### 要求

1. 默认保持私有（无 `pub` 修饰）；仅在确实需要向上暴露时依次按最小范围放开：**私有 -> `pub(super)` -> `pub(crate)` -> `pub`**。
2. 内部跨模块复用函数、中间状态结构与测试辅助钩子使用 `pub(crate)`，禁止为了方便同 crate 内其他文件调用而顺手写成 `pub`。
3. 审慎使用 `pub use` 重导出：在库根（`src/lib.rs`）通过 `pub use` 打造扁平清晰的公开 API 入口是良好实践，但**严禁无意识地 `pub use` 内部私有依赖的类型**，否则会将第三方依赖的版本与类型绑死进本 crate 的公开 SemVer 契约（参见 `RS-API-003`）。

#### 理由

在 Rust 中，`pub` 不仅是跨模块访问开关，对库 crate 而言更意味着进入公开 API 承诺面。最小可见性让内部重构（重命名模块、调整字段、替换算法）保持零外部破坏风险。

#### 正例

【D类·局部设计片段】私有字段守护不变量，内部工具限定 `pub(crate)`，根模块仅重导出稳定的公开类型：

```rust
mod ledger;
mod internal_codec;

pub use ledger::{ByteCount, QuotaError, QuotaLedger};

// 仅限当前 crate 内其他模块调用，外部用户不可见
pub(crate) fn format_debug_summary(count: ByteCount) -> String {
    format!("bytes={}", count.as_u64())
}
```

#### 反例

【D类·局部设计片段】将内部实现细节和可变状态字段全部标为 `pub`，导致外部调用方直接绕过不变量检查：

```rust
pub struct QuotaLedger {
    pub limit: u64,
    pub used: u64, // 反例：外部可直接赋值为 used > limit，破坏不变量
}
```

#### 例外与边界

- **纯数据载体（POD / DTO）**：本身不存在字段间联动不变量的纯配置或请求数据结构（例如 [`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 的不可变结果摘要 `GateSummary`），公开字段有利于模式解构且清晰直接。
- **二进制唯一 crate（仅 `src/main.rs`）**：无外部库消费者，但仍建议用 `pub(crate)` 与私有字段维护模块间清晰边界。

#### 参考资料

- [The Rust Reference - Visibility and Privacy](https://doc.rust-lang.org/reference/visibility-and-privacy.html)（`LANG` / `OFFICIAL`）
- [Cargo Reference - SemVer Compatibility](https://doc.rust-lang.org/cargo/reference/semver.html)（`OFFICIAL`）

---

### 第2章 基础类型、数值表示与类型转换

### RS-NUM-001：选择能保留领域含义与范围的数值类型及转换

- **规则 ID**：`RS-NUM-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`examples/quota-ledger/src/lib.rs`、`examples/quota-ledger/tests/numeric-conversion.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked -p quota-ledger --doc`
- **自动化覆盖**：固定链 `1.100.1` 与 MSRV `1.85.0` 下默认与 `--release` 的 `TryFrom`/`From`/窄化越界对照及 `quota-ledger` doctest
- **自动化边界**：在固定开发工具链 `1.100.1` 与 `MSRV 1.85.0` 的默认 debug/test 与 `--release` 模式下运行 `examples/quota-ledger/tests/numeric-conversion.rs`（`--rules` 分别强制校验默认 debug 与 `--release` 两类独立转换测试能力）及 `quota-ledger` 文档测试，能够验证无损增宽、负数拒收、超 `u64::MAX` 窄化拒收、跨平台 `usize` 越界拒收（含 64 位平台大 `u128` 输入）以及 `as` 截断/按位重解释反例；但编译器不会自动判断一处可编译的 `as` 转换是否违反业务范围契约、字段应选固定宽度还是 `usize`，或某数值概念是否值得封装 newtype，这些取舍仍须由设计与代码评审把关。

#### 要求

1. 依据数据的**真实值域、领域单位与跨平台边界**选择具体整数类型，避免脱离语义随意选用 `i32` 或 `usize`。
2. 准确区分平台相关宽度与固定宽度整数的适用边界：
   - **`usize` / `isize`**：表示与当前进程指针宽度和内存模型绑定的长度、切片索引、内存容量和偏移量；**不要默认将 `usize` 用于持久化存储、网络协议、RPC 载荷或固定文件格式字段**，否则在 32 位与 64 位目标平台之间会产生范围与布局不一致；
   - **固定宽度整数（`u8`–`u128`、`i8`–`i128`）**：适合具备明确数值上界、协议字长或跨平台存储契约的数据（如存储限额与已用字节数使用 `u64`）；但**不得宣称固定宽度对所有领域值都最优**（例如内存切片索引与 `Vec` 长度天然应使用 `usize`）。
3. 明确区分有符号与无符号类型的范围差异：非负领域量（如字节数、配额上限）优先用无符号整数表达；面对来自外部系统的有符号输入（如 `i64`），必须显式校验并拒绝负值，**不得通过强制类型转换把负数掩盖为极大正整数**。
4. 按转换是否可能丢失信息选择标准转换机制：
   - **`From` / `Into`**：用于符合标准库语义、在所有受支持目标平台上均无损的可靠转换（如 `u32 -> u64`）；
   - **`TryFrom` / `TryInto` 或具名验证函数**：用于可能因符号或位宽不足而失败的转换（如 `i64 -> u64`、`u128 -> u64`、`u64 / u128 -> usize`），失败时返回调用方可识别的领域错误。
5. 准确理解 `as` 数值转换的语言语义（Rust Reference `LANG`）：
   - **大整数向小整数窄化**（如 `u128 as u64`、`u16 as u8`）：直接**截断高位**，保留低位比特；
   - **相同位宽的有符号与无符号互转**（如 `-1i64 as u64`、`255u8 as i8`）：按二进制补码**原样按位重新解释**，不会报错；
   - **小整数向大整数增宽**：无符号零扩展、有符号符号扩展。
   - 因此**不得将 `as` 当作通用的业务范围校验工具**，亦**不得把所有 `as` 转换一概定性为非法**（在明确要求低位截断或按位解释的底层协议/哈希算法中，有依据且有注释的 `as` 合法）。
6. 在需要明确领域单位或守护取值不变量的公共接口与核心模型中，可适度使用 newtype（例如 [`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 中的 `ByteCount(u64)`，防止将“字节数”与“块计数 `u64`”混淆）；但**不要机械地为每个局部计数或临时数值创建 newtype**。参考 Microsoft Pragmatic Rust Guidelines 的 `M-STRONG-TYPES`（`INDUSTRY` 企业工程实践参考，非 Rust 语言强制标准），仅当类型能传达清晰领域语义或守护不变量时才引入包装。

#### 理由

不同平台下 `usize` 位宽可变（32 位为 4 字节、64 位为 8 字节），若直接用作协议或存储字段会在跨平台编解码时引发截断或兼容风险。另一方面，面对外部传入的 `i64` 负数或超大 `u128` 字节数，若使用 `as u64` 或 `as usize`，例如 `((1u128 << 64) + 10) as u64` 会静默截断为 `10`，`-1i64 as u64` 会静默变成 `u64::MAX`，直接绕过配额或长度限制。显式使用 `From` 表达无损转换、使用 `TryFrom` 拦截越界与负数，能把边界语义固化在类型与错误处理路径上。

#### 正例

【A类·合规样板】使用固定宽度 `ByteCount(u64)` 表达跨平台字节配额，通过 `From<u32>` 提供无损增宽，通过 `TryFrom<i64>` / `TryFrom<u128>` 拒绝负数与超范围输入，并在转为内存长度 `usize` 时显式使用 `usize::try_from`（对应 [`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 与 [`examples/quota-ledger/tests/numeric-conversion.rs`](./examples/quota-ledger/tests/numeric-conversion.rs)）：

```rust
pub fn try_from_i64(bytes: i64) -> Result<ByteCount, QuotaError> {
    u64::try_from(bytes)
        .map(ByteCount::new)
        .map_err(|_| QuotaError::NegativeByteCount)
}

pub fn try_from_u128(bytes: u128) -> Result<ByteCount, QuotaError> {
    u64::try_from(bytes)
        .map(ByteCount::new)
        .map_err(|_| QuotaError::ByteCountOutOfRange)
}

pub fn try_byte_count_to_usize(bytes: u128) -> Result<usize, QuotaError> {
    usize::try_from(bytes).map_err(|_| QuotaError::PlatformLengthOverflow)
}
```

#### 反例

【C类·可编译语义反例】在记录外部字节用量或计算内存缓冲区长度时直接使用 `as` 窄化或忽略符号差异，导致极大数值截断为极小合法值、负数变成极大正数（对照断言见 [`examples/quota-ledger/tests/numeric-conversion.rs`](./examples/quota-ledger/tests/numeric-conversion.rs)）：

```rust
// 反例：大整数窄化静默截断，((1u128 << 64) + 10) as u64 会变成 10 字节并绕过校验！
pub fn bad_narrow_bytes(raw: u128) -> u64 {
    raw as u64
}

// 反例：相同位宽强制转换按位重解释，(-1i64) as u64 会静默变成 u64::MAX！
pub fn bad_signed_to_unsigned(delta: i64) -> u64 {
    delta as u64
}
```

#### 例外与边界

- **明确以位级截断或按位重解释为契约的底层逻辑**：例如哈希混合、CRC 校验、位掩码取低 8 位字节（`value as u8` 且逻辑只关心低 8 位）或 FFI 约定字段转换，在注释中写明意图后允许使用 `as` 或更明确的位运算/方法（如 `to_le_bytes()`）。
- **已由上下文静态保证无损的局部窄化**：若前面已有显式范围检查（如 `if n <= u32::MAX as u64`），虽技术上安全，但优先直接使用 `u32::try_from(n)` 往往更简洁且不易在后续重构中失效。
- **浮点与高精度定点数**：浮点精度与特殊值边界详见 `RS-NUM-003`，金额与单位建模详见 `RS-NUM-004`。

#### 参考资料

- [The Rust Reference - Type Cast Expressions (`as` Numeric Casts)](https://doc.rust-lang.org/reference/expressions/operator-expr.html)（`LANG` / `OFFICIAL`）
- [Rust Standard Library - `u64`（可变 latest 视图；固定行为以 1.100.1 / 1.85.0 实测为准）](https://doc.rust-lang.org/std/primitive.u64.html)（`STD`）
- [Rust Standard Library - `usize`（可变 latest 视图；固定行为以 1.100.1 / 1.85.0 实测为准）](https://doc.rust-lang.org/std/primitive.usize.html)（`STD`）
- [Rust Standard Library - `std::convert::From`](https://doc.rust-lang.org/std/convert/trait.From.html) · [`std::convert::TryFrom`](https://doc.rust-lang.org/std/convert/trait.TryFrom.html)（`STD`）
- [Microsoft Pragmatic Rust Guidelines - Resilience (`M-STRONG-TYPES`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/resilience/)（`INDUSTRY`，非 Rust 官方强制标准）

---

### RS-NUM-002：根据领域语义明确整数溢出与移位失败处理策略

- **规则 ID**：`RS-NUM-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`TOOL`、`IMPL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`examples/quota-ledger/src/lib.rs`、`examples/quota-ledger/tests/numeric-overflow.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked -p quota-ledger --doc`
- **自动化覆盖**：双工具链默认与 `--release` 下 `checked_*`/`saturating_*`/`wrapping_*`/`overflowing_*`、移位边界、独立覆写语义、失败终态保持及 `quota-ledger` doctest
- **自动化边界**：在固定工具链 `1.100.1` 与 `MSRV 1.85.0` 下同时运行默认 Cargo `test`/`dev` 配置与 `--release` 配置的 `examples/quota-ledger/tests/numeric-overflow.rs`（`--rules` 分别强制校验默认 debug/test 与 `--release` 两类独立溢出测试能力）及 `quota-ledger` 文档测试，并在 `scripts/tests/test_workspace_runner.py` 中对独立覆写组合（`debug-assertions=true, overflow-checks=false` 与 `debug-assertions=false, overflow-checks=true`）进行双工具链隔离回归，可真实验证已覆盖路径上的加/乘法溢出拒绝、真实类型普通加法/`wrapping_add`/`saturating_add` 反例对比、超业务限额拒绝、失败原子保持状态、除零与 `i64::MIN / -1` 边界、显式移位边界 API（`checked_shl`/`checked_shr`/`wrapping_shl`/`wrapping_shr`/`overflowing_shl`/`overflowing_shr`）、有效 `overflow-checks` 开启时动态移位溢出逐项触发 panic（不依赖编译器私有 panic 文案）以及各策略对照；测试不将关闭溢出检查构建下普通运算或移位的具体结果固化为跨工具链语言预期，未测试的新增算术与移位路径仍须由契约测试与人工评审共同闭环。

#### 要求

1. 本条款约束**可能影响业务正确性、容量安全、计费/配额不变量或外部输入计算**的整数算术与移位操作；**不要求**对所有受静态上界保护的常规索引或简单循环计数一律改写为 `checked_*`。
2. **严禁把普通整数运算符（`+`、`-`、`*`、一元 `-`、`<<`、`>>`）在 debug 或 release 构建下的默认溢出表现当作业务契约，必须严格区分语言规范、`rustc` / Cargo 选项机制与特定工具链实测观察**：
   - **语言规范与有效 `overflow-checks` 条件（`LANG`）**：依据 Rust Reference（`behavior-not-considered-unsafe.html` 与 `operator-expr.html`），当开启运行期溢出检查（以及启用 `debug_assert!` 调试断言且未显式关闭溢出检查）时，实现**必须**插入动态检查，在发生整数算术溢出、非字面量最负值一元取负或移位计数溢出时触发 panic；**注意 Rust Reference 仅规定触发 panic 的条件，不保证具体的编译器 panic 文本格式**。在其他未要求强制检查的构建中，整数溢出仍属于程序错误（但不属于未定义行为 UB），**实现可自行决定触发 panic 或静默回绕**；**仅在发生隐式回绕的情形下**，Rust Reference 才要求算术结果遵循二进制补码回绕约定；
   - **`rustc` 选项与 Cargo Profile 独立覆写机制（`TOOL`）**：依据 The rustc Book（`codegen-options`）与 The Cargo Book（`profiles.html`）：
     - `-C debug-assertions` / Cargo `debug-assertions` 仅控制 `cfg(debug_assertions)` 条件编译与 `debug_assert!` 宏；
     - `-C overflow-checks` / Cargo `overflow-checks` 控制运行期整数溢出检查；
     - **`overflow-checks` 仅在未显式设置时才默认跟随 `debug-assertions`**；Cargo Profile（`[profile.dev]`/`[profile.test]`/`[profile.release]`/`[profile.bench]`、包级 override 或 `CARGO_PROFILE_*` 环境变量）可独立覆写两者（例如 `debug-assertions=true, overflow-checks=false` 或 `debug-assertions=false, overflow-checks=true`）；
     - 因此不得仅用 `#[cfg(debug_assertions)]` 代表有效 `overflow-checks` 状态（稳定版 `1.85.0` / `1.100.1` 不提供稳定的 `cfg(overflow_checks)`）。本项目默认 Cargo `[profile.dev]`/`[profile.test]` 为 `debug-assertions = true, overflow-checks = true`，默认 `[profile.release]`/`[profile.bench]` 为 `debug-assertions = false, overflow-checks = false`；这属于可覆写的 Cargo 默认配置，不可将 *The Rust Programming Language* 对 `--release` 的教学简化说明等同于永久语言保证；
   - **静态溢出 lint 与运行期溢出检查的区分（`TOOL` / `LANG`）**：对编译期可静态判定的字面量或常量表达式溢出（例如 `1u32 << 32`），`rustc` 在编译/代码生成阶段默认启用 `#[deny(arithmetic_overflow)]` 直接拒绝编译；**关闭运行期 `-C overflow-checks=no` 并不关闭编译期 `arithmetic_overflow` lint**（已在 `1.85.0` 与 `1.100.1` 实测确认）。因此静态字面量溢出诊断必须与来自运行期动态变量的移位/算术溢出分别讨论；
   - **触发 `panic` 与整个进程立即终止的区分（`LANG` / `STD` / `TOOL`）**：
     - 常规整数溢出触发的是当前线程上的 **`panic`**，而非在所有场景下必然立即终止整个进程；
     - 在默认 `-C panic=unwind`（受目标平台支持）下，panic 会沿当前调用栈展开并执行局部 `Drop`；在子线程中触发的 panic 通常仅终止该工作线程（主线程可通过 `JoinHandle::join` 观测到 `Err`），且 `std::panic::catch_unwind` **仅能捕获适用的展开型 panic**；
     - 在 `-C panic=abort`、展开期间再次触发二次 panic、或 panic 试图跨越不可展开 FFI 边界（如 `extern "C"`）时，进程才会直接中止（abort）且不执行析构函数；
   - **本项目固定工具链实测观察（`IMPL`）**：在本项目固定工具链 `1.100.1` 与 `MSRV 1.85.0`（`x86_64-pc-windows-msvc`）使用默认 `[profile.release]`（`overflow-checks = false`）时，实测观察到未检查的动态普通 `+` 发生静默补码回绕（如 `(u64::MAX - 5) + 10` 得 `4`），且未检查的动态运行期 `1u32 << 32` 实测得 `1`；此类结果仅属具体工具链与构建配置上的实测观察，不得扩大表述为跨工具链的永久语言保证。
3. **准确区分不同算术与移位边界，不得笼统声称“所有溢出行为都相同”**：
   - **整数除零（`/`）与取余零（`%`）**（`LANG`）：无论 debug 还是 release、无论有效 `overflow-checks` 是否关闭，整数除以 `0` 或对 `0` 取余**始终触发 panic**；
   - **带符号整数最小值除以 `-1` 或对 `-1` 取余**（如 `i64::MIN / -1`、`i64::MIN % -1`）（`LANG`）：Rust Reference 明确规定**即使关闭 `-C overflow-checks`（包括默认 `--release` 构建）也始终触发 panic**；可恢复业务路径上，对外部除数或可能触及 `MIN / -1` 的有符号运算应使用 `checked_div` / `checked_rem` 或显式前置校验；
   - **移位运算符 `<<`、`>>` 的移位计数边界**（`LANG` / `STD` / `IMPL`）：依据 Rust Reference（`operator-expr.html`），当右操作数（移位计数）**大于等于左操作数位宽**，或**为负数**（当右操作数为有符号整数时）即构成移位溢出，在有效 `overflow-checks` 开启时运行期动态移位必须触发 panic（语言规范仅规定触发 panic，不保证固定提示文本）。需注意：**移位计数越界与加/减/乘法的算术结果二进制补码回绕属于不同机制**——标准库显式方法 `wrapping_shl` / `wrapping_shr` 与 `overflowing_shl` / `overflowing_shr` 是**对移位计数按位宽取模掩码**（`rhs & (BITS - 1)`，而非先按无限精度移位再对结果截断），例如 `1u32.wrapping_shl(32)` 因 `32 & 31 == 0` 返回 `1`（而非 `0`）；因此**严禁将移位计数掩码/回绕与算术结果二进制补码回绕混为一谈**。对外部或有符号移位计数，可恢复路径应先通过 `u32::try_from` 拒绝负计数，再用 `checked_shl` / `checked_shr` 显式处理超位宽计数。
4. 依据真实领域语义显式选择标准库算术与移位方法，并**逐方法核实稳定化版本与 MSRV 兼容性（不得凭命名族一概推断为 `1.0.0`）**：
   - **本章实际使用或引用的 `MSRV 1.85.0` 兼容方法（均经 `1.85.0` 与 `1.100.1` 标准库文档逐项核实，`STD`）**：
     - 自 Rust **`1.0.0`** 稳定：`checked_add`、`checked_sub`、`checked_mul`、`checked_div`、`saturating_add`、`saturating_sub`、`wrapping_add`、`wrapping_sub`、`wrapping_mul`（若用于 `const fn`，各自 `const` 稳定版本为 `wrapping_*` `1.32.0`、`checked_{add,sub,mul}` / `saturating_{add,sub}` `1.47.0`、`checked_div` `1.52.0`）；
     - 自 Rust **`1.2.0`** 稳定：`wrapping_shl`、`wrapping_shr`（`const`: `1.32.0`）；
     - 自 Rust **`1.7.0`** 稳定：`checked_rem`（`const`: `1.52.0`）、`checked_shl`、`checked_shr`、`saturating_mul`（`const`: `1.47.0`）、`overflowing_add`、`overflowing_sub`、`overflowing_mul`、`overflowing_shl`、`overflowing_shr`（`const`: `1.32.0`）；
   - **高于 `MSRV 1.85.0`、不得进入基础样板 `1.85.0` 兼容路径的高版本方法（`OFFICIAL` / `STD`）**：
     - 自 Rust **`1.90.0`**（2025-09-18）稳定：无符号整数的 `u{n}::checked_sub_signed`、`overflowing_sub_signed`、`saturating_sub_signed`、`wrapping_sub_signed`；
     - 自 Rust **`1.91.0`** 稳定：`strict_*` 系列（如 `strict_add`、`strict_sub`、`strict_shl`、`strict_shr`）；
   - **四类显式语义分工**：
     - **`checked_*`（或等价显式前置校验）**：当溢出或越界移位计数意味着输入无效、容量不足、计数不可表示或业务操作必须拒绝时使用，并将 `None` 映射为调用方可识别的领域错误（如 `QuotaError::ArithmeticOverflow`）；
     - **`saturating_*`**：**仅当领域定义明确要求封顶或钳位到边界**时使用（例如配额释放 `release_usage_saturating` 将已用量下限钳位到 `0 B`），严禁用于掩盖超限额扣费或溢出报错；
     - **`wrapping_*`**：**仅当领域定义明确要求模运算或显式位宽掩码移位**时使用（例如循环序列号、哈希算法、校验和）；注意**显式 `wrapping_add` 依据标准库契约始终执行模回绕，绝不会因为启用普通运行期 `overflow-checks` 而变成溢出 panic**；
     - **`overflowing_*`**：当调用方需要**同时保留回绕（或移位计数掩码）后的结果与布尔溢出标志**时使用（**仅在无符号加法这一特定场景中，该布尔溢出标志同时表示算术进位，不得将所有 `overflowing_*` 的通用布尔结果统称为“进位标志”**）。
5. **失败原子性与禁止静默伪造成功**：在状态更新中必须先完成转换、溢出校验与业务限额校验，全部通过后再提交状态变更；任何失败路径都不得部分修改已有状态，亦严禁为了“避免 panic”而未经业务契约授权便将溢出结果静默替换成 `0`、上限值或其他成功值（与 `RS-ERR-001`、`RS-AGT-001` 一致）。

#### 理由

若在配额累计中直接使用普通 `+`、`wrapping_add` 或误用 `saturating_add`：当限额接近 `u64::MAX` 且当前已用 `u64::MAX - 5`、新增 `10` 字节时，普通 `+` 在有效 `overflow-checks` 开启时触发线程 panic（在 `panic = "abort"` 下更会中止整个进程），而在关闭溢出检查的构建中实现可能选择 panic 或静默回绕（在本项目 `1.100.1` / `1.85.0` 默认 `--release` 下实测静默回绕为 `4`）；显式 `wrapping_add` 则在**所有构建模式（包含开启 `overflow-checks` 时）**都确定回绕为 `4` 并绕过 `<= limit` 校验；误用 `saturating_add` 则静默钳位为 `u64::MAX` 并伪造成功返回。显式选用 `checked_*` 并在默认 debug/test 与 `--release` 双模式下验证，才能消除跨构建语义分裂。

#### 正例

【A类·合规样板】记录用量前先完成 `checked_add` / `checked_mul` 与限额检查，失败保持原状态；释放用量因业务明确定义下限归零，显式命名并使用 `saturating_sub`；计算剩余整块数用 `checked_div` 拒绝除零（对应 [`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 与 [`examples/quota-ledger/tests/numeric-overflow.rs`](./examples/quota-ledger/tests/numeric-overflow.rs)）：

```rust
pub fn record_usage(&mut self, delta: ByteCount) -> Result<ByteCount, QuotaError> {
    let next_used = self
        .used
        .as_u64()
        .checked_add(delta.as_u64())
        .ok_or(QuotaError::ArithmeticOverflow)?;
    if next_used > self.limit.as_u64() {
        return Err(QuotaError::QuotaExceeded {
            attempted_used: ByteCount::new(next_used),
            limit: self.limit,
        });
    }
    self.used = ByteCount::new(next_used);
    Ok(self.used)
}

pub fn release_usage_saturating(&mut self, freed: ByteCount) -> ByteCount {
    self.used = ByteCount::new(self.used.as_u64().saturating_sub(freed.as_u64()));
    self.used
}

pub fn whole_chunks_remaining(&self, chunk_size: ByteCount) -> Result<u64, QuotaError> {
    self.remaining()
        .as_u64()
        .checked_div(chunk_size.as_u64())
        .ok_or(QuotaError::ZeroChunkSize)
}
```

【D类·局部设计片段】对来自外部的有符号移位计数，先通过 `u32::try_from` 拒绝负数，再用 `checked_shl` 拦截大于等于位宽的计数（对照断言见 [`examples/quota-ledger/tests/numeric-overflow.rs`](./examples/quota-ledger/tests/numeric-overflow.rs)）：

```rust
pub fn checked_left_shift_u32(value: u32, shift: i32) -> Option<u32> {
    let bits = u32::try_from(shift).ok()?;
    value.checked_shl(bits)
}
```

#### 反例

【C类·可编译语义反例】使用与真实 [`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 完全一致的 `ByteCount` 与 `QuotaError` 类型，在隔离测试 [`examples/quota-ledger/tests/numeric-overflow.rs`](./examples/quota-ledger/tests/numeric-overflow.rs) 中已实测可编译但分别以三种方式违背配额语义（不暴露为合规库公共 API）：

```rust
// 反例 A（普通 `+`）：类型与 ByteCount / QuotaError 对齐，可正常编译；
// 开启有效 overflow-checks 时触发 panic，关闭时按实现可能 panic 或静默回绕
// （在本项目 1.100.1 / 1.85.0 默认 --release 下实测回绕为 4 B 并错误通过 <= limit 检查）。
fn bad_record_plain_add(
    used: &mut ByteCount,
    limit: ByteCount,
    delta: ByteCount,
) -> Result<ByteCount, QuotaError> {
    let next_used = ByteCount::new(used.as_u64() + delta.as_u64());
    if next_used > limit {
        return Err(QuotaError::QuotaExceeded {
            attempted_used: next_used,
            limit,
        });
    }
    *used = next_used;
    Ok(*used)
}

// 反例 B（显式 wrapping_add）：即使开启运行期 overflow-checks 也不会触发溢出 panic，
// 始终将 (u64::MAX - 5) + 10 静默回绕为 4 B 并覆写已用状态为 4 B。
fn bad_record_wrapping_add(
    used: &mut ByteCount,
    limit: ByteCount,
    delta: ByteCount,
) -> Result<ByteCount, QuotaError> {
    let next_used = ByteCount::new(used.as_u64().wrapping_add(delta.as_u64()));
    if next_used > limit {
        return Err(QuotaError::QuotaExceeded {
            attempted_used: next_used,
            limit,
        });
    }
    *used = next_used;
    Ok(*used)
}

// 反例 C（误用 saturating_add）：在 u64::MAX - 5 上追加 10 B 时静默钳位为 u64::MAX
// 并返回 Ok(ByteCount::MAX)，掩盖了真实算术溢出错误。
fn bad_record_saturating_add(
    used: &mut ByteCount,
    limit: ByteCount,
    delta: ByteCount,
) -> Result<ByteCount, QuotaError> {
    let next_used = ByteCount::new(used.as_u64().saturating_add(delta.as_u64()));
    if next_used > limit {
        return Err(QuotaError::QuotaExceeded {
            attempted_used: next_used,
            limit,
        });
    }
    *used = next_used;
    Ok(*used)
}
```

#### 例外与边界

- **静态已证不会溢出的局部运算**：例如在循环 `for idx in 0..slice.len()` 内做常规索引，或操作数已通过前置校验严格受限于极小常数范围（如两个 `0..=10` 的 `u8` 相加、或已校验 `< 32` 的移位）时，直接使用普通运算符清晰直观，不必机械替换为 `checked_*`。
- **明确以模运算、掩码移位或饱和运算为核心契约的算法模块**：例如加密/哈希/环形缓冲区索引（`wrapping_*`）、图形亮度/音视频增益钳位（`saturating_*`），须通过方法名、注释与单元测试明确该语义。

#### 参考资料

- [The Rust Reference - Behavior Not Considered Unsafe (Integer Overflow)](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)（`LANG` / `OFFICIAL`）
- [The Rust Reference - Arithmetic Operators & Integer Overflow](https://doc.rust-lang.org/reference/expressions/operator-expr.html)（`LANG` / `OFFICIAL`）
- [The rustc Book - Codegen Options (`debug-assertions`, `overflow-checks`, `panic`)](https://doc.rust-lang.org/rustc/codegen-options/index.html)（`TOOL` / `OFFICIAL`）
- [The rustc Book - Deny-by-Default Lints (`arithmetic_overflow`)](https://doc.rust-lang.org/rustc/lints/listing/deny-by-default.html)（`TOOL` / `OFFICIAL`）
- [The Cargo Book - Profiles (`debug-assertions`, `overflow-checks` 与 Profile Overrides)](https://doc.rust-lang.org/cargo/reference/profiles.html)（`TOOL` / `OFFICIAL`）
- [The Rust Programming Language - Data Types (Integer Overflow)](https://doc.rust-lang.org/book/ch03-02-data-types.html)（`OFFICIAL` 教学简化说明；规范性语言边界以 Rust Reference 为准）
- [Rust Standard Library - `u64` Checked / Saturating / Wrapping / Overflowing Methods](https://doc.rust-lang.org/std/primitive.u64.html) · [`i64`](https://doc.rust-lang.org/std/primitive.i64.html)（`STD`，各方法稳定版本以 `1.100.1` / `1.85.0` 官方文档实测为准）
- [Rust 1.90.0 Release Announcement (`u{n}::{checked,overflowing,saturating,wrapping}_sub_signed` 稳定化)](https://blog.rust-lang.org/2025/09/18/Rust-1.90.0/)（`OFFICIAL` / `STD`）

---

### RS-NUM-003：正确处理浮点精度、特殊值（NaN/无穷）与总序比较边界

- **规则 ID**：`RS-NUM-003`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/quota-ledger/tests/numeric-conversion.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`
- **自动化覆盖**：`quota-ledger::numeric-conversion` 验证 `f64::is_finite`、`f64::from_bits` 正负静默 NaN 与 `total_cmp` 特殊值边界
- **自动化边界**：`quota-ledger::numeric-conversion` 已通过运行期断言验证 `f64::is_finite()`、`NaN` 不可自反、以及 `f64::total_cmp`（Rust `1.62.0` 稳定）全序排序行为；但业务误差容限（epsilon）选取、算法数值稳定性及是否应改用定点整数仍须人工评审。

#### 要求

1. **不做“所有浮点运算一律禁止”的教条规定**：科学计算、几何坐标、机器学习指标、监控分位估计与图形处理等连续实数场景正常使用 `f32` / `f64`。
2. **输入边界显式拦截非有限值**：对来自外部载荷、配置或反序列化的浮点数，在参与比较、索引、排序或整数转换前优先通过 `is_finite()` 校验并拒绝 `NaN`、`+inf`、`-inf`（除非协议明确允许）。
3. **正确处理比较与排序**：
   - `f32` / `f64` 仅实现 `PartialEq` / `PartialOrd` 而不实现 `Eq` / `Ord`（因为 `NaN != NaN`）；
   - 排序浮点切片时**严禁在未校验非 `NaN` 前调用 `a.partial_cmp(b).unwrap()`**；需要确定性全序时优先使用标准库 `f64::total_cmp` / `f32::total_cmp`（Rust `1.62.0` 稳定，兼容 `MSRV 1.85.0`，明确规定 `-0.0 < +0.0` 及 `NaN` 位置），或在校验全有限值后使用显式错误处理；
   - 避免对浮点计算结果直接做精确 `==` 相等判断，按领域误差定义使用有依据的绝对/相对容差比较。
4. 了解 `f64 as i64` / `f64 as u64` 的饱和转换语义（Rust Reference `LANG`）：`NaN` 转为 `0`，超范围值饱和到目标整数最大/最小值；该行为**不会报错**，因此在需要拒绝非有限或超范围浮点输入时，必须先做 `is_finite()` 与范围检查，不得直接 `as` 强转。

#### 理由

忽略 `NaN` 会导致排序回调 panic、过滤条件静默失效（`x > 0.0` 与 `x <= 0.0` 同时为 `false`）以及 `NaN as u64 == 0` 掩盖脏数据；明确浮点边界既保障安全，又不误伤合理的数值计算需求。

#### 正例

【A类·合规样板】在 [`examples/quota-ledger/tests/numeric-conversion.rs`](./examples/quota-ledger/tests/numeric-conversion.rs) 中验证 `is_finite()` 过滤，并用 `f64::from_bits` 显式构造负/正静默 `NaN` 验证 `f64::total_cmp` 的全序行为（不假定 `f64::NAN` 常量的符号位跨平台、跨版本固定）：

```rust
let neg_qnan = f64::from_bits(0xFFF8_0000_0000_0001);
let pos_qnan = f64::from_bits(0x7FF8_0000_0000_0001);
let mut values = [pos_qnan, 1.5, -0.0, 0.0, f64::NEG_INFINITY, f64::INFINITY, neg_qnan];
values.sort_by(f64::total_cmp);
assert!(values[0].is_nan() && values[0].is_sign_negative());
assert_eq!(values[1], f64::NEG_INFINITY);
assert!(values[6].is_nan() && values[6].is_sign_positive());
```

#### 反例

【D类·局部设计片段】在排序或整数转换前不校验 `NaN`，导致运行期 panic 或静默变零：

```rust
// 反例 A：输入包含 NaN 时运行期直接 panic
fn bad_sort_scores(scores: &mut [f64]) {
    scores.sort_by(|a, b| a.partial_cmp(b).unwrap());
}

// 反例 B：输入 NaN 时静默变成 0，掩盖非法比例输入
fn bad_ratio_to_basis_points(ratio: f64) -> u64 {
    (ratio * 10_000.0) as u64
}
```

#### 例外与边界

- **明确遵循 IEEE 754 传播语义的底层数值内核**：允许在内部中间计算中保留 `NaN`/`Inf` 并在输出边界统一校验。

#### 参考资料

- [The Rust Reference - Numeric Casts (Float to Int)](https://doc.rust-lang.org/reference/expressions/operator-expr.html)（`LANG` / `OFFICIAL`）
- [Rust Standard Library - `f64::total_cmp` & `f64::is_finite`](https://doc.rust-lang.org/std/primitive.f64.html)（`STD`，`total_cmp` 自 Rust `1.62.0` 稳定）

---

### RS-NUM-004：金额、计费、时间与带单位领域量必须显式建模精度与舍入契约

- **规则 ID**：`RS-NUM-004`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：涉及资金、计费、配额、税率、折扣及物理/时间单位的领域类型与计算函数；判定条件：金额与精确计数不得使用二进制浮点 `f32`/`f64` 累积，必须以最小整数单位（如分、`ByteCount`）或经评审批准的十进制库表达，所有除法/折算显式写明舍入方向（向上、向下、半偶等）且时间优先采用 `std::time::Duration` / 明确单位类型；提交证据：设计文档或代码注释明确单位、标度与舍入规则，配套边界测试用例。
- **自动化边界**：本条为纯人工评审规则；本仓库不引入第三方金融/十进制依赖，编译器也无法自动识别一个 `f64` 或裸 `u64` 字段是否代表金额、秒还是毫秒。

#### 要求

1. **精确十进制计费与金额不得使用 `f32` / `f64` 存储或累加**：二进制浮点无法精确表示 `0.1`、`0.01` 等十进制小数，累积误差会破坏对账与资金一致性。
2. **优先以最小不可分整数单位或显式定点类型建模**：例如以整数“分”配合币种构造 `MoneyMinorUnits { amount: i64, currency: Currency }`，以 [`ByteCount(u64)`](./examples/quota-ledger/src/lib.rs) 表达字节，以 `std::time::Duration` 表达时长；仅在复杂多精度十进制财务运算确有必要且经依赖评审批准时（参见 `RS-CARGO-004`）再引入专门的十进制 crate（如 `rust_decimal`），不为简单整数场景无理由引入第三方数值依赖。
3. **显式约定舍入策略**：凡涉及折算、分摊、税费计算或整数除法截断，必须在业务契约和代码中显式指定舍入方向（向零截断、向上取整 `div_ceil`、半向偶等）及余数归属，严禁隐式依赖语言默认截断充当财务规则。
4. **单位不可混算**：秒与毫秒、字节与 KiB、本币与外币必须通过类型区分（或明确带单位后缀的字段/构造器），防止静默量纲错位。

#### 理由

`0.1_f64 + 0.2_f64 != 0.3_f64` 在财务账务与扣费系统中会造成不可修复的对账偏差，而将毫秒误传给期望秒的 `u64` 参数则会引发放大千倍的超时事故。通过强类型单位与显式舍入契约，可以在编译期与接口边界提前消灭量纲与精度缺陷。

#### 正例

【D类·局部设计片段】以最小整数单位（分）结合 checked 算术表达金额，并在折算时显式指定向上/向下舍入策略：

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Cents(i64);

impl Cents {
    pub const fn new(minor_units: i64) -> Self { Self(minor_units) }

    /// 按基点（1 bp = 0.01%）计算手续费，契约明确规定向下取整（向零截断）且输入非负。
    pub fn fee_floor_bps(self, bps: u32) -> Option<Self> {
        if self.0 < 0 { return None; }
        let wide = i128::from(self.0).checked_mul(i128::from(bps))?;
        let fee = wide / 10_000;
        i64::try_from(fee).ok().map(Self)
    }
}
```

#### 反例

【D类·局部设计片段】用 `f64` 累积订单金额，用裸 `u64` 混传秒与毫秒：

```rust
// 反例 A：二进制浮点累积资金产生精度漂移
fn bad_total_price(items: &[f64]) -> f64 {
    items.iter().sum()
}

// 反例 B：裸 u64 无法区分 timeout 是秒还是毫秒
fn bad_connect(timeout: u64) { let _ = timeout; }
```

#### 例外与边界

- **非精确统计指标与前端展示估算**：如监控看板的估算费用趋势、图表百分比展示，在明确标示“仅作近似展示、不参与账务结算”的前提下允许使用 `f64`。

#### 参考资料

- [Rust Standard Library - `std::time::Duration`](https://doc.rust-lang.org/std/time/struct.Duration.html)（`STD`）
- [Microsoft Pragmatic Rust Guidelines - Resilience (`M-STRONG-TYPES`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/resilience/)（`INDUSTRY`）

---

### 第3章 所有权、移动、借用与生命周期

### RS-OWN-001：根据所有权需求选择借用或移动

- **规则 ID**：`RS-OWN-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`编译诊断`、`人工评审`
- **验证入口**：`fixtures/ownership/ok_borrow_read/`、`fixtures/ownership/err_move_use_after_move/`、`examples/retry-config/src/lib.rs`、`examples/label-catalog/src/lib.rs`、`python -B scripts/verify.py --diagnostics`
- **自动化覆盖**：`E0382` 移动后使用精确错误码、目标身份与 primary span 诊断正反对照
- **自动化边界**：在固定开发工具链 `1.100.1` 下，`rustc` 的 `E0382` 诊断能精确拦截移动后继续使用原值的编译错误（错误码与措辞属工具链观察而非永久跨版本文本协议），但无法自动证明借用一定是最佳接口设计，也无法自动判定某次 `.clone()` 或引入 `Arc`/`Mutex` 是否必要；接口所有权取舍须由人工评审把关。

#### 要求

1. 仅需要临时读取字符串或切片内容的函数参数，优先接收 `&str`、`&[T]` 等共享借用，而非取得 `String`、`Vec<T>` 所有权。
2. 当函数需要长期持有数据、存入拥有所有权的集合（如 `LabelCatalog::insert(key: String, value: String)`）或消费输入构造新对象时，允许直接接收拥有所有权的类型，把“移动还是显式复制”的决定权留给调用方（参见 Rust API Guidelines `C-CALLER-CONTROL`）。
3. 遇到借用检查错误时，应先厘清数据的生命周期与读写顺序（参见 `RS-OWN-002`、`RS-OWN-003`、`RS-OWN-004`），禁止为尽快通过编译而机械添加 `.clone()`，或机械引入 `RefCell`、`Arc`、`Mutex` 等包装。
4. 准确区分 `Copy`、`Move` 与 `Clone` 的语言语义，避免无依据的底层成本假设：
   - **`Copy`**：表示类型值可通过按位浅复制隐式复制（赋值与传参后原绑定仍有效）；但 **`Copy` 并不承诺类型体积一定很小**（例如大型定长数组 `[u8; 4096]` 同样满足 `Copy`，按值传递仍可能产生较大字节拷贝）；
   - **`Move`**：对非 `Copy` 类型（如 `String`、`Vec<T>`），按值传递在语言层面转移所有权，此后继续使用原绑定会触发编译错误（如 `E0382`）；至于运行期是否发生实际内存字节搬运，取决于编译器优化与调用约定（`IMPL`），不得将所有 `Move` 断言为必然零拷贝或必然发生拷贝；
   - **`Clone`**：显式复制操作，具体语义与开销由类型实现决定，**并非所有 `Clone` 都会触发堆分配或深复制**（例如基本数值、`Copy` 类型、空字符串以及 `Rc<T>` / `Arc<T>` 共享句柄）；关于独立快照与共享句柄的复制语义详见 `RS-OWN-005`。

#### 理由

函数参数若只需要只读观察，要求调用方交出 `String` 会迫使调用方在后续还需使用原值时额外复制，或失去对字符串字面量与切片的直接兼容性。反之，若被调用方本就要把数据存入结构体或集合，却强行接收 `&str` 并在内部隐式调用 `.to_owned()`，则会剥夺已持有 `String` 的调用方零额外分配直接移动的机会。依据真实所有权需求决定借用或移动，才能在清晰契约、调用体验与资源开销之间取得平衡。

#### 正例

【工程实证】（固定开发链正向编译对照）1. 仅临时读取字符串时接收 `&str`，调用结束后调用方仍可继续使用原 `String`（对应 [`fixtures/ownership/ok_borrow_read/src/lib.rs`](./fixtures/ownership/ok_borrow_read/src/lib.rs)、[`examples/retry-config/src/lib.rs`](./examples/retry-config/src/lib.rs) 与 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs)）：

```rust
pub fn count_ascii_digits(raw: &str) -> usize {
    raw.bytes().filter(u8::is_ascii_digit).count()
}

pub fn borrow_then_reuse() -> (usize, usize) {
    let raw = String::from("005");
    let digits = count_ascii_digits(&raw);
    let len = raw.len();
    (digits, len)
}
```

【D类·局部设计片段】2. 确需长期持有数据时，直接接收拥有所有权的 `String` 明确表达所有权转移（同模式见 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 中的 `LabelCatalog::insert`）：

```rust
pub struct NamedPolicy {
    name: String,
    max_retries: u8,
}

impl NamedPolicy {
    pub fn new(name: String, max_retries: u8) -> Self {
        Self { name, max_retries }
    }

    pub fn name(&self) -> &str { &self.name }
    pub fn max_retries(&self) -> u8 { self.max_retries }
}
```

#### 反例

【B类·预期编译失败】仅做只读长度统计却按值消费 `String`，导致调用方在后续继续读取原值时触发 `E0382`（对应 [`fixtures/ownership/err_move_use_after_move/src/lib.rs`](./fixtures/ownership/err_move_use_after_move/src/lib.rs)）：

```rust
pub fn consume_owned(raw: String) -> usize {
    raw.len()
}

pub fn use_after_move() -> (usize, usize) {
    let raw = String::from("005");
    let first = consume_owned(raw);
    let second = raw.len(); // 编译失败：E0382 (borrow of moved value: `raw`)
    (first, second)
}
```

#### 例外与边界

- **独立快照**：当被调用方需要脱离原始借用生命周期保存独立数据副本（例如审计记录或历史快照）时，显式 `.clone()` 或 `.to_owned()` 是合理的（参见 `RS-OWN-005`）。
- **跨线程或跨异步任务持有**：当数据需要跨越 `'static` 任务边界持有时，使用拥有所有权的类型或 `Arc<T>` 共享只读数据属于合理工程选择。
- **明确所有权转移**：构造器、转换器或集合插入操作本身就是消费方时，接收 `String`、`Vec<T>`（或在确需统一 ergonomics 时审慎使用 `impl Into<String>`）可让调用方自行掌控是否转移所有权。

#### 参考资料

- [The Rust Programming Language - What Is Ownership?](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html)（`OFFICIAL`）
- [The Rust Programming Language - References and Borrowing](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html)（`OFFICIAL`）
- [The Rust Programming Language - The Slice Type](https://doc.rust-lang.org/book/ch04-03-slices.html)（`OFFICIAL`）
- [Rust API Guidelines - Caller decides where to copy and place data (`C-CALLER-CONTROL`)](https://rust-lang.github.io/api-guidelines/flexibility.html)（`OFFICIAL`）
- [`std::marker::Copy` 文档](https://doc.rust-lang.org/std/marker/trait.Copy.html)（`STD`）
- [Rust Compiler Error Index - E0382](https://doc.rust-lang.org/error_codes/E0382.html)（`OFFICIAL` / `LANG`）

---

### RS-OWN-002：根据真实读写需求组织借用范围，避免不必要的借用冲突

- **规则 ID**：`RS-OWN-002`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`编译诊断`、`人工评审`
- **验证入口**：`fixtures/ownership/ok_borrow_then_update/`、`fixtures/ownership/err_conflicting_borrow/`、`examples/label-catalog/tests/ownership.rs`、`python -B scripts/verify.py --diagnostics`
- **自动化覆盖**：`E0502` 共享/可变借用冲突精确错误码、目标身份与 primary span 诊断正反对照
- **自动化边界**：在固定开发工具链 `1.100.1` 下，`rustc` 能精确拒绝同一数据的共享/独占借用冲突（如 `E0502`）或多重可变借用冲突（如 `E0499`）；但编译器无法自动判断开发者为绕开报错而引入的 `.clone()` 是否合理、业务是否真正需要旧状态快照，或 `RefCell` / `Arc` / `Mutex` 包装是否契合真实架构需求，这些权衡必须由人工评审把关。

#### 要求

1. 遵守 Rust 对同一数据的借用别名规则：在同一借用有效区间内，允许多个共享借用（`&T`），或至多一个独占可变借用（`&mut T`），不得让共享借用与可变借用（或多个可变借用）在仍被使用的区间内重叠。
2. 正确区分“对同一路径的冲突借用”与“对独立数据或结构体互不相交字段的借用”：对结构体的不同独立字段分别借用（如 `&mut state.a` 与 `&state.b`），或对完全独立变量的借用并不冲突；不得误以为任意可变借用会排斥无关数据的读写。
3. 理解借用有效范围与词法作用域的区别，并严格区分**借用结束**与**拥有所有权数据的析构**：
   - 在非词法生命周期（NLL）分析下，许多借用的有效范围不必延续到外层花括号结束，可在确认不再后续使用后提前结束；但**不得将 NLL 简化成“任何借用都严格在最后一行引用代码处结束”**（复杂控制流分支、循环、以及实现 `Drop` 的类型在析构时对内部借用的访问都可能延长借用检查区间）；
   - **借用结束不等于变量析构**：拥有所有权的局部变量与临时值仍按照 Rust Reference 定义的 **drop scope** 在离开词法作用域时逆序执行 `Drop`，而非在最后一次读取语句后立即释放。
4. 遇到读写冲突时，优先按“读取阶段 -> 提取必要结果 -> 更新阶段”重组数据流：在完成最后一次必要读取并提取独立结果值（如长度、布尔判断、索引或目标键）后，再对原始数据发起可变借用；合理利用局部变量、较小代码块或拆分辅助函数缩小借用区间。
5. 禁止仅为消除借用检查报错而机械 `.clone()` 整个对象，也禁止未经设计论证便机械套用 `RefCell`、`Arc`、`Mutex` 把编译期借用问题转移为运行期开销或运行期 panic 风险。

#### 理由

许多 `E0502` / `E0499` 报错并非业务逻辑真的需要“边读旧引用边改底层缓冲”，而是共享视图的使用位置跨越了更新语句。通过先完成只读观察再执行原地修改，既能零额外分配地通过编译期检查，又能让“先读后写”的状态迁移更清晰；盲目整对象克隆或引入内部可变性包装不仅增加维护负担，还可能掩盖本应明确的状态边界。

#### 正例

【工程实证】（固定开发链正向编译对照）先通过共享切片读取必要长度并得到独立的 `usize` 结果，在共享借用不再使用后再清空并写入新内容（对应 [`fixtures/ownership/ok_borrow_then_update/src/lib.rs`](./fixtures/ownership/ok_borrow_then_update/src/lib.rs)，以及 [`examples/label-catalog/tests/ownership.rs`](./examples/label-catalog/tests/ownership.rs) 中的先查询后更新用例）：

```rust
pub fn inspect_then_replace(label: &mut String, replacement: &str) -> usize {
    let preview: &str = label.as_str();
    let previous_len = preview.len();
    label.clear();
    label.push_str(replacement);
    previous_len
}
```

#### 反例

【B类·预期编译失败】先取得 `String` 的共享切片引用 `preview`，在后续仍会使用 `preview` 的情况下调用 `label.clear()` 获取可变借用，固定工具链 `1.100.1` 精确报错 `E0502`（对应 [`fixtures/ownership/err_conflicting_borrow/src/lib.rs`](./fixtures/ownership/err_conflicting_borrow/src/lib.rs)）：

```rust
pub fn mutate_while_shared_borrow_active(label: &mut String) -> usize {
    let preview: &str = label.as_str();
    label.clear(); // 编译失败：E0502 (cannot borrow `*label` as mutable because it is also borrowed as immutable)
    preview.len()
}
```

（注：当同一对象同时存在两个活跃的 `&mut` 借用时，同样会触发借用冲突诊断，如 `E0499`；本仓库以典型 `E0502` 夹具作为精确编译门禁。）

#### 例外与边界

- **明确需要旧状态快照**：当业务契约要求在更新之后继续对照或返回更新前的完整文本/结构时，显式复制所需字段或调用独立快照接口（如 `LabelCatalog::snapshot`）是完全合理的（参见 `RS-OWN-005`）。
- **明确需要共享可变状态**：在图结构、单线程回调共享状态或跨线程共享状态等确有需求的架构下，允许经设计评审后引入 `Cell` / `RefCell` / `Mutex` / `RwLock`，并记录清晰的不变量与借用/锁顺序约定。
- **测试与快速原型（`TEST` / `EXAMPLE`）**：在非核心路径测试辅助逻辑中，若局部数据很小且清晰度优先，允许适度复制以避免过度拆分，但不得改变被测业务契约。

#### 参考资料

- [The Rust Programming Language - References and Borrowing](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html)（`OFFICIAL`）
- [The Rust Reference - Destructors & Drop Scopes](https://doc.rust-lang.org/reference/destructors.html)（`LANG` / `OFFICIAL`）
- [The Rust Reference - Expressions](https://doc.rust-lang.org/reference/expressions.html)（`LANG` / `OFFICIAL`）
- [Rust Compiler Error Index - E0502](https://doc.rust-lang.org/error_codes/E0502.html) · [E0499](https://doc.rust-lang.org/error_codes/E0499.html)（`OFFICIAL` / `LANG`）

---

### RS-OWN-003：返回引用必须具有满足有效期要求的数据来源

- **规则 ID**：`RS-OWN-003`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`编译诊断`、`人工评审`
- **验证入口**：`fixtures/ownership/ok_return_owned_or_borrowed/`、`fixtures/ownership/err_return_local_reference/`、`examples/label-catalog/src/lib.rs`、`python -B scripts/verify.py --diagnostics`
- **自动化覆盖**：`E0515` 返回局部变量引用精确错误码、目标身份与 primary span 诊断正反对照
- **自动化边界**：在安全 Rust 中，编译器能够精确拦截返回指向局部即将销毁数据的悬垂引用（如固定工具链 `1.100.1` 下的 `E0515`）；但接口究竟应返回借用视图还是拥有所有权的值、资源归属是否合理，以及是否滥用 `Box::leak` 或全局静态存储来绕开生命周期设计，仍必须通过设计与代码评审把关。

#### 要求

1. 任何函数或方法返回的引用，其指向的数据必须在返回引用的整个可用期间持续有效；严禁尝试返回指向当前函数内部创建且即将随函数返回而销毁的局部 `String`、`Vec<T>` 或临时值的引用。
2. 准确理解生命周期参数的本质：生命周期参数仅用于**向编译器和调用方描述引用之间的有效期关系**，**永远不会延长局部对象的实际存活时间**。
3. 区分两种常见的合法返回路径，根据数据真实归属选择返回类型：
   - **返回来源明确的借用**：数据来自有效输入引用、结构体 `&self` 内部字段、字符串字面量或静态数据时，可返回引用；注意**局部变量中保存了一个来自外部且仍然有效的引用**（例如 `let view = raw.trim(); view`）完全合法，不能将“返回保存在局部变量里的引用”一概误判为非法；
   - **返回拥有所有权的值**：当数据是在当前函数内部新构造、且需要脱离当前函数作用域继续使用时，直接返回 `String`、`Vec<T>` 或其他拥有所有权的类型。
4. 准确区分 `&'static T`、`T: 'static` 与对象实际存活时间：
   - **`&'static T`**：引用类型，表示该引用在程序剩余整个运行期内保持有效（例如字符串字面量 `"default"` 或静态项）；
   - **`T: 'static`**：类型约束（lifetime bound），表示类型 `T` **不包含任何非 `'static` 的借用引用**；拥有所有权的 `String`、`Vec<u8>` 均满足 `T: 'static`，但它们依然可以在任意作用域结束时正常析构，**不代表必须存活到程序退出**。
5. 严禁为逃避生命周期设计而机械添加 `'static` 约束，严禁在普通业务函数中随意使用 `Box::leak` 制造永久内存泄漏来“凑出” `&'static`，亦严禁使用 `unsafe` 绕过引用有效性检查。

#### 理由

函数栈帧结束时，函数内拥有所有权的局部变量（如局部 `String`）会立即执行析构并释放其堆缓冲；若允许将指向该缓冲的引用传出函数，调用方将立即面对悬垂指针与未定义行为。Rust 通过借用检查在编译期拒绝这类返回（`E0515`），工程上则需要开发者在“借用外部已有数据”和“移交新构造数据所有权”之间做出清晰选择，而不是用内存泄漏或错误约束掩盖所有权归属问题。

#### 正例

【工程实证】（固定开发链正向编译对照）返回来源明确的 `&self` 内部字段借用、转发源自外部输入的有效切片，或对新构造数据直接返回拥有所有权的 `String`（对应 [`fixtures/ownership/ok_return_owned_or_borrowed/src/lib.rs`](./fixtures/ownership/ok_return_owned_or_borrowed/src/lib.rs) 与 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs)）：

```rust
pub struct LabelEntry {
    value: String,
}

impl LabelEntry {
    pub fn value(&self) -> &str { &self.value }
}

pub fn forward_borrowed_view(raw: &str) -> &str {
    let local_view: &str = raw.trim();
    local_view
}

pub fn build_owned_label(namespace: &str, name: &str) -> String {
    format!("{namespace}:{name}")
}
```

#### 反例

【B类·预期编译失败】在函数内部构造局部拥有所有权的 `String` 并尝试返回其 `&str` 视图，因 `local` 在函数返回时立即析构，固定开发工具链 `1.100.1` 精确报错 `E0515`（对应 [`fixtures/ownership/err_return_local_reference/src/lib.rs`](./fixtures/ownership/err_return_local_reference/src/lib.rs)）：

```rust
pub fn build_dangling_label<'a>(namespace: &str, name: &str) -> &'a str {
    let local = format!("{namespace}:{name}");
    local.as_str() // 编译失败：E0515 (cannot return value referencing local variable `local`)
}
```

#### 例外与边界

- **编译期字面量与静态数据**：返回字符串字面量（如固定状态名 `"ready"`）或 `static` 项的 `&'static str` 具有合法的静态来源，完全符合本条款。
- **经专门架构评审的进程级只读常量**：在极少数进程全生命周期只初始化一次、数量严格有界且明确不回收的全局元数据场景（如启动期配置表），可使用 `std::sync::OnceLock`（Rust `1.70.0` 稳定）或 `std::sync::LazyLock`（Rust `1.80.0` 稳定）等受控机制；不得将其泛化为处理普通请求或动态数据的常规手段。

#### 参考资料

- [The Rust Programming Language - Validating References with Lifetimes](https://doc.rust-lang.org/book/ch10-03-lifetime-syntax.html)（`OFFICIAL`）
- [The Rust Reference - Lifetime Elision](https://doc.rust-lang.org/reference/lifetime-elision.html)（`LANG` / `OFFICIAL`）
- [The Rust Reference - Destructors](https://doc.rust-lang.org/reference/destructors.html)（`LANG` / `OFFICIAL`）
- [Rust Compiler Error Index - E0515](https://doc.rust-lang.org/error_codes/E0515.html)（`OFFICIAL` / `LANG`）

---

### RS-OWN-004：避免将无关的输入引用与返回值绑定到同一生命周期

- **规则 ID**：`RS-OWN-004`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`编译诊断`、`运行期测试`、`人工评审`
- **验证入口**：`fixtures/ownership/ok_independent_key_lifetime/`、`fixtures/ownership/err_overconstrained_key_lifetime/`、`examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/ownership.rs`、`python -B scripts/verify.py --diagnostics`、`cargo +1.100.1 test --locked -p label-catalog --test ownership`
- **自动化覆盖**：`E0597` 过度绑定生命周期精确诊断正反对照及 `label-catalog::ownership` 独立查询键生命周期解耦测试
- **自动化边界**：编译器能够验证某个具体调用点是否满足已声明的生命周期约束（在固定工具链 `1.100.1` 下，过度绑定接口配合短期临时查询参数会精确触发 `E0597`），集成测试可验证解耦后的短期查询调用真实通过；但**过度约束的函数定义本身是合法 Rust 代码，能够独立通过编译**，编译器无法自动判定一个已可编译的公共 API 是否存在不必要的生命周期耦合，必须由 API 评审与调用场景测试共同把关。

#### 要求

1. 准确理解多参数共享同一生命周期参数 `'a` 的含义：共享 `'a` 表达的是“这些引用与返回值之间存在共同有效期关系”，**既不代表外部实参对象的实际存活时间完全相等，也不会延长任何实参的寿命**。
2. 当返回引用仅来源于 `&self`（或某个特定输入参数），而另一输入参数（如仅用于查表的 `key: &str`）在函数返回后不再被返回引用依赖时，**不得将无关参数与返回值绑定到同一生命周期参数 `'a`**。
3. 善用 Rust 方法的生命周期省略规则（Reference Lifetime Elision Rule 3）：当方法接收者为 `&self` 或 `&mut self` 时，编译器默认将接收者的生命周期赋予所有省略的输出引用，而为其他省略的输入引用分配彼此独立的生命周期参数——因此 `pub fn lookup(&self, key: &str) -> Option<&str>` 自动等价于 `pub fn lookup<'a, 'b>(&'a self, key: &'b str) -> Option<&'a str>`。
4. 保持设计克制，避免走向另一极端：不得将所有显式生命周期标注一概视为冗余或错误；不得机械把确实可能作为返回来源的多个输入强行拆成不同生命周期；不得为了回避生命周期设计而把本应返回只读视图的查询接口一概改成返回克隆后的 `String`。

#### 理由

过度约束的签名（例如 `pub fn lookup<'a>(&'a self, key: &'a str) -> Option<&'a str>`）在定义处完全合法且能通过编译，但其隐含要求“返回视图的有效期不得超过查询参数 `key` 的借用期”。一旦调用方在内部小作用域里动态拼出临时查询键（如 `format!("env-{suffix}")`），并在临时键销毁后继续使用源自长寿命目录对象的返回视图，调用点就会遭遇不必要的 `E0597` 编译失败，显著破坏公共 API 的可用性。

#### 正例

【工程实证】（固定开发链正向编译对照）对比经本仓实测核验的生命周期场景（对应 [`fixtures/ownership/ok_independent_key_lifetime/src/lib.rs`](./fixtures/ownership/ok_independent_key_lifetime/src/lib.rs)、[`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 与 [`examples/label-catalog/tests/ownership.rs`](./examples/label-catalog/tests/ownership.rs)）：

- **场景 A（定义本身可编译）**：仅定义 `OverconstrainedCatalog::lookup<'a>(&'a self, key: &'a str) -> Option<&'a str>` 而不出现短期查询键调用方时，该签名本身完全可以编译通过（已在 `ok_independent_key_lifetime` 中作为对照验证）。
- **场景 C（解耦后编译并运行通过）**：修正签名使返回视图仅绑定 `&self`，调用方可在内部作用域构造并释放临时 `String` 查询键后继续安全读取返回值：

```rust
impl LabelCatalog {
    pub fn lookup(&self, key: &str) -> Option<&str> {
        self.entries.get(key).map(String::as_str)
    }
}

pub fn read_after_temporary_key_drop(catalog: &LabelCatalog, suffix: &str) -> Option<usize> {
    let view = {
        let temp_key = format!("env-{suffix}");
        catalog.lookup(&temp_key)
    };
    view.map(str::len)
}
```

#### 反例

【B类·预期编译失败】**场景 B（过度绑定调用失败）**：目录对象 `catalog` 存活时间长于内部作用域，但在过度约束的 `lookup<'a>(&'a self, key: &'a str) -> Option<&'a str>` 下，临时查询键 `temp_key` 离开内部作用域后继续使用返回视图 `view`，固定开发工具链 `1.100.1` 精确报错 `E0597`（对应 [`fixtures/ownership/err_overconstrained_key_lifetime/src/lib.rs`](./fixtures/ownership/err_overconstrained_key_lifetime/src/lib.rs)）：

```rust
impl OverconstrainedCatalog {
    pub fn lookup<'a>(&'a self, key: &'a str) -> Option<&'a str> {
        self.entries.get(key).map(String::as_str)
    }
}

pub fn measure_lookup_after_key_drop(
    catalog: &OverconstrainedCatalog,
    suffix: &str,
) -> Option<usize> {
    let view = {
        let temp_key = format!("env-{suffix}");
        catalog.lookup(&temp_key) // 编译失败：E0597 (`temp_key` does not live long enough)
    };
    view.map(str::len)
}
```

#### 例外与边界

- **返回值确实可能来源于查询参数或其他输入**：例如 `fn lookup_or_default<'a>(&'a self, key: &str, fallback: &'a str) -> &'a str` 中，返回引用既可能来自 `self` 也可能来自 `fallback`，此时将 `&'a self` 与 `fallback: &'a str` 绑定到共同生命周期 `'a`（而保持 `key: &str` 独立）完全合理。
- **显式标注提升可读性**：在涉及多层泛型、自定义生命周期结构体或 trait 边界的复杂签名中，显式写出彼此独立的 `'a`、`'b`（甚至 `'_`）比过度依赖省略更利于阅读。

#### 参考资料

- [The Rust Programming Language - Validating References with Lifetimes](https://doc.rust-lang.org/book/ch10-03-lifetime-syntax.html)（`OFFICIAL`）
- [The Rust Reference - Lifetime Elision](https://doc.rust-lang.org/reference/lifetime-elision.html)（`LANG` / `OFFICIAL`）
- [Rust Compiler Error Index - E0597](https://doc.rust-lang.org/error_codes/E0597.html)（`OFFICIAL` / `LANG`）

---

### RS-OWN-005：明确 `Clone` 的独立数据与共享句柄语义及其成本

- **规则 ID**：`RS-OWN-005`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/ownership.rs`、`cargo +1.100.1 test --locked -p label-catalog --test ownership`、`cargo +1.100.1 test --locked -p label-catalog --doc`
- **自动化覆盖**：`label-catalog::ownership` 与 `label-catalog` doctest 验证独立快照、`Rc::clone` 及混合派生 `Clone` 共享语义对照
- **自动化边界**：编译器不会区分某次 `.clone()` 在业务上被期望为“独立历史快照”还是“共享句柄”；运行期行为测试（如 `examples/label-catalog/tests/ownership.rs`）与文档测试能够验证已登记场景的快照隔离与共享观测行为，但公共类型是否准确记录 `Clone` 语义、以及热路径中某次复制是否构成真实性能瓶颈，仍需人工 API 评审与实测性能剖析把关。

#### 要求

1. 明确与 `RS-OWN-001` 的分工：`RS-OWN-001` 关注接口是否应借用、移动或持有所有权；本条款关注**发生 `Clone` 之后，调用方究竟得到独立数据副本还是共享句柄**，以及如何理性评估复制成本。
2. 牢记 `Clone` 是显式且由具体类型定义的行为，**并不保证深复制**：
   - **`String`**：克隆会构造独立的拥有所有权的字符串缓冲；
   - **`Vec<T>`**：克隆会建立新的外层元素缓冲并逐元素调用 `T::clone()`，若元素本身是共享句柄（如 `Vec<Rc<T>>` / `Vec<Arc<T>>`），克隆后的新 `Vec` 仍与原 `Vec` 共享底层元素对象；
   - **`Rc<T>` / `Arc<T>`**：克隆仅复制共享指针句柄并递增引用计数，推荐优先书写 `Rc::clone(&x)` / `Arc::clone(&x)` 明确传达“共享句柄”意图；
   - **`#[derive(Clone)]` 结构体**：默认逐字段调用 `Clone`。当结构体包含 `Rc<T>`、`Arc<T>` 等共享句柄字段时，派生 `Clone` 产生的副本仍会继续共享底层对象（参见 [`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 中 `PermitGate` 的文档明示）。
3. 严禁把 `Arc<T>` 的原子引用计数线程安全误扩大为“内部 `T` 自动线程安全”（详见 `RS-CON-001`）。
4. 严格区分业务契约并用真实行为测试验证：当业务需要**独立历史快照**时，提供语义清晰的快照接口（如 `LabelCatalog::snapshot`）并通过“更新源数据后断言快照保持旧值”的运行期测试验证隔离性；当业务需要**共享所有权**时，在文档与命名中明确共享语义。
5. 对 `Clone` 成本做有依据的定性分析，拒绝无依据教条结论（例如“所有 `.clone()` 都很慢”、“所有 `.clone()` 都堆分配”或“`Arc::clone` 永远可忽略”）；热路径优化应以真实剖析数据为依据（参考 Microsoft `M-HOTPATH`、`M-MEM-REUSE`，属 `INDUSTRY` 参考）。

#### 理由

混淆“值深复制”与“共享句柄复制”会导致极隐蔽的语义缺陷：代码能通过 `rustc` 与 Clippy，却在运行期通过原句柄修改共享状态而悄悄污染另一处被当作“历史快照”持有的副本。相反，把 `.clone()` 一律妖魔化又会在真正需要独立快照或跨任务所有权的地方引入晦涩的生命周期纠缠。

#### 正例

【A类·合规样板】通过 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 的 `LabelCatalog::snapshot` 获取独立 `String` 快照，并在 [`examples/label-catalog/tests/ownership.rs`](./examples/label-catalog/tests/ownership.rs) 中验证后续更新后快照保持旧值，以及用 `Rc::clone` 明确表达单线程共享句柄：

```rust
let mut catalog = LabelCatalog::new();
catalog.insert(String::from("channel"), String::from("canary"));

let old_snapshot = catalog.snapshot("channel");
catalog.insert(String::from("channel"), String::from("stable"));

assert_eq!(old_snapshot.as_deref(), Some("canary"));
assert_eq!(catalog.lookup("channel"), Some("stable"));
```

#### 反例

【C类·可编译语义反例】将包含 `Rc<RefCell<String>>` 的派生 `Clone` 结构体误当作独立历史快照使用（完整对照断言见 [`examples/label-catalog/tests/ownership.rs`](./examples/label-catalog/tests/ownership.rs)）：

```rust
use std::cell::RefCell;
use std::rc::Rc;

#[derive(Clone)]
struct SharedLabelSlot {
    value: Rc<RefCell<String>>,
}
// 误将 `slot.clone()` 当作不可变历史快照：修改原 `slot` 后副本也会读到新值。
```

#### 例外与边界

- **合理使用 `Clone` 的典型场景**：保存独立历史快照、构建缓存条目、为 `'static` 异步任务或跨线程共享准备所有权、记录错误上下文。
- **库（`LIB`）与应用程序（`APP`）权衡**：公共库应把是否克隆的选择权留给调用方并在文档中明确 `Clone` 语义；应用非热路径编排可在保证语义正确前提下优先清晰度。

#### 参考资料

- [`std::clone::Clone` 文档](https://doc.rust-lang.org/std/clone/trait.Clone.html) · [`std::rc::Rc`](https://doc.rust-lang.org/std/rc/struct.Rc.html) · [`std::sync::Arc`](https://doc.rust-lang.org/std/sync/struct.Arc.html)（`STD`）
- [Microsoft Pragmatic Rust Guidelines - Performance (`M-HOTPATH`, `M-MEM-REUSE`)](https://microsoft.github.io/rust-guidelines/guidelines/performance/index.html)（`INDUSTRY`）

---

### 第4章 字符串、切片、集合与迭代器

### RS-STR-001：按 UTF-8 字节、标量值与用户可见字符区分字符串切片边界，严禁越界或不合法边界切片

- **规则 ID**：`RS-STR-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections`、`cargo +1.100.1 test --locked -p label-catalog --doc`
- **自动化覆盖**：`label-catalog::text-and-collections` 与 `label-catalog` doctest 验证中文/4 字节 UTF-8 边界安全截断、非法字节边界及空串处理
- **自动化边界**：`label-catalog::text-and-collections` 与 `safe_utf8_prefix` 文档测试在 `1.100.1` 与 `1.85.0` 双工具链上验证了中文多字节、4 字节 Emoji、非法字节索引 `get(0..1) == None` 及 `is_char_boundary` 前缀截取；但业务上是否需要按 Unicode 扩展字素簇（grapheme cluster，须评估外部库如 `unicode-segmentation`）截断展示文本，仍须人工评审。

#### 要求

1. 准确区分文本处理的三个层次，禁止混用：
   - **UTF-8 字节（`str::len()`、`str::bytes()`）**：Rust 字符串的内存与协议长度单位（1 个常用中文字符通常占 3 字节，Emoji 常占 4 字节）；
   - **Unicode 标量值（`str::chars()`）**：`char` 迭代单位，一个标量值对应 1–4 字节；
   - **用户可见字符（扩展字素簇，grapheme cluster）**：如带组合音标或 ZWJ 组合 Emoji 可由多个 `char` 构成，标准库不内置字素簇切分。
2. **严禁对未经边界校验的字节偏移直接执行 `&s[..n]` 切片**：若 `n > s.len()` 或 `n` 落在多字节 UTF-8 字符内部，运行期直接触发 panic。
3. 在可恢复路径上安全切分字符串时，优先使用 `str::get(..n)`（Rust `1.20.0` 稳定）、`str::is_char_boundary(n)`（Rust `1.9.0` 稳定）或 `str::char_indices()`；注意 **`str::floor_char_boundary` 与 `str::ceil_char_boundary` 于 Rust `1.91.0` 稳定，不得用于 `MSRV 1.85.0` 兼容路径**。
4. 处理空字符串 `""`、空白文本与缺失值 `None` 时保留原始业务含义（参见 `RS-ERR-001`），未经契约授权不得隐式 `.trim()` 或大小写折叠。

#### 理由

仅用 ASCII 英文测试的代码在上线后一旦遇到中文、日文或 Emoji，按固定字节数直接 `&raw[..10]` 切片就会立即 panic 打崩请求处理线程；遵循 `is_char_boundary` 与 `get` 契约可彻底消除此类运行期崩溃。

#### 正例

【A类·合规样板】[`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 中的 `safe_utf8_prefix` 使用 `is_char_boundary`（`1.9.0`）与 `get`（`1.20.0`）实现 MSRV `1.85.0` 兼容的无 panic 安全前缀截取，由 [`examples/label-catalog/tests/text-and-collections.rs`](./examples/label-catalog/tests/text-and-collections.rs) 验证中文与 Emoji 边界：

```rust
pub fn safe_utf8_prefix(raw: &str, max_bytes: usize) -> &str {
    if max_bytes >= raw.len() {
        return raw;
    }
    let mut end = max_bytes;
    while end > 0 && !raw.is_char_boundary(end) {
        end -= 1;
    }
    raw.get(..end).unwrap_or_default()
}
```

#### 反例

【D类·局部设计片段】按固定字节长度直接切片中文文本，面对 `"凌霄规范"` 在字节索引 `4` 处触发 panic：

```rust
// 反例：面对多字节 UTF-8 文本在非字符边界处直接切片，运行期必然 panic
pub fn bad_truncate(raw: &str, max_bytes: usize) -> &str {
    if raw.len() <= max_bytes { raw } else { &raw[..max_bytes] }
}
```

#### 例外与边界

- **已静态证明的纯 ASCII 字节边界**：如已通过 `is_ascii()` 校验且满足 `end <= raw.len()`，此时每个字节均为合法字符边界；仍建议优先使用 `get` 避免后续演进打破前置假设。

#### 参考资料

- [The Rust Programming Language - Storing UTF-8 Encoded Text with Strings](https://doc.rust-lang.org/book/ch08-02-strings.html)（`OFFICIAL`）
- [Rust Standard Library - `str::is_char_boundary` & `str::get`](https://doc.rust-lang.org/std/primitive.str.html)（`STD`，`1.9.0` / `1.20.0` 稳定；`floor_char_boundary` 为 `1.91.0` 稳定）

---

### RS-STR-002：在字符串视图与系统原生文本间正确选用 `&str`/`String`/`Cow`/`OsStr`/`Path`

- **规则 ID**：`RS-STR-002`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/retry-config/tests/cli.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p retry-config --test cli`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections`
- **自动化覆盖**：`label-catalog::text-and-collections` 验证 `Cow<'a, str>` 返回借用或拥有值的分支（不计量实际分配次数），`retry-config::cli` 验证 CLI `OsString` 参数解析（含 Unix 条件编译非 UTF-8 用例）
- **自动化边界**：`examples/retry-config/tests/cli.rs` 已编写条件编译的 Windows 孤立 UTF-16 代理项与 Unix 非 UTF-8 字节参数测试，当前已在 Windows（`x86_64-pc-windows-msvc`）实测通过 `args_os()` 无 panic 拦截（Unix 分支待 Linux/macOS 环境实测）；`label-catalog::text-and-collections` 验证了 `Cow<'_, str>` 零分配借用路径；但公共库是否应将路径参数泛化为 `impl AsRef<Path>`（参考 Microsoft `M-IMPL-ASREF`）须结合单态化成本人工评审。

#### 要求

1. 准确区分 UTF-8 文本与操作系统原生字符串：
   - **纯 UTF-8 业务文本**：只读传参用 `&str`，需持有所有权用 `String`，大多数情况无需修改仅少数情况分配时选用 `Cow<'_, str>`；
   - **操作系统路径**：统一使用 `&Path` / `PathBuf`（而非 `String`），避免手工拼接 `/` 或 `\` 造成跨平台路径分隔符与编码缺陷；
   - **命令行参数与环境变量**：当非法编码输入必须被安全拦截而不崩溃时，优先使用 `std::env::args_os()` / `var_os()` 配合 `OsStr::to_str()` 显式处理非 UTF-8 输入（参见 [`examples/retry-config/src/main.rs`](./examples/retry-config/src/main.rs)），避免 `std::env::args()` 在遇到非法编码时直接 panic。
2. 禁止在路径或外部协议参数上滥用 `to_string_lossy()` 静默将非法字节替换成 `U+FFFD` 后当作合法路径或业务标识继续流转（仅允许在纯日志/诊断展示时使用 lossy 文本）。

#### 理由

Unix 文件名是任意非零字节序列，Windows 原生路径是任意 UTF-16 编码单元（可含孤立代理项），两者都不保证合法 UTF-8。正确区分 `str`、`OsStr` 与 `Path`，既能避免 `env::args()` 意外崩溃，又能防止 `to_string_lossy()` 静默篡改文件名或配置键值。

#### 正例

【A类·合规样板】[`examples/retry-config/src/main.rs`](./examples/retry-config/src/main.rs) 使用 `env::args_os()` 读取命令行参数并显式校验 `to_str()`，非 UTF-8 输入返回确定错误码 `2`；[`examples/label-catalog/tests/text-and-collections.rs`](./examples/label-catalog/tests/text-and-collections.rs) 使用 `Cow<'_, str>` 在无需改写时零分配返回借用视图：

```rust
use std::borrow::Cow;

fn normalize_optional_prefix(raw: &str) -> Cow<'_, str> {
    if raw.starts_with("env:") {
        Cow::Borrowed(raw)
    } else {
        Cow::Owned(format!("env:{raw}"))
    }
}
```

#### 反例

【D类·局部设计片段】用 `env::args()` 直接读取不可信参数并在路径上滥用 `to_string_lossy()` 作为持久化路径键：

```rust
// 反例：遇到非 UTF-8 OS 参数时 `args()` 直接 panic；`to_string_lossy` 会把损坏字节悄悄替换成 U+FFFD
fn bad_read_path_key() -> Option<String> {
    let first = std::env::args().nth(1)?;
    let path = std::path::PathBuf::from(first);
    Some(path.to_string_lossy().into_owned())
}
```

#### 例外与边界

- **诊断日志与错误展示**：在仅面向人类排错的错误消息中，可以使用 `path.display()` 安全格式化非 UTF-8 路径，但不得拿格式化后的字符串反向去打开或删除文件。

#### 参考资料

- [Rust Standard Library - `std::ffi::OsStr` & `std::path::Path`](https://doc.rust-lang.org/std/ffi/struct.OsStr.html)（`STD`）
- [Rust Standard Library - `std::borrow::Cow`](https://doc.rust-lang.org/std/borrow/enum.Cow.html)（`STD`）
- [Microsoft Pragmatic Rust Guidelines - Libraries Interoperability (`M-IMPL-ASREF`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/interop/)（`INDUSTRY`）

---

### RS-COL-001：依据查找、有序性、确定性输出与容量特征选择 `Vec`/`HashMap`/`BTreeMap`/`HashSet`

- **规则 ID**：`RS-COL-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections`
- **自动化覆盖**：`label-catalog::text-and-collections` 验证 `BTreeMap` 确定性有序输出、重复键更新与 `Vec` 常规集合契约
- **自动化边界**：`label-catalog::text-and-collections` 验证了 `BTreeMap` 的确定性字典序迭代与重复键覆盖返回旧值语义；但具体业务场景在 `Vec`、`HashMap`、`BTreeMap` 间的访问模式与内存局部性权衡仍须结合规模与剖析由人工评审。

#### 要求

1. 按访问模式与输出契约选择标准库集合：
   - **`Vec<T>` / 切片 `&[T]`**：默认首选的连续序列容器；元素极少（如几个或十几个键值）且仅线性查找时，紧凑 `Vec` 往往具有更佳缓存局部性；
   - **`HashMap<K, V>` / `HashSet<T>`**：需要均摊 $O(1)$ 哈希查找且**不依赖遍历顺序**时选用；注意标准库默认使用随机化哈希种子（防范 HashDoS），**严禁把 `HashMap`/`HashSet` 的遍历顺序当作稳定契约用于序列化、签名原文、快照比较或稳定输出**；
   - **`BTreeMap<K, V>` / `BTreeSet<T>`**：需要有序遍历、范围查询（`range`）或**跨运行确定性输出**（例如配置导出、标签目录、稳定 JSON/文本序列化，参见 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs)）时选用。
2. 明确处理重复键语义：插入映射时若业务不允许静默覆盖既有键，必须使用 `entry(k)` 区分 `Occupied` / `Vacant` 或检查 `insert` 返回的 `Option<V>`，不得忽略 `insert` 返回值掩盖冲突。
3. 已知集合目标容量时优先使用 `Vec::with_capacity` / `HashMap::with_capacity`（同时对来自外部输入的容量数值施加合理上限校验，避免恶意大数字触发 OOM 分配）；避免在循环内对 `Vec` 反复从头部 `remove(0)` / `insert(0, x)`（改用 `VecDeque`）。

#### 理由

依赖 `HashMap` 迭代顺序会在不同进程甚至同一进程的不同实例间产生非确定性输出，造成签名验签失败、快照测试偶发抖动与配置文件 diff 噪音；忽略重复键覆盖则会悄然丢失先前的业务记录。

#### 正例

【A类·合规样板】[`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 采用 `BTreeMap<String, String>` 保证目录遍历顺序跨运行确定，且 `insert` 明确返回被替换的旧值 `Option<String>`（测试见 [`examples/label-catalog/tests/text-and-collections.rs`](./examples/label-catalog/tests/text-and-collections.rs)）：

```rust
let mut catalog = LabelCatalog::new();
catalog.insert(String::from("z_region"), String::from("cn"));
catalog.insert(String::from("a_env"), String::from("dev"));
let replaced = catalog.insert(String::from("a_env"), String::from("prod"));
assert_eq!(replaced, Some(String::from("dev")));
// 遍历输出始终稳定为 [("a_env", "prod"), ("z_region", "cn")]
```

#### 反例

【D类·局部设计片段】直接遍历 `HashMap` 拼接签名原文，导致每次运行产生不同顺序：

```rust
use std::collections::HashMap;

// 反例：HashMap 遍历顺序跨进程随机，严禁直接作为签名或确定性序列化输入
fn bad_canonical_payload(fields: &HashMap<String, String>) -> String {
    fields.iter().map(|(k, v)| format!("{k}={v}")).collect::<Vec<_>>().join("&")
}
```

#### 例外与边界

- **对内无顺序要求的纯内存查找表**：若仅按 key 查询、输出前显式排序或输出格式本身无顺序契约，使用 `HashMap` 完全合理。

#### 参考资料

- [Rust Standard Library - `std::collections` (When to use which collection)](https://doc.rust-lang.org/std/collections/index.html)（`STD` / `OFFICIAL`）

---

### RS-ITER-001：正确选用 `iter`/`iter_mut`/`into_iter` 并避免不必要的中间集合分配

- **规则 ID**：`RS-ITER-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections`
- **自动化覆盖**：`label-catalog::text-and-collections` 验证 `iter`/`iter_mut`/`into_iter` 三态遍历、短路求值与单次借用语义
- **自动化边界**：`label-catalog::text-and-collections` 验证了 `iter`、`iter_mut`、`into_iter` 的所有权语义及惰性 `find` 短路行为；但是否存在可消除的中间 `.collect::<Vec<_>>()` 或不合理的迭代器嵌套，仍须代码评审把关。

#### 要求

1. 依据所有权需求精确选择迭代方式：
   - 仅读取元素用 `.iter()`（或 `for x in &collection`），产出 `&T`；
   - 原地修改元素用 `.iter_mut()`（或 `for x in &mut collection`），产出 `&mut T`；
   - 转移元素所有权到新容器时用 `.into_iter()`（或 `for x in collection`），产出 `T`，避免先 `.iter().cloned()` 再丢弃原集合的冗余克隆。
2. 善用迭代器惰性与短路组合子（如 `find`、`any`、`all`、`take`、`try_fold`），避免为只取首元素或统计总数而先 `.collect::<Vec<_>>()` 构造整份中间集合。
3. **禁止在懒惰迭代器适配器（如 `map`、`filter`）内部塞入关键业务副作用而不消费该迭代器**；需要执行副作用时应使用显式 `for` 循环或明确文档化的终结消费者，确保控制流意图一目了然。

#### 理由

在长管道中反复 `.collect::<Vec<_>>().into_iter()` 会制造不必要的堆分配并失去惰性短路优势；而把带副作用的操作藏在未消费或提前短路的 `map` 闭包里，则会导致关键逻辑神秘跳过。

#### 正例

【A类·合规样板】[`examples/label-catalog/tests/text-and-collections.rs`](./examples/label-catalog/tests/text-and-collections.rs) 中直接借用求和、原地修改、惰性短路查找及消费转移构造 `BTreeMap`，全程无多余中间 `Vec` 或冗余克隆：

```rust
let total_bytes: usize = items.iter().map(String::len).sum();
for item in &mut items {
    item.make_ascii_uppercase();
}
let indexed: BTreeMap<usize, String> = items.into_iter().enumerate().collect();
```

#### 反例

【D类·局部设计片段】为查找第一个匹配项先全量克隆并收集为中间 `Vec`，既浪费分配又丧失短路：

```rust
// 反例：先全量 filter + cloned + collect，只为了取第一个元素
fn bad_first_match(items: &[String]) -> Option<String> {
    let matched: Vec<String> = items.iter().filter(|s| s.starts_with('B')).cloned().collect();
    matched.into_iter().next()
}
```

#### 例外与边界

- **必须先解除借用再修改同一集合**：若需基于原集合快照执行多步重排或避免借用冲突，显式收集所需索引或轻量键集合属于合理设计。

#### 参考资料

- [The Rust Programming Language - Processing a Series of Items with Iterators](https://doc.rust-lang.org/book/ch13-02-iterators.html)（`OFFICIAL`）
- [Rust Standard Library - `std::iter::Iterator`](https://doc.rust-lang.org/std/iter/trait.Iterator.html)（`STD`）

---

### RS-ITER-002：依据可读性与实测剖析权衡迭代器链与显式循环，不做无依据性能断言

- **规则 ID**：`RS-ITER-002`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`IMPL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：包含多层嵌套组合子或复杂错误处理/提前返回的迭代器链与循环代码；判定条件：需要早退 `?`、多状态累加或跨分支跳转时优先采用可读的显式 `for` 循环，代码注释与评审结论不得出现未经基准测量支撑的“迭代器一定更快/更慢”断言；提交证据：评审意见确认表达清晰，涉及性能改写时附真实基准证据。
- **自动化边界**：本条为纯人工评审规则；可读性权衡及特定优化器生成指令的实测差异不能由静态规则自动裁定。

#### 要求

1. 当数据变换简洁线性（如 `filter` -> `map` -> `sum` / `collect`）时优先使用迭代器链；当逻辑涉及多个可变累加器、复杂提前返回、多路 `Result` 错误处理或跨步索引时，**优先使用清晰直观的 `for` 循环**，不要为了显得“函数式”强行堆砌难以调试的 `try_fold` / `flat_map` 嵌套。
2. **禁止无依据宣称“迭代器一定快于 `for` 循环”或“手写索引循环一定快于迭代器”**：两者在优化构建下的最终机器码受 LLVM 内联、边界检查消除、别名信息及具体迭代适配器复杂度影响（`IMPL`），性能取舍必须依据目标平台与真实数据的基准测试（参见第 20 章）。

#### 理由

盲目追求冗长迭代器链会显著降低故障排查与错误处理的可读性，同时过深的泛型适配器类型也可能增加编译时间与调试栈深度；而无测量依据的教条性能争论只会消耗评审精力。

#### 正例

【D类·局部设计片段】涉及多项校验、提前错误返回与双状态更新时，使用清晰直观的 `for` 循环：

```rust
fn accumulate_checked(deltas: &[i64]) -> Result<u64, &'static str> {
    let mut total: u64 = 0;
    for &delta in deltas {
        let non_neg = u64::try_from(delta).map_err(|_| "negative delta")?;
        total = total.checked_add(non_neg).ok_or("overflow")?;
    }
    Ok(total)
}
```

#### 反例

【D类·局部设计片段】在包含多层错误转换与状态更新的场景里强行塞入深层 `try_fold`，损害可读性且无实测收益：

```rust
// 反例：可读性差、错误映射层层嵌套，不如显式 for 循环直观
fn bad_overly_clever(deltas: &[i64]) -> Result<u64, &'static str> {
    deltas.iter().try_fold(0u64, |acc, &d| {
        u64::try_from(d)
            .map_err(|_| "negative delta")
            .and_then(|v| acc.checked_add(v).ok_or("overflow"))
    })
}
```

#### 例外与边界

- **热路径实测差异**：若在目标平台实测确认迭代器切块（`chunks_exact`）或显式循环能消除关键边界检查并带来显著可复现收益，保留基准对比数据并加注释即可采用更优实现。

#### 参考资料

- [The Rust Programming Language - Comparing Performance: Loops vs. Iterators](https://doc.rust-lang.org/book/ch13-04-performance.html)（`OFFICIAL`）

---

## 第二篇 类型与抽象设计

### 第5章 结构体、枚举与模式匹配

### RS-TYPE-001：通过构造器与领域类型在边界内保证合法状态与核心不变量

- **规则 ID**：`RS-TYPE-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`examples/retry-config/src/lib.rs`、`examples/quota-ledger/src/lib.rs`、`cargo +1.100.1 test --locked -p retry-config --test contract`、`cargo +1.100.1 test --locked -p retry-config --doc`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked -p quota-ledger --doc`
- **自动化覆盖**：`retry-config` 与 `quota-ledger` 的集成测试与 doctest 验证 `RetryCount`/`RetryConfig`/`ByteCount`/`QuotaLedger` 入口构造校验与不变量守护
- **自动化边界**：`retry-config`（`contract` 与 `--doc`）与 `quota-ledger`（`numeric-conversion`、`numeric-overflow` 与 `--doc`）分别验证了 `RetryCount(0..=10)` 与 `QuotaLedger(0 <= used <= limit)` 的边界守恒；但哪些字段值得建模为受验证类型、是否需要 Builder（如多可选参数配置）仍须设计与人工评审判断。

#### 要求

1. 对存在明确取值区间或字段间不变量的领域模型，通过**私有字段 + 校验构造器（`new` / `TryFrom`）**在构造入口完成校验，使非法状态在模块边界内无法表示。
2. 校验与领域不变量维护收口在类型自身方法上，避免在业务调用点散落重复的 `if retries > 10` 防御判断。
3. 当类型构造包含多个可选参数或跨字段配置项时，优先评估具名配置结构体或 Builder 模式（参考 Microsoft `M-INIT-BUILDER`，属 `INDUSTRY` 参考），避免长串位置参数降低可读性。
4. 保持克制：对无额外不变量的普通内部中间值，不必为了形式机械包装过多层 newtype。

#### 理由

把校验前移到受封装的构造器后，下游所有接收 `RetryCount` 的函数都不必再重复怀疑它是否越界；私有字段也彻底阻止了调用方绕过状态迁移逻辑直接篡改内部状态。

#### 正例

【A类·合规样板】[`examples/retry-config/src/lib.rs`](./examples/retry-config/src/lib.rs) 中 `RetryCount` 隐藏内部 `u8`，通过 `try_from_u8`、`TryFrom<u8>` 与 `parse_retry_count` 严格守护 `0..=MAX_RETRIES`（`0..=10`）范围：

```rust
pub const MAX_RETRIES: u8 = 10;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct RetryCount(u8);

impl RetryCount {
    pub const fn try_from_u8(value: u8) -> Result<Self, RetryConfigError> {
        if value > MAX_RETRIES {
            return Err(RetryConfigError::OutOfRange);
        }
        Ok(Self(value))
    }
}

impl TryFrom<u8> for RetryCount {
    type Error = RetryConfigError;

    fn try_from(value: u8) -> Result<Self, Self::Error> {
        Self::try_from_u8(value)
    }
}
```

#### 反例

【D类·局部设计片段】把关键业务不变量暴露为裸 `pub` 字段，迫使每个消费者重复防御且极易在重构时漏检：

```rust
pub struct BadRetryConfig {
    pub max_retries: u8, // 反例：任何代码都可直接写入 255，破坏 0..=10 业务不变量
}
```

#### 例外与边界

- **纯反序列化 DTO**：在边界入口使用全 `pub` 字段的 DTO 承载原始载荷，随后在显式 `TryInto<DomainModel>` 转换层验证并构造合法领域类型（参见 `RS-WEB-001`）。

#### 参考资料

- [Microsoft Pragmatic Rust Guidelines - Libraries Resilience (`M-STRONG-TYPES`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/resilience/#M-STRONG-TYPES)（`INDUSTRY`）
- [Microsoft Pragmatic Rust Guidelines - Libraries UX (`M-INIT-BUILDER`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/ux/#M-INIT-BUILDER)（`INDUSTRY`）

---

### RS-TYPE-002：使用枚举表达互斥状态而非易出错的多布尔字段组合

- **规则 ID**：`RS-TYPE-002`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：领域状态机结构体、任务/连接/订单生命周期模型与函数参数列表；判定条件：互斥状态及其专属关联数据应以代数枚举（`enum`）表达，不存在可同时为 `true` 却语义冲突的多布尔字段组合或无语义的 `Option` 联动字段；提交证据：评审意见确认状态迁移覆盖全部合法变体且非法组合不可构造。
- **自动化边界**：本条为纯人工评审规则；编译器无法判定结构体中的多个 `bool` 或 `Option` 字段在业务领域上是否互斥。

#### 要求

1. 当一个实体在任一时刻只能处于若干互斥状态之一（例如 `Pending`、`Running { worker_id }`、`Completed { summary }`、`Failed { reason }`），必须优先使用带负载数据的 `enum` 建模，而不是用多个 `bool`（如 `is_started`、`is_finished`、`is_failed`）加多个 `Option<T>` 拼凑。
2. 将仅在特定状态下存在的数据直接放进对应枚举变体中，避免在其他状态下留存必须手工判空的 `Option` 字段。
3. 公开函数的行为切换参数避免使用含义模糊的连续 `bool` 参数（例如 `connect(true, false)`），改用语义清晰的二元枚举（如 `TlsMode::Required` / `TlsMode::Disabled`）。

#### 理由

三个布尔字段在类型系统里允许 $2^3 = 8$ 种组合，即使业务上只有 3 种合法状态；使用 Rust 枚举可以把“互斥状态 + 专属载荷”绑定在编译期类型里，新增状态时编译器会立即标出所有需要处理的 `match` 分支。

#### 正例

【D类·局部设计片段】用带载荷的枚举精确表达互斥生命周期状态：

```rust
pub enum JobState {
    Queued,
    Running { worker_id: u64, attempt: u8 },
    Completed { bytes_processed: u64 },
    Failed { code: &'static str },
}
```

#### 反例

【D类·局部设计片段】多布尔标志与散落的 `Option` 允许同时出现 `is_completed = true` 且 `is_failed = true` 等矛盾状态：

```rust
pub struct BadJobState {
    pub is_running: bool,
    pub is_completed: bool,
    pub is_failed: bool,
    pub worker_id: Option<u64>,
    pub error_code: Option<&'static str>,
}
```

#### 例外与边界

- **独立正交的位标志集合**：当多个开关在业务上确实彼此独立、允许任意组合（如文件打开权限读/写/追加）时，使用独立命名布尔字段或显式位标志结构体完全合理。

#### 参考资料

- [The Rust Programming Language - Enums and Pattern Matching](https://doc.rust-lang.org/book/ch06-00-enums.html)（`OFFICIAL`）

---

### RS-TYPE-003：善用穷尽模式匹配，审慎使用 `_` 通配分支以免掩盖新增变体

- **规则 ID**：`RS-TYPE-003`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：对领域枚举、错误分类枚举及状态枚举执行的 `match` 表达式；判定条件：同一 crate 内部或封闭枚举的关键分支逻辑原则上显式穷尽列举变体，不随意以 `_ => ...` 吞并未来新增变体；若确需通配，须说明兜底语义对未知未来变体安全；提交证据：代码评审确认新增枚举变体不会被错误落入静默兜底路径。
- **自动化边界**：本条为纯人工评审规则；`rustc` 仅检查匹配是否穷尽，无法判断作者写下的 `_ =>` 是有意兜底还是偷懒掩盖了未来新增变体。

#### 要求

1. 对本 crate 定义的状态枚举、领域错误枚举或指令枚举执行关键业务分派时，**优先显式穷尽列出全部变体**，让编译器在未来新增变体时自动指出所有待更新的处理点。
2. 仅当存在明确的“其余所有情形采用同一安全行为”契约（或匹配来自外部 crate 的 `#[non_exhaustive]` 枚举、整数值域等开放集合）时，才使用 `_ =>` 通配分支；禁止在错误映射或权限判断中写 `_ => Ok(())` 等危险兜底。
3. 当只需处理单一关注变体（例如仅关心 `Some(v)` 或某特定错误）时，优先使用语义更直接的 `if let` 或 `let ... else`，避免冗长的 `match` + `_ => ()`。

#### 理由

穷尽性检查是 Rust 枚举最核心的工程红利之一；在封闭枚举上随手写 `_ =>` 会把编译期安全网降级为运行期静默漏分支。

#### 正例

【A类·合规样板】[`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 中 `QuotaError` 的 `Display` 实现显式穷尽全部 6 个变体，未来新增错误类型时编译器会强制提醒补充格式化逻辑：

```rust
match self {
    Self::NegativeByteCount => f.write_str("byte count must not be negative"),
    Self::ByteCountOutOfRange => f.write_str("byte count exceeds u64 range"),
    Self::PlatformLengthOverflow => f.write_str("byte count exceeds target platform usize length"),
    Self::ArithmeticOverflow => f.write_str("byte usage calculation overflowed u64"),
    Self::QuotaExceeded { attempted_used, limit } => {
        write!(f, "quota exceeded: attempted usage {attempted_used} exceeds limit {limit}")
    }
    Self::ZeroChunkSize => f.write_str("chunk size must be greater than zero"),
}
```

#### 反例

【D类·局部设计片段】在权限或状态流转判断中用 `_ => true` 兜底，未来新增 `Suspended` 或 `Revoked` 状态时静默放行：

```rust
enum AccountStatus { Active, Frozen, Closed }

// 反例：若后续新增 `Suspended` 变体，通配分支会错误放行访问
fn bad_can_login(status: AccountStatus) -> bool {
    match status {
        AccountStatus::Frozen | AccountStatus::Closed => false,
        _ => true,
    }
}
```

#### 例外与边界

- **跨 crate `#[non_exhaustive]` 枚举与数值/字符串匹配**：语言要求必须提供通配兜底，此时应在通配分支中采取保守拒绝或显式记录未知变体，严禁默认成功放行。

#### 参考资料

- [The Rust Reference - `match` Expressions & Exhaustiveness](https://doc.rust-lang.org/reference/expressions/match-expr.html)（`LANG` / `OFFICIAL`）

---

### RS-TYPE-004：理性评估 `#[non_exhaustive]` 在公开结构体与枚举演进中的跨 crate 边界

- **规则 ID**：`RS-TYPE-004`
- **约束等级**：【参考】
- **适用场景**：`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：公共库对外导出的 `pub struct` 与 `pub enum` 及其 `#[non_exhaustive]` 标注；判定条件：标注前已评估外部调用方是否需要穷尽匹配或结构体字面量构造、未来是否存在向后兼容新增字段/变体的演进预期；提交证据：API 设计评审说明标注或不标注的 SemVer 权衡理由。
- **自动化边界**：本条为纯人工评审规则；`rustc` 按规则执行 `#[non_exhaustive]` 语义，但无法代替维护者做公共库演进决策。

#### 要求

1. 准确理解 `#[non_exhaustive]` 的语言规则（Rust Reference `LANG`）：
   - **仅作用于定义该类型的 crate 之外**：在定义 crate 内部仍可穷尽匹配与直接构造结构体字面量；在外部 crate 中，匹配枚举必须包含通配分支，构造或解构 `#[non_exhaustive]` 结构体禁止使用完整字段字面量（必须通过构造器并配合 `..` 省略模式）；
   - **注意 crate 边界**：同一仓库或同一 Package 内的 `src/lib.rs`、`src/main.rs` 与 `tests/*.rs` 分别属于不同 crate。
2. 对面向外部未知调用方、预期在次版本中新增错误原因或配置选项的公开库枚举/结构体，主动评估 `#[non_exhaustive]`（或采用私有字段 + 构造器/方法封装）；对语义封闭、希望下游在新增变体时明确感知破坏的内部共享枚举，不要机械添加 `#[non_exhaustive]`。

#### 理由

不加保护地公开全部字段或开放枚举，会让公共库后续每新增一个配置字段或错误变体都成为 SemVer 破坏性变更；相反，对小而封闭的领域枚举盲目加上 `#[non_exhaustive]` 又会剥夺下游编译期穷尽校验能力。

#### 正例

【D类·局部设计片段】面向外部生态长期演进的公开选项结构体使用 `#[non_exhaustive]` 并提供构造器：

```rust
#[non_exhaustive]
#[derive(Debug, Clone)]
pub struct ClientOptions {
    pub connect_timeout_ms: u64,
}

impl ClientOptions {
    pub const fn new(connect_timeout_ms: u64) -> Self {
        Self { connect_timeout_ms }
    }
}
```

#### 反例

【D类·局部设计片段】为外部长期演进的配置结构体直接公开全部字段且不提供构造器、不加保护，后续新增一个可选字段即导致所有外部字面量构造编译失败：

```rust
// 若作为公共库 1.0 API 发布，未来新增 `read_timeout_ms: u64` 将成为 SemVer 破坏性变更
pub struct PublicClientConfig {
    pub endpoint: String,
    pub connect_timeout_ms: u64,
}
```

#### 例外与边界

- **数学上封闭的固定集合**：如 `Ordering`（`Less`/`Equal`/`Greater`）、二维方向或固定协议版本枚举，明确不应加 `#[non_exhaustive]`。

#### 参考资料

- [The Rust Reference 1.100.1 - The `non_exhaustive` Attribute](https://doc.rust-lang.org/1.100.1/reference/attributes/type_system.html)（`LANG` / `OFFICIAL`）
- [Cargo Reference - SemVer Compatibility](https://doc.rust-lang.org/cargo/reference/semver.html)（`OFFICIAL`）

---

### 第6章 Trait、泛型、关联类型与抽象

### RS-TRAIT-001：核心固有能力优先定义为固有方法，仅在多态或标准互操作时引入 Trait

- **规则 ID**：`RS-TRAIT-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：新增 `pub trait` 定义及只有一个具体实现类型的抽象层；判定条件：每个自定义 Trait 均存在明确的多态扩展点、测试替身边界或标准库互操作需求，核心类型的主要操作不强制调用方额外导入私有/自定义 Trait 才能调用；提交证据：评审记录说明引入 Trait 的具体扩展方或消费边界。
- **自动化边界**：本条为纯人工评审规则；静态工具无法判断一个单实现 Trait 是合理的可替换边界还是多余抽象。

#### 要求

1. 类型的核心操作应优先作为**固有方法（inherent methods，`impl MyType`）**暴露（参考 Microsoft `M-ESSENTIAL-FN-INHERENT`，属 `INDUSTRY` 参考），调用方无需额外 `use some_mod::MyTypeExt;` 即可使用。
2. 仅在满足以下任一真实需求时定义自定义 Trait：
   - 存在多个真实实现（或明确需要对外开放扩展实现）；
   - 确需将外部 I/O、时钟或网络依赖隔离为可替换测试边界（参考 Microsoft `M-MOCKABLE-SYSCALLS`）；
   - 实现标准库或生态互操作契约（如 `Display`、`Error`、`From`/`TryFrom`、`Iterator`、`AsRef`）。
3. 禁止照搬面向接口编程习惯为每个业务结构体机械配对 `FooService` Trait + `FooServiceImpl` 单一实现。

#### 理由

在 Rust 中，调用 Trait 方法要求该 Trait 位于当前作用域内；将核心功能藏在无必要的新 Trait 里不仅恶化调用体验，还会引入额外的泛型参数传染与孤儿规则约束。

#### 正例

【A类·合规样板】[`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 将核心操作 `record_usage`、`remaining` 定义为 `QuotaLedger` 的固有方法，同时为标准互操作实现 `From`、`TryFrom`、`Display`、`Error`。

#### 反例

【D类·局部设计片段】只有一个实现且无多态或隔离需求，却机械套一层 `LedgerOps` Trait，迫使所有调用方额外导入 Trait：

```rust
// 反例：无多态或外部隔离需求却将核心方法隐藏在单实现 Trait 后
pub trait QuotaLedgerOps {
    fn used_bytes(&self) -> u64;
}
```

#### 例外与边界

- **扩展 Trait（Extension Trait）**：在孤儿规则下为外部 crate 类型补充便捷方法时，定义命名清晰的 `*Ext` Trait 是标准 Rust 惯用法。

#### 参考资料

- [Microsoft Pragmatic Rust Guidelines - Libraries UX (`M-ESSENTIAL-FN-INHERENT`, `M-DI-HIERARCHY`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/ux/)（`INDUSTRY`）

---

### RS-TRAIT-002：根据分发需求、对象安全（dyn compatibility）与编译成本在泛型、`impl Trait` 与 `dyn Trait` 间权衡

- **规则 ID**：`RS-TRAIT-002`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：公共接口中的泛型约束、关联类型、`impl Trait` 返回值与 `dyn Trait` 对象设计；判定条件：明确单一输出类型关系优先用关联类型而非冗余类型参数，确需异构集合/运行期插件切换或降低单态化膨胀时选用满足 dyn compatibility 的 `dyn Trait`，不误用 `impl Trait` 隐藏调用方必需的显式 turbofish 参数；提交证据：API 设计评审说明静态分发与动态分发取舍。
- **自动化边界**：本条为纯人工评审规则；`rustc` 会拒绝非 dyn-compatible Trait 转为 `dyn Trait`，但无法判断静态与动态分发对当前工程编译时长和扩展性的最优权衡。

#### 要求

1. **优先具体类型 -> 再静态泛型 -> 最后动态分发（`dyn Trait`）**（参考 Microsoft `M-DI-HIERARCHY`）：若函数只处理一种固定类型，直接使用具体类型最简单清晰。
2. **泛型参数 vs 关联类型**：当一个实现类型只对应唯一的输出/元素类型（如 `Iterator::Item`）时使用关联类型，避免调用方在每处重复指定冗余类型参数；仅当同一实现类型需针对多种类型参数分别实现同一 Trait（如 `From<u32>` 与 `From<u64>`）时才使用泛型参数。
3. **关注 `dyn compatibility`（对象安全，Rust Reference `items.traits.dyn-compatible`）**：计划作为 `dyn Trait` 使用的 Trait，必须避免要求 `Self: Sized`、含泛型方法、返回裸 `Self` 或含关联常量（非动态分发辅助方法可加 `where Self: Sized` 豁免）。
4. **审慎使用参数位与返回位 `impl Trait`**：
   - 参数位 `impl AsRef<str>` 简洁，但会阻止调用方通过 turbofish（`foo::<Type>()`）显式指定类型参数；
   - 返回位 `impl Iterator<Item = ...>`（如 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 的 `LabelCatalog::iter`）可隐藏复杂内部迭代器类型且允许未来无破坏替换底层容器，同时注意 Edition 2024 中 RPIT 捕获规则（`use<...>` 精确捕获）对生命周期的影响。

#### 理由

在公共库中草率选择静态或动态分发往往难以事后无破坏更改：过度静态泛化会引发编译时间激增与代码膨胀，而忽略 dyn compatibility 设计则会导致调用方无法在异构集合或配置驱动路由中存放 `Box<dyn Trait>`。

#### 正例

【A类·合规样板】[`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 中 `LabelCatalog::iter` 返回 `impl Iterator<Item = (&str, &str)>`，既隐藏内部 `BTreeMap` 迭代器细节，又保持零装箱静态分发：

```rust
pub fn iter(&self) -> impl Iterator<Item = (&str, &str)> {
    self.entries
        .iter()
        .map(|(key, value)| (key.as_str(), value.as_str()))
}
```

#### 反例

【D类·局部设计片段】为计划放入 `Vec<Box<dyn Codec>>` 异构注册表的 Trait 添加未加 `where Self: Sized` 约束的泛型方法，导致整个 Trait 失去 dyn compatibility：

```rust
// 反例：泛型方法使 Codec 无法构成 `dyn Codec`
pub trait BadCodec {
    fn encode<W: std::io::Write>(&self, out: &mut W) -> std::io::Result<()>;
}
```

#### 例外与边界

- **非对象安全但无需动态分发的高性能内核 Trait**：如仅用于编译期静态组合的数学运算或迭代器适配器 Trait，完全不必为了 dyn compatibility 牺牲泛型表达力。

#### 参考资料

- [The Rust Reference - Trait Objects & Dyn Compatibility](https://doc.rust-lang.org/reference/items/traits.html)（`LANG` / `OFFICIAL`）
- [The Rust Edition Guide - Rust 2024 RPIT Lifetime Capture Rules](https://doc.rust-lang.org/edition-guide/rust-2024/rpit-lifetime-capture.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Libraries UX (`M-DI-HIERARCHY`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/ux/)（`INDUSTRY`）

---

### RS-TRAIT-003：准确区分 `From`/`TryFrom`/`AsRef`/`Borrow`/`Deref` 职责并遵守孤儿规则与一致性

- **规则 ID**：`RS-TRAIT-003`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/quota-ledger/src/lib.rs`、`examples/quota-ledger/tests/numeric-conversion.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`
- **自动化覆盖**：`quota-ledger::numeric-conversion` 验证 `From`/`TryFrom` 在数值与领域边界的无损与可失败转换语义
- **自动化边界**：`quota-ledger::numeric-conversion` 验证了 `From<u32>` 无损转换与 `TryFrom<i64>`/`TryFrom<u128>` 可失败转换契约；但是否误用 `Deref` 模拟面向对象继承、或 `Borrow` 实现是否违背 `Eq`/`Ord`/`Hash` 一致性契约，仍须人工评审把关。

#### 要求

1. 准确区分标准库五大转换/借用 Trait 的语义契约，不得混用：
   - **`From` / `TryFrom`**：值类型间的无损 / 可失败转换；**优先实现 `From`/`TryFrom`**，自动获得对应的 `Into`/`TryInto` blanket impl；
   - **`AsRef<T>` / `AsMut<T>`**：低成本的引用到引用视图转换（如 `String -> &str`、`PathBuf -> &Path`），不附加哈希/排序一致性要求；
   - **`Borrow<T>`**：比 `AsRef` 更严格——要求借用后的 `&T` 与原类型在 `Eq`、`Ord`、`Hash` 上**语义完全一致**（否则在 `HashMap`/`BTreeMap` 中查表会破坏集合正确性）；
   - **`Deref` / `DerefMut`**：**仅用于智能指针及拥有内部目标视图的容器封装**（如 `Box`、`Arc`、`String`、`Vec`）；**严禁为普通业务结构体或 newtype 滥用 `Deref` 来模拟“面向对象继承”**，以免隐式方法解析污染接口并绕过不变量。
2. 尊重孤儿规则（orphan rule）与 blanket impl 演进风险：不能为外部类型实现外部 Trait 时使用具名 newtype 包装；在公共库中新增宽泛的 `impl<T: MyTrait> OtherTrait for T` 属于高影响 SemVer 变更（可能与下游已有实现冲突）。

#### 理由

把 `Deref` 当成继承语法糖会让一个 `ByteCount` 或 `UserId` 悄悄继承内部整数或字符串的所有修改/算术方法，瞬间击穿强类型封装；而违背 `Borrow` 哈希一致性会让 `HashMap::get` 找不到明明存在的键。

#### 正例

【A类·合规样板】[`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 为 `ByteCount` 实现 `From<u32>`、`From<u64>`、`TryFrom<i64>`、`TryFrom<u128>` 与显式 `as_u64()`，不实现 `Deref<Target = u64>`，避免外部直接绕过检查做未受检整数运算。

#### 反例

【D类·局部设计片段】为业务 newtype 实现 `Deref<Target = String>` 模拟继承，或为忽略大小写的类型错误实现 `Borrow<str>`：

```rust
// 反例：若 CaseInsensitiveKey 的 Eq/Hash 忽略大小写，却实现 Borrow<str>，
// 则与 str 区分大小写的 Hash/Eq 冲突，导致 HashMap/BTreeMap 查找行为错乱！
```

#### 例外与边界

- **明确充当透明智能指针或守卫的封装类型**：如自定义 `MutexGuard` 封装或 `Arc` 变体，其核心职责就是解引用访问内部目标，实现 `Deref` 是合理设计。

#### 参考资料

- [Rust Standard Library - `std::borrow::Borrow`](https://doc.rust-lang.org/std/borrow/trait.Borrow.html) · [`std::ops::Deref`](https://doc.rust-lang.org/std/ops/trait.Deref.html)（`STD`）
- [The Rust Reference - Coherence / Orphan Rules](https://doc.rust-lang.org/reference/items/implementations.html)（`LANG` / `OFFICIAL`）

---

### RS-TRAIT-004：克制泛型单态化与过度抽象，零成本抽象须结合具体条件与测量验证

- **规则 ID**：`RS-TRAIT-004`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`IMPL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：大型泛型函数、多层嵌套泛型包装类型及对外 API 中的泛型边界；判定条件：大函数体中与泛型参数无关的主逻辑提取至非泛型内部函数（防止单态化代码膨胀与编译耗时恶化），抽象层级不超过真实变化维度；提交证据：代码评审确认泛型边界简洁且未因假设中的扩展堆叠多层嵌套抽象。
- **自动化边界**：本条为纯人工评审规则；编译耗时、代码体积与优化后指令开销取决于具体调用图和编译器优化，需结合编译统计与剖析评审。

#### 要求

1. **避免大函数体全量单态化**：若一个接收 `impl AsRef<Path>` 或 `impl Read` 的函数内部包含上百行核心逻辑，应采用“薄泛型外层转调非泛型内部函数”模式（如外层调用 `.as_ref()` 后转发给 `fn open_inner(path: &Path)`），大幅减少重复单态化与编译时间。
2. **不为假设中的未来变体提前堆叠多层嵌套泛型**（参考 Microsoft `M-SIMPLE-ABSTRACTIONS`，`INDUSTRY`）：优先让公共 API 简洁直白，在真正出现第二个变体时再抽取最小抽象。
3. **理性看待“零成本抽象”**：零成本通常指在开启优化（`--release`）、编译器成功内联且不引入额外堆分配/虚表分发时的运行期抽象开销趋近手写代码；它**并不意味着零编译时间成本、零二进制体积成本或在 debug 构建下零开销**。

#### 理由

把数百行业务逻辑直接塞进带 3 个泛型参数的函数中，每增加一种实参组合就会在每个上游 crate 中重新单态化一份机器码，拖慢增量编译并增大指令缓存压力。

#### 正例

【D类·局部设计片段】薄泛型入口转发至具体类型内部实现，兼顾调用便利与编译速度：

```rust
use std::path::Path;

pub fn read_config_file(path: impl AsRef<Path>) -> std::io::Result<String> {
    read_config_file_inner(path.as_ref())
}

fn read_config_file_inner(path: &Path) -> std::io::Result<String> {
    std::fs::read_to_string(path)
}
```

#### 反例

【D类·局部设计片段】将整段复杂解析、校验和重试编排全部放在泛型函数体中，导致每次以 `&str`、`String`、`&Path`、`PathBuf` 调用都复制整份实现。

#### 例外与边界

- **极短内联函数或依赖静态内联消除热路径分支的底层算法**：在有真实基准测量支撑时保留完整泛型单态化完全合理。

#### 参考资料

- [Microsoft Pragmatic Rust Guidelines - Libraries UX (`M-SIMPLE-ABSTRACTIONS`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/ux/)（`INDUSTRY`）

---

### 第7章 Option、Result、错误传播与 panic

### RS-ERR-001：可恢复输入错误必须保留失败语义

- **规则 ID**：`RS-ERR-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/retry-config/tests/contract.rs`、`examples/retry-config/tests/cli.rs`、`fixtures/semantic/bad_default_fallback/`、`python -B scripts/verify.py`
- **自动化覆盖**：`retry-config` 契约/CLI 测试与语义反例 `bad_default_fallback` 拦截，验证显式失败与终态保持
- **自动化边界**：单元测试、集成测试与语义反例契约检查可验证已登记输入的错误分类与状态保持；`rustc` 与 Clippy 均无法自动证明业务失败语义完整未被篡改，新增输入路径须依赖契约测试与人工评审。

#### 要求

1. 当外部输入（命令行参数、配置文件、请求载荷等）不满足格式、数值范围或业务不变量时，必须返回调用方能够程序化识别的错误，不得静默吞掉失败。
2. 未经业务契约明确许可，严禁使用 `unwrap_or_default()`、`unwrap_or(0)` 等回退手段将非法输入静默替换为默认值或零值并返回成功。
3. 对已有状态执行更新时，必须先完成完整解析与校验，仅在全部校验通过后再提交状态变更；任何失败路径都必须保持更新前的既有状态（最近一次成功提交值），不得先破坏状态再返回错误，也不得擅自将既有状态重置为初始默认值。
4. 明确区分以下三类语义，禁止混为一谈：
   - **缺失字段默认值**：输入字段本身缺省、且业务契约明确规定缺省时采用默认值（例如配置初始化默认重试次数为 `3`）；
   - **显式合法零值**：调用方明确传入合法的 `"0"`，表达有意义的业务状态（例如禁用重试）；
   - **非法输入**：空字符串 `""`、非数字文本 `"abc"`、带符号或空白 `"-1"` / `" 3 "`、以及越界值 `"11"` 或极大纯数字串。

#### 理由

把非法输入静默改写成 `0` 或默认值，会让错误配置在无人察觉的情况下覆盖线上的正确配置——例如将原本配置为 `5` 次重试的服务因一次拼写错误 `"abc"` 悄然改成禁用重试（`0`），并向运维工具返回“更新成功”。保持失败语义与校验前置的状态更新，能保证调用方及时感知异常并维持既有健康状态。

#### 正例

【A类·合规样板】在 [`examples/retry-config/src/lib.rs`](./examples/retry-config/src/lib.rs) 中，先校验空串、全部字节为 ASCII 十进制数字以及范围 `0..=10`，只有全部校验通过后才更新内部状态：

```rust
pub fn update_from_str(&mut self, raw: &str) -> Result<RetryCount, RetryConfigError> {
    let parsed = parse_retry_count(raw)?;
    self.max_retries = parsed;
    Ok(parsed)
}
```

#### 反例

【C类·可编译语义反例】在 [`fixtures/semantic/bad_default_fallback/src/lib.rs`](./fixtures/semantic/bad_default_fallback/src/lib.rs) 中，将解析失败用 `unwrap_or_default()` 静默折叠为 `0` 并覆写状态，不仅破坏业务契约，而且能绕过普通编译与 `unwrap_used` / `expect_used` 静态检查：

```rust
pub fn update_from_str(&mut self, raw: &str) -> Result<u8, RetryConfigError> {
    let parsed = parse_retry_count(raw)
        .map(RetryCount::get)
        .unwrap_or_default();
    self.max_retries = parsed;
    Ok(parsed)
}
```

#### 例外与边界

- 若上游协议或业务契约**明确规定**某种缺失字段采用默认值、或某宽容解析入口在记录可观测告警后回退到安全默认策略，须在接口文档、调用方契约及对应测试中显式写明适用条件，且不得在未约定场景下暗中覆盖已有有效状态。

#### 参考资料

- [The Rust Programming Language - Recoverable Errors with `Result`](https://doc.rust-lang.org/book/ch09-02-recoverable-errors-with-result.html)（`OFFICIAL`）
- [The Rust Programming Language - To `panic!` or Not to `panic!`](https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html)（`OFFICIAL`）

---

### RS-ERR-002：可恢复错误处理路径不得依赖 `unwrap` 或 `expect` 触发 panic

- **规则 ID**：`RS-ERR-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`TOOL`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`静态检查`、`人工评审`
- **验证入口**：`Cargo.toml`、`fixtures/error_handling/ok_result_propagation/`、`fixtures/error_handling/err_unwrap_used/`、`fixtures/error_handling/err_expect_used/`、`python -B scripts/verify.py --diagnostics`
- **自动化覆盖**：根 Workspace 真实继承 `clippy::unwrap_used = deny` / `expect_used = deny` 精确诊断与正反对照
- **自动化边界**：在固定开发工具链 `1.100.1` 下，根 `Cargo.toml` 显式设为 `"deny"` 并由成员继承的 `clippy::unwrap_used` 与 `clippy::expect_used` 通过 `cargo clippy --all-targets` 覆盖正常 Cargo 目标与测试目标；但该命令**不检查** `rustdoc` 文档代码块与 Markdown 手册代码块，也**不覆盖**切片越界索引、`panic!()`、`unreachable!()`、整数除零等其他 panic 源，更无法拦住 `unwrap_or_default()` 等错误吞没，须配合业务测试与人工评审。

#### 要求

1. 在面向外部输入、环境状态、I/O、解析或业务校验等**可恢复失败路径**上，严禁通过 `Option::unwrap`、`Option::expect`、`Result::unwrap`、`Result::expect`（以及对应的 `unwrap_err` / `expect_err`）把预期失败升级为线程或进程 panic。
2. 应当使用 `Result` 向上传播（`?`）、`match` 显式分支、或 `map_err` / `ok_or_else` 映射为调用方可识别的领域错误。
3. 工程配置层面需明确区分 Clippy 默认行为与项目显式启用策略：官方 Clippy 中 `unwrap_used` / `expect_used` 属 `restriction` 组且默认 `allow`；本仓库在根 [`Cargo.toml`](./Cargo.toml) 中显式设为 `"deny"` 并由成员继承，这代表本仓库的工程策略，而非把所有场景下的 `unwrap`/`expect` 绝对视为语言非法。

#### 理由

Rust 的 `panic` 用于表达违反程序不变量的不可恢复故障或明确约定中止的场景，而不是面向外部输入的常规错误通道。在可恢复路径上直接调用 `unwrap()` 或 `expect()`，会让一条非法配置或异常输入直接打崩工作线程或命令行进程。

#### 正例

【工程实证】（固定开发链 Clippy 静态检查正例）使用显式错误映射与 `?` 传播可恢复解析错误（对应 [`fixtures/error_handling/ok_result_propagation/src/lib.rs`](./fixtures/error_handling/ok_result_propagation/src/lib.rs)）：

```rust
pub fn parse_positive_limit(raw: &str) -> Result<u8, ParseLimitError> {
    if raw.is_empty() {
        return Err(ParseLimitError::Empty);
    }
    let parsed = raw
        .parse::<u8>()
        .map_err(|_| ParseLimitError::InvalidNumber)?;
    if parsed == 0 {
        return Err(ParseLimitError::MustBePositive);
    }
    Ok(parsed)
}
```

#### 反例

【B类·预期 Clippy 拒绝】在可恢复字符串解析路径上直接调用 `unwrap()` 或 `expect()`（可通过普通 `cargo check`，但在本项目 Clippy 配置下分别精确触发 `clippy::unwrap_used` 与 `clippy::expect_used`，对应 [`fixtures/error_handling/err_unwrap_used/src/lib.rs`](./fixtures/error_handling/err_unwrap_used/src/lib.rs) 与 [`fixtures/error_handling/err_expect_used/src/lib.rs`](./fixtures/error_handling/err_expect_used/src/lib.rs)）：

```rust
pub fn parse_retries_unchecked(raw: &str) -> u8 {
    raw.parse::<u8>().unwrap()
}

pub fn parse_retries_with_expect(raw: &str) -> u8 {
    raw.parse::<u8>().expect("retry count must be a valid u8")
}
```

#### 例外与边界

- **测试代码（`TEST`）前置条件**：本仓库基础样板与测试优先采用显式 `match` / `assert_eq!` 断言以零豁免通过全目标 Clippy；业务仓库若允许在测试中使用 `expect`，应仅限于测试范围并明确约定。
- **可静态证明的不变量**：当局部逻辑已数学证明必为 `Some`/`Ok` 且重构会显著损害清晰度时，可在最小表达式上使用带说明的 `#[expect(clippy::expect_used, reason = "...")]`（参考 Microsoft `M-LINT-OVERRIDE-EXPECT`），严禁模块级或全仓 `allow`。

#### 参考资料

- [The Rust Programming Language - To `panic!` or Not to `panic!`](https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html)（`OFFICIAL`）
- [Clippy Documentation & Lint Index](https://doc.rust-lang.org/clippy/)（`TOOL` / `OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Universal (`M-LINT-OVERRIDE-EXPECT`, `M-STATIC-VERIFICATION`)](https://microsoft.github.io/rust-guidelines/guidelines/universal/)（`INDUSTRY`）

---

### RS-ERR-003：清晰区分 `Option`（正常缺失）、`Result`（可恢复失败）与 `panic`（违反程序不变量/不可恢复故障）

- **规则 ID**：`RS-ERR-003`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：函数返回类型（`Option<T>` vs `Result<T, E>`）以及代码中的 `panic!`、`assert!`、`debug_assert!` 调用；判定条件：查表未命中等正常缺省用 `Option`，需要说明失败原因或由调用方恢复的外部错误用 `Result`，仅在检测到违反内部程序不变量的确定 bug 或调用方违背文档化硬契约时使用 `panic!`/`assert!`，且不得把关键安全校验放进仅在 debug 生效的 `debug_assert!`；提交证据：评审意见确认三类失败通道划分清晰。
- **自动化边界**：本条为纯人工评审规则；静态工具无法区分一个返回 `None` 的函数是在表达正常缺失还是吞掉了底层 I/O 失败原因。

#### 要求

1. **三类通道各司其职**：
   - **`Option<T>`**：表达“值可能合法地不存在”，且缺失原因单一明确（例如 `LabelCatalog::lookup` 未找到键）；若调用方需要区分“未找到”与“权限不足/网络失败/格式损坏”，必须返回 `Result<Option<T>, E>` 而非把所有错误折叠进 `None`；
   - **`Result<T, E>`**：表达可恢复失败，调用方可以重试、提示用户、降级或向上游返回错误码；
   - **`panic!` / `assert!`**：表达检测到**程序内部 bug 或被破坏的不可恢复不变量**（参考 Microsoft `M-PANIC-ON-BUG`，属 `INDUSTRY` 参考，例如非法内部索引或不可能到达的状态），避免在逻辑已损坏后继续静默污染持久化状态。
2. **严格区分 `assert!` 与 `debug_assert!`**:
   - `debug_assert!` 仅在 `-C debug-assertions` 开启时执行（默认 `--release` 下被完全移除）；
   - **严禁把外部输入校验、权限检查或内存安全前置检查放进 `debug_assert!`**，该类校验必须使用常规 `if ... { return Err(...); }` 或必要时的 `assert!`。
3. **优先使用惰性错误构造器**：构造带堆分配或格式化开销的错误对象时，优先使用 `ok_or_else(|| ...)` 与 `unwrap_or_else(|| ...)`，避免 `ok_or(format!(...))` 在成功路径上做无谓分配。

#### 理由

把底层数据库断连折叠成 `Option::None` 会让上层把“服务故障”误判为“记录不存在”；反过来，把可预期的用户输入错误写成 `panic!` 会把客户端错误变成服务端拒绝服务漏洞；把安全边界放进 `debug_assert!` 则会在 `--release` 上线后彻底消失。

#### 正例

【D类·局部设计片段】查表返回 `Result<Option<Record>, StoreError>` 区分“未找到”与“存储故障”，使用 `ok_or_else` 延迟构造错误：

```rust
fn find_user_label(store: &Store, id: u64) -> Result<Option<String>, StoreError> {
    store.query_by_id(id)
}

fn require_user_label(store: &Store, id: u64) -> Result<String, StoreError> {
    find_user_label(store, id)?
        .ok_or_else(|| StoreError::NotFound { id })
}
```

#### 反例

【D类·局部设计片段】用 `.ok()` 吞掉底层存储故障并伪装成“不存在”，以及在 `debug_assert!` 中做外部输入范围校验：

```rust
// 反例 A：网络超时被 `.ok()` 吞成 None，调用方误以为记录不存在
fn bad_lookup(store: &Store, id: u64) -> Option<String> {
    store.query_by_id(id).ok().flatten()
}

// 反例 B：release 构建下 debug_assert! 被完全移除，外部越界输入直接放行
fn bad_validate_limit(limit: usize) {
    debug_assert!(limit <= 1024);
}
```

#### 例外与边界

- **代价高昂的内部不变量自检**：在数据结构实现（如平衡树、图算法）中检查 $O(N)$ 内部一致性时，使用 `debug_assert!` 仅在开发与测试期运行属于该宏的设计初衷。

#### 参考资料

- [The Rust Programming Language - Error Handling](https://doc.rust-lang.org/book/ch09-00-error-handling.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Correctness (`M-PANIC-ON-BUG`)](https://microsoft.github.io/rust-guidelines/guidelines/correctness/)（`INDUSTRY`）

---

### RS-ERR-004：错误传播应保留语义上下文与原因链（`Error::source`），避免无信息吞并或重复拼接

- **规则 ID**：`RS-ERR-004`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/retry-config/tests/contract.rs`、`examples/quota-ledger/tests/numeric-conversion.rs`、`examples/quota-ledger/tests/numeric-overflow.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p retry-config --test contract`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked -p state-gate --test concurrency`
- **自动化覆盖**：四组样板集成测试验证 `RetryConfigError`、`QuotaError` 与 `GateError` 的 `Display`、`Error`/`source()` 与变体断言
- **自动化边界**：上述四组集成测试分别验证了 `RetryConfigError`、`QuotaError` 与 `GateError` 的 `Display` 与 `Error::source()` 契约；但多层跨边界传播中是否丢失关键排障上下文（如文件名、配置键）或重复打印同一原因链，仍须代码评审把关。

#### 要求

1. 向上传播跨层错误时，在合适边界补充有诊断价值的上下文（例如失败的配置项名、文件路径、操作阶段），避免把底层 `std::io::Error` 原封不动一路抛出，让运维只看到孤零零的 `"No such file or directory"`。
2. 当错误类型包装了下层原因错误时，遵循 `std::error::Error` 官方约定：
   - 通过 `Error::source(&self) -> Option<&(dyn Error + 'static)>` 暴露下层原因；
   - **`Display` 中仅描述本层失败语义，不重复拼接 `source` 的文本**，防止标准错误报告器沿 `source()` 链遍历时重复打印同一信息。
3. 严禁使用 `.map_err(|_| GenericError)` 把多个迥异的底层原因无差别揉成无上下文的单体错误，导致排障与恢复逻辑无法区分根因。

#### 理由

良好的错误链（`Display` 简明描述当前层 + `source()` 串联下层）让上层日志器、CLI 报告器和监控系统能够统一展开完整因果链，既不丢失根因，也不会产出满屏重复拼接的噪声文本。

#### 正例

【D类·局部设计片段】包装底层 `io::Error` 时保存文件路径上下文并通过 `source()` 暴露底层原因，`Display` 不重复拼接 `source`：

```rust
use std::error::Error;
use std::fmt;
use std::path::PathBuf;

#[derive(Debug)]
pub struct LoadConfigError {
    path: PathBuf,
    source: std::io::Error,
}

impl fmt::Display for LoadConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "failed to load config file '{}'", self.path.display())
    }
}

impl Error for LoadConfigError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        Some(&self.source)
    }
}
```

#### 反例

【D类·局部设计片段】同时在 `Display` 中打印 `self.source` 又在 `source()` 中返回 `Some(&self.source)`，导致沿错误链打印时同一底层文本被重复输出两次。

#### 例外与边界

- **无底层嵌套原因的叶子领域错误**（如 `RetryConfigError`、`QuotaError`、`GateError`）：`source()` 默认返回 `None`，`Display` 直接给出清晰的自包含描述即可。

#### 参考资料

- [Rust Standard Library - `std::error::Error`](https://doc.rust-lang.org/std/error/trait.Error.html)（`STD`）
- [Rust API Guidelines - Interoperability (`C-GOOD-ERR`)](https://rust-lang.github.io/api-guidelines/interoperability.html)（`OFFICIAL`）

---

### RS-ERR-005：明确 `panic` 展开（`unwind`）、中止（`abort`）与线程边界，合理区分库、应用与生态错误工具

- **规则 ID**：`RS-ERR-005`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`TOOL`、`ECOSYSTEM`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：工程 `Cargo.toml` 的 `panic` 策略、`catch_unwind` 使用位置及错误依赖选型（标准库 vs `thiserror` / `anyhow`）；判定条件：不把 `catch_unwind` 当作常规业务逻辑的 try/catch 异常处理机制，不强制所有模块一律自写枚举或一律引入第三方错误库，明确库边界与顶层应用边界的错误工具分工；提交证据：架构设计或依赖评审说明错误工具与 panic 策略选择依据。
- **自动化边界**：本条为纯人工评审规则；本仓库当前未引入 `thiserror` / `anyhow` 第三方依赖，相关生态选型边界须由人工评审把关。

#### 要求

1. **严禁把 `std::panic::catch_unwind` 当作通用业务逻辑的异常捕获（try/catch）机制**：
   - `catch_unwind` 仅能捕获展开型 panic（`-C panic=unwind`），在 `-C panic=abort` 下不会生效；
   - 它的合法用途集中在**线程/请求/插件隔离边界**与 **FFI 入口防止展开越界**，而非替代 `Result`。
2. **避免机械规定“所有错误必须手写枚举”或“所有项目必须引入 `thiserror` / `anyhow`”**：
   - 仅含少量稳定变体且追求零外部依赖的基础库（如本仓库样板）直接用标准库手写 `Display` + `Error` 简洁可控；
   - 拥有大量错误包装与 `source` 转发的公共库（`LIB`）可按依赖治理流程评估社区常用的 `thiserror`（`ECOSYSTEM`）减少机械样板；
   - 最终应用程序顶层编排（`APP`）在不需要程序化匹配内部变体时，可使用标准库 `Box<dyn Error + Send + Sync>` 或经评审引入 `anyhow`（`ECOSYSTEM`，参考 Microsoft `M-APP-ERROR`），但不得将其渗入库公开接口。

#### 理由

把 `catch_unwind` 滥用于控制流不仅在 `panic = "abort"` 配置下立刻失效，还可能因为跳过正常恢复契约留下半更新状态与中毒锁；而清晰区分库与应用的错误工具选型，既避免过度手写样板，又防止不透明动态错误污染公共库接口。

#### 正例

【A类·合规样板】[`examples/state-gate/tests/concurrency.rs`](./examples/state-gate/tests/concurrency.rs) 中子线程 panic 在 `JoinHandle::join()` 线程边界被主线程安全观测，未破坏进程存活；同时业务可恢复错误全程走 `Result<_, GateError>`。

#### 反例

【D类·局部设计片段】在普通业务解析中先调用 `.unwrap()` 再在外层套 `catch_unwind` 充当错误恢复：

```rust
// 反例：把 catch_unwind 当作 try/catch；在 panic = "abort" 下进程直接崩溃！
fn bad_try_parse(raw: &str) -> Option<u64> {
    std::panic::catch_unwind(|| raw.parse::<u64>().unwrap()).ok()
}
```

#### 例外与边界

- **Web 服务 worker 边界或插件沙箱**：顶层框架在 `panic = "unwind"` 模式下于单次请求边界捕获意外 panic 以返回 500 响应并维持进程存活，属于 `catch_unwind` 的经典合理场景（同时仍应告警并修复根因）。

#### 参考资料

- [Rust Standard Library - `std::panic::catch_unwind`](https://doc.rust-lang.org/std/panic/fn.catch_unwind.html)（`STD`）
- [Microsoft Pragmatic Rust Guidelines - Applications (`M-APP-ERROR`)](https://microsoft.github.io/rust-guidelines/guidelines/apps/)（`INDUSTRY`）

---

## 第三篇 内存与资源管理

### 第8章 智能指针、内部可变性与资源生命周期

### RS-RES-001：按所有权拓扑选择 `Box`/`Rc`/`Arc`/`Weak`，防范引用循环与无依据共享包装

- **规则 ID**：`RS-RES-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/label-catalog/tests/ownership.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p label-catalog --test ownership`、`cargo +1.100.1 test --locked -p state-gate --test concurrency`
- **自动化覆盖**：`label-catalog::ownership` 与 `state-gate::concurrency` 验证 `Rc` 单线程共享句柄与 `Arc` 多线程共享门控基础行为
- **自动化边界**：`label-catalog::ownership` 与 `state-gate::concurrency` 验证了单线程 `Rc::clone` 与跨线程 `Arc` 共享句柄的行为；但图中是否存在 `Rc`/`Arc` 强引用环导致内存泄漏，或共享包装是否本可用普通所有权/借用替代，仍须架构与代码评审把关。

#### 要求

1. 按所有权拓扑从简到繁选择指针类型：
   - **单一所有者需要堆分配、递归类型或 Trait 对象**：使用 `Box<T>`；
   - **单线程多所有者共享只读数据**：使用 `Rc<T>`；
   - **跨线程多所有者共享数据**：使用 `Arc<T>`（注意其引用计数原子操作开销及 `T: Send + Sync` 前提）；
   - **非拥有回指（父节点指针、缓存弱引用、观察者订阅）**：使用 `Weak<T>`（`Rc::downgrade` / `Arc::downgrade`）打破强引用循环，防止引用计数永不归零造成内存泄漏。
2. 禁止仅为了绕过借用检查而无依据将普通结构体成员全部套上 `Rc<RefCell<T>>` 或 `Arc<Mutex<T>>`（参见 `RS-OWN-002`、`RS-AGT-004`）。
3. 克隆共享指针优先书写 `Rc::clone(&x)` / `Arc::clone(&x)`，在视觉上与值深复制区分。

#### 理由

Rust 内存安全保证不包含“杜绝引用计数循环导致的内存泄漏”（见 Rust Reference `behavior-not-considered-unsafe.html`）。在树形父子指针或回调注册表中误用双向强引用 `Arc`/`Rc` 会让对象永远驻留堆内存；滥用共享包装则会把本可编译期验证的独占所有权退化为运行期争用。

#### 正例

【A类·合规样板】[`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 仅在跨线程共享的 `PermitGate` 与 `PermitGuard` 间持有 `Arc<SharedGate>`，且使用 `Arc::clone(&self.inner)` 明确共享意图。

#### 反例

【D类·局部设计片段】父节点与子节点互相持有强引用 `Rc<RefCell<Node>>`，离开作用域后引用计数仍为 `1`，底层堆内存永久泄漏：

```rust
use std::cell::RefCell;
use std::rc::Rc;

// 反例：parent 与 children 均为强引用 Rc，形成循环引用；parent 应改用 Weak<RefCell<BadNode>>
struct BadNode {
    parent: Option<Rc<RefCell<BadNode>>>,
    children: Vec<Rc<RefCell<BadNode>>>,
}
```

#### 例外与边界

- **图结构与密集实体关系**：当节点关系高度网状时，优先评估索引表 / Arena（如 `Vec<Node>` + 整数索引句柄）替代到处散落的 `Rc<RefCell<...>>` 与 `Weak`。

#### 参考资料

- [The Rust Programming Language - Reference Cycles Can Leak Memory](https://doc.rust-lang.org/book/ch15-06-reference-cycles.html)（`OFFICIAL`）
- [The Rust Reference - Behavior Not Considered Unsafe (Memory Leaks)](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)（`LANG` / `OFFICIAL`）

---

### RS-RES-002：受控使用 `Cell`/`RefCell` 并防范运行期借用冲突 panic

- **规则 ID**：`RS-RES-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/label-catalog/tests/ownership.rs`、`cargo +1.100.1 test --locked -p label-catalog --test ownership`
- **自动化覆盖**：`label-catalog::ownership` 验证 `Cell` 与 `RefCell`（`try_borrow_mut`/`drop`/`try_borrow`）受控访问
- **自动化边界**：`label-catalog::ownership` 验证了单线程 `Cell` 与 `RefCell::try_borrow` 的受控访问；但大型调用链中是否存在重入回调导致的 `borrow_mut()` 运行期冲突，仍须通过代码评审与重入测试排查。

#### 要求

1. 对小体积 `Copy` 值（如计数器、布尔标志、状态码）的单线程内部可变性，优先选用无运行期借用 panic 风险的 **`Cell<T>`**，而非 `RefCell<T>`。
2. 使用 `RefCell<T>` 时必须严格收窄 `Ref` / `RefMut` 借用守卫的存活范围：
   - **严禁在持有 `RefCell::borrow()` 或 `borrow_mut()` 守卫期间调用可能重入当前对象的外部回调或复杂方法**；
   - 在可能发生重叠借用的边界优先使用 `try_borrow()` / `try_borrow_mut()` 返回可恢复错误，而非盲目 `borrow_mut()` 触发运行期 panic；
   - 明确在离开嵌套作用域或显式 `drop(guard)` 释放借用守卫后再执行后续操作。

#### 理由

`RefCell` 只是把编译期借用检查推迟到了运行期；一旦借用守卫跨越回调重入，代码在编译期和简单单测下风平浪静，到了线上复杂交互路径就会立刻因 `BorrowMutError` panic。

#### 正例

【A类·合规样板】[`examples/label-catalog/tests/ownership.rs`](./examples/label-catalog/tests/ownership.rs) 对小整数状态使用 `Cell<u32>`，对 `RefCell<String>` 在最小作用域内完成更新或通过 `try_borrow()` 安全观测。

#### 反例

【D类·局部设计片段】持有 `RefMut` 期间调用外部回调，回调再次借用同一 `RefCell` 触发运行期 panic：

```rust
use std::cell::RefCell;

fn bad_reentrant_update(state: &RefCell<Vec<u32>>, on_change: impl FnOnce()) {
    let mut guard = state.borrow_mut();
    guard.push(1);
    on_change(); // 反例：若 on_change 内部再次调用 state.borrow()，运行期立刻 panic！
}
```

#### 例外与边界

- **局部私有且绝无回调重入的纯同步辅助状态**：若 `RefCell` 严格私有且借用语句仅限单行读写（例如 `self.cache.borrow_mut().insert(k, v)`），不跨越任何外部调用，则风险可控。

#### 参考资料

- [Rust Standard Library - `std::cell::Cell` & `std::cell::RefCell`](https://doc.rust-lang.org/std/cell/index.html)（`STD`）

---

### RS-RES-003：依靠 RAII 与 `Drop` 自动回收局部资源，对可能失败的 `close`/`flush`/`commit` 必须提供显式返回 `Result` 的方法

- **规则 ID**：`RS-RES-003`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`examples/state-gate/src/lib.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --test concurrency`、`cargo +1.100.1 test --locked -p state-gate --doc`
- **自动化覆盖**：`state-gate::concurrency` 与 `state-gate` doctest 验证 `PermitGuard` RAII 回收、unwind 释放及显式可失败 `release()`/`close()`
- **自动化边界**：`state-gate::concurrency` 与文档测试验证了 `PermitGuard` 在正常返回与线程展开 panic 时均通过 `Drop` 回收配额，以及显式 `PermitGate::close() -> Result<GateSummary, GateError>` 与 `PermitGuard::release() -> Result<(), GateError>` 报告可恢复错误且在失败时不破坏状态；但外部文件/网络刷盘句柄是否在所有业务路径都显式调用了 `flush`/`sync_all`/`close`，仍须人工评审。

#### 要求

1. 将锁守卫、配额许可、临时文件句柄、连接归还等局部资源封装在 RAII 类型中，通过 `Drop` 确保在正常返回、早退 `?` 与展开型 panic 路径上自动释放。
2. **`Drop::drop(&mut self)` 不能返回 `Result`，且严禁在 `Drop` 实现中无保护地 `panic!`**（若正在栈展开期间 `Drop` 再次 panic，进程会直接中止 abort）。
3. 凡资源关闭涉及**可能失败且调用方必须感知的终结动作**（如缓冲写入 `flush`、文件落盘 `sync_all`、事务 `commit`、协议优雅关闭 `close`），**必须提供显式消费或返回 `Result` 的方法**（如 `close(self) -> Result<..., E>` 或 `PermitGate::close(&self) -> Result<GateSummary, GateError>`），`Drop` 仅作为兜底尽力回收，不得要求调用方指望 `Drop` 默默吞掉刷盘错误。
4. 注意结构体字段的析构顺序（Rust Reference `LANG`）：先执行结构体自身的 `Drop::drop`，随后**按字段声明顺序**依次析构各字段（与局部变量按声明逆序析构不同）；若字段间存在释放先后依赖，须显式写明注释并在 `Drop` 或字段顺序中固定。

#### 理由

`std::fs::File` 在 `Drop` 时会自动关闭底层描述符但会静默忽略底层 `close(2)`/`flush` 返回的 I/O 错误；关键数据写入若不显式调用 `flush`/`sync_all`/`close` 检查 `Result`，磁盘满或写入延迟失败将被无声吞掉。

#### 正例

【A类·合规样板】[`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 中 `PermitGuard` 同时提供返回 `Result` 的显式 `release(self)` 与不触发二次 panic 的兜底 `Drop`，`PermitGate::close(&self)` 显式校验剩余活跃许可并返回 `Result<GateSummary, GateError>`：

```rust
impl PermitGuard {
    pub fn release(mut self) -> Result<(), GateError> {
        self.released = true;
        release_inner(&self.inner)
    }
}

impl Drop for PermitGuard {
    fn drop(&mut self) {
        if !self.released {
            self.released = true;
            let _ = release_inner(&self.inner);
        }
    }
}
```

#### 反例

【D类·局部设计片段】把关键落盘或提交操作仅藏在 `Drop` 中并调用 `.unwrap()`，导致失败要么被静默吞掉、要么在栈展开期间触发二次 panic 直接中止进程：

```rust
// 反例：Drop 无法向上返回错误，unwrap() 在展开路径上更会直接引发 abort
impl Drop for BadWriter {
    fn drop(&mut self) {
        self.flush_to_disk().unwrap();
    }
}
```

#### 例外与边界

- **无失败语义的纯内存资源回收**：如释放内存槽位、归还内存池对象或递减计数器，仅通过 `Drop` 自动清理即可，不必强加无意义的 `Result` 关闭方法。

#### 参考资料

- [The Rust Reference - Destructors & Drop Order](https://doc.rust-lang.org/reference/destructors.html)（`LANG` / `OFFICIAL`）
- [Rust Standard Library - `std::ops::Drop`](https://doc.rust-lang.org/std/ops/trait.Drop.html)（`STD`）

---

### RS-RES-004：不得假定析构函数在进程中止或泄漏时必然执行，亦不得将内存资源释放等同于外部业务回滚

- **规则 ID**：`RS-RES-004`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：依赖 `Drop` 维护安全前提或跨进程/外部系统一致性的代码；判定条件：任何内存安全性不变量不依赖 `Drop` 必然执行（防止 `mem::forget` / 引用环引发 UB），且跨进程锁、远端扣款、外部资源占位均有租约过期、幂等对账或补偿协议，不只靠进程内 `Drop` 回收；提交证据：设计文档或评审记录说明进程崩溃（`SIGKILL` / `panic=abort`）后的恢复机制。
- **自动化边界**：本条为纯人工评审规则；正常单元测试退出路径通常会运行 `Drop`，无法自动暴露 `SIGKILL`、断电或 `mem::forget` 场景下的设计缺陷。

#### 要求

1. **安全 Rust 不保证 `Drop` 必然运行**（Rust Reference `behavior-not-considered-unsafe.html`）：`std::mem::forget`、循环引用泄漏、`std::process::exit`、`panic = "abort"`、断电与 `SIGKILL` 都会直接跳过析构函数；因此**任何 `unsafe` 代码的 soundness 绝对不能建立在“调用方一定会执行 `Drop`”的假设上**（即所谓 leak amplification / Pre-Poop-Your-Pants 防护原则）。
2. **内存释放不等于外部业务回滚**：`Drop` 适合回收本进程内的内存句柄与操作系统局部描述符，**不能作为分布式锁释放、外部资金回滚或远端任务取消的唯一保障**；跨进程外部状态必须配合显式租约超时（TTL）、持久意图记录或补偿对账协议（参见第 12 章、第 18 章）。

#### 理由

若服务进程在持有远端分布式锁或提交外部扣款后因 OOM Killer 被 `SIGKILL` 杀掉，任何进程内 `Drop` 都不会执行；把跨系统一致性寄托在 `Drop` 上必然在线上故障时留下永久死锁或脏账。

#### 正例

【E类·概念示意】分布式租约既提供本地 `Drop` 尽力提前释放以降低延迟，又在远端存储绑定有界 TTL 过期时间与显式续租/代次校验，确保进程异常崩溃后外部系统仍可自动恢复。

#### 反例

【E类·概念示意】在远端创建一个无过期时间的“永久占位锁”，仅指望本地 Rust 守卫的 `Drop` 发送 HTTP `DELETE` 解锁——进程一旦被强杀，远端资源将永久卡死。

#### 例外与边界

- **纯进程内资源**：如进程内 `MutexGuard` 或 `PermitGuard`，进程崩溃后整个地址空间随操作系统回收，依赖 `Drop` 处理进程存活期内的清理完全合理。

#### 参考资料

- [The Rust Reference - Behavior Not Considered Unsafe (Exiting Without Calling Destructors)](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)（`LANG` / `OFFICIAL`）
- [The Rustonomicon - Leaking](https://doc.rust-lang.org/nomicon/leaking.html)（`OFFICIAL`）

---

### 第9章 内存分配、复制、克隆与成本控制

### RS-MEM-001：理解栈、堆、类型布局及移动语义，避免大枚举变体或无谓间接层造成的空间浪费

- **规则 ID**：`RS-MEM-001`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`TOOL`、`IMPL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：高频传递的枚举/错误类型、深层嵌套结构体及大数组字段；判定条件：当枚举中极少出现的大变体显著拉高整个枚举体积（包括 `Result<T, LargeError>`）时评估 `Box<LargeVariant>`，同时避免把小对象无谓层层装箱（`Box<Vec<T>>` / `Arc<Box<T>>`）；提交证据：必要时在评审中附 `std::mem::size_of` 核对或 `clippy::result_large_err` 评估结论。
- **自动化边界**：本条为纯人工评审规则；`clippy::large_enum_variant` / `result_large_err` 在默认阈值下可提示极端案例，但是否应装箱取决于调用频次与分配成本权衡。

#### 要求

1. **理解枚举体积由最大变体决定**：一个枚举（含 `Result<T, E>`）的栈体积至少等于最大变体加上判别标签与对齐填充；若低频错误变体体积高达数百字节，会拖累每一条高频成功路径的栈空间与拷贝成本，此时可评估将冷路径大负载放入 `Box<LargePayload>`。
2. **避免无谓多层间接指针**（参考 Microsoft `M-AVOID-INDIRECTION`、`M-BOX-DST`，`INDUSTRY`）：
   - `Vec<T>`、`String`、`HashMap` 本身已是堆指针句柄，不要再写成 `Box<Vec<T>>` 或 `Box<String>`；
   - 一经构造便不再增删元素的长期只读缓冲，可按需评估 `Box<[T]>` / `Box<str>`（省去 `capacity` 字段，比 `Vec`/`String` 少一个机器字）。
3. **区分语言移动与实际机器指令复制**：语言层面 `move` 转移所有权且不运行用户自定义复制代码，但大结构体按值传参在未内联或特定 ABI 下仍可能触发栈字节拷贝（`IMPL`），须结合 `size_of` 与剖析评估，不得一概宣称移动必然零拷贝。

#### 理由

大错误枚举会默默让整个调用栈上所有 `Result<usize, HugeError>` 都膨胀到数百字节；而反过来把每个小字段塞进 `Box` 又会破坏 CPU 缓存局部性并增加堆分配次数。

#### 正例

【D类·局部设计片段】将极少触发的大型诊断详情装箱，保持 `Result` 热路径紧凑：

```rust
pub enum ParseError {
    Empty,
    InvalidSyntax(Box<DetailedSyntaxReport>),
}
```

#### 反例

【D类·局部设计片段】双重间接层浪费分配与指针解引用，以及在普通枚举中直接内联巨型冷路径数组：

```rust
// 反例 A：Vec 本身已在堆上分配，外层 Box 纯属多余间接层
type BadList = Box<Vec<String>>;

// 反例 B：高频小变体被冷路径 4 KiB 缓冲拉高整体体积
enum BadEvent {
    Heartbeat(u64),
    FullDump([u8; 4096]),
}
```

#### 例外与边界

- **低频冷路径配置结构体**：启动期只构造一次的配置对象，即使体积较大也不必为了节省几十字节栈空间强行装箱复杂化代码。

#### 参考资料

- [The Rust Reference - Type Layout](https://doc.rust-lang.org/reference/type-layout.html)（`LANG` / `OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Performance (`M-AVOID-INDIRECTION`, `M-BOX-DST`)](https://microsoft.github.io/rust-guidelines/guidelines/performance/index.html)（`INDUSTRY`）

---

### RS-MEM-002：在明确热路径或可预估容量场景中通过预分配（`with_capacity`）与缓冲复用减少冗余分配

- **规则 ID**：`RS-MEM-002`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：循环内构造字符串/集合的热路径代码与按外部长度预分配的入口；判定条件：在已知合理元素上限的循环/编解码热路径复用缓冲（`clear()` 保留容量）或使用 `with_capacity`，且外部不可信长度在传给 `with_capacity` 前必须施加有界上限校验防 OOM；提交证据：代码评审确认无热路径循环内反复无谓分配，且外部容量参数已受限。
- **自动化边界**：本条为纯人工评审规则；静态工具无法区分可信内部长度与恶意外部长度，也不能自动判断某段循环是否位于真实热路径。

#### 要求

1. 在可明确预估输出规模的场景（例如已知输入切片长度 `items.len()` 或固定线程数 `THREADS`），使用 `Vec::with_capacity` / `String::with_capacity` 减少反复倍增扩容与旧缓冲拷贝（参见 [`examples/state-gate/tests/concurrency.rs`](./examples/state-gate/tests/concurrency.rs)）。
2. 在循环内反复读写临时行缓冲或序列化临时缓冲时，优先将 `String` / `Vec<u8>` 提升到循环外并调用 `.clear()` 复用容量（参考 Microsoft `M-MEM-REUSE`，`INDUSTRY`）；注意 `.clear()` 保留已分配容量，若曾处理偶发超大条目，应按需限制保留上限防常驻内存膨胀。
3. **安全红线：严禁将未经校验上限的外部协议长度直接传入 `Vec::with_capacity(untrusted_len)`**——恶意载荷声明 `len = u32::MAX` 会立即触发 OOM 分配失败中止进程；外部输入必须先限幅或改用 `try_reserve`。

#### 理由

循环内每轮新建临时 `Vec`/`String` 会制造大量短生命周期堆分配压力；而盲目信任外部报文长度字段去预分配，则是网络协议解析器最常见的单包 OOM 攻击面。

#### 正例

【D类·局部设计片段】对外部声明的条目数先做上限截断，并复用循环内临时缓冲：

```rust
const MAX_INITIAL_CAP: usize = 4096;

fn collect_bounded_lines(declared_count: usize, inputs: &[&str]) -> Vec<String> {
    let mut out = Vec::with_capacity(declared_count.min(MAX_INITIAL_CAP));
    let mut scratch = String::with_capacity(64);
    for &item in inputs {
        scratch.clear();
        scratch.push_str(item.trim());
        if !scratch.is_empty() {
            out.push(scratch.clone());
        }
    }
    out
}
```

#### 反例

【D类·局部设计片段】直接把网络包头声明的 `frame_len` 传给 `Vec::with_capacity`：

```rust
// 反例：攻击者发送 4 字节包头声明 2 GiB，单包即可触发 OOM
fn bad_alloc_from_header(declared_len: usize) -> Vec<u8> {
    Vec::with_capacity(declared_len)
}
```

#### 例外与边界

- **极短冷路径**：如命令行初始化构造几个元素的列表，直接使用 `Vec::new()` 或 `vec![...]` 清晰简洁，不必过度微优化。

#### 参考资料

- [Rust Standard Library - `Vec::with_capacity` & `Vec::try_reserve`](https://doc.rust-lang.org/std/vec/struct.Vec.html)（`STD`）
- [Microsoft Pragmatic Rust Guidelines - Performance (`M-MEM-REUSE`)](https://microsoft.github.io/rust-guidelines/guidelines/performance/index.html)（`INDUSTRY`）

---

### RS-MEM-003：理性权衡内存占用、复制与延迟，不把所有堆分配或 `.clone()` 一概视为错误

- **规则 ID**：`RS-MEM-003`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：围绕性能发起的生命周期复杂化、对象池或零拷贝重构 PR；判定条件：在引入复杂生命周期、手工缓冲复用或 `unsafe` 零拷贝前，已明确评估清晰度代价并具备真实剖析或合理的架构瓶颈依据，不因教条式“零分配/零 clone”破坏可维护性；提交证据：性能取舍记录或剖析数据。
- **自动化边界**：本条为纯人工评审规则；工程权衡依赖业务 SLA、延迟/内存预算与实测剖析数据。

#### 要求

1. **拒绝教条主义**：堆分配与 `.clone()` 是实现清晰所有权边界、独立历史快照与跨任务隔离的正常工具，不应在非热路径（启动配置、低频管理接口、错误处理）为了省去一次微秒级分配而引入晦涩的多重生命周期标注或复杂对象池。
2. **权衡空间与延迟**：缓存预分配、长期保留缓冲容量（`clear()` 不缩容）会换取更低分配延迟但抬高常驻 RSS 内存；若某次峰值拉大缓冲后长期闲置，应评估 `shrink_to` 或容量上限回收。
3. **所有优化以实测为锚**（参见第 20 章）：先定位真实热点，再决定是否消除分配或重构数据布局，严禁凭直觉做负优化或破坏代码可读性。

#### 理由

过度提前优化是 Rust 团队陷入“与借用检查器缠斗却无业务收益”的主要诱因之一；在热路径严控分配、在冷路径保持简单清晰，才能实现可持续的工程产出。

#### 正例

【A类·合规样板】[`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 同时提供零分配借用视图 `lookup(&self, key: &str) -> Option<&str>` 与按需独立快照 `snapshot(&self, key: &str) -> Option<String>`，把分配决策透明地交给调用方。

#### 反例

【E类·概念示意】为了在每秒调用不足 1 次的配置加载函数中省掉 3 次 `String` 分配，把整个配置模块全部改成带 `'a` 生命周期的自引用结构并引入 `unsafe`——显著增加维护与 soundness 风险却几乎无可见收益。

#### 例外与边界

- **嵌入式 `no_std` / 无分配器环境与硬实时热路径**：在明确禁止堆分配的目标环境中，零堆分配属于硬性架构约束，优先于一般可读性权衡。

#### 参考资料

- [Microsoft Pragmatic Rust Guidelines - Performance (`M-HOTPATH`, `M-THROUGHPUT`)](https://microsoft.github.io/rust-guidelines/guidelines/performance/index.html)（`INDUSTRY`）

---

## 第四篇 并发与异步

### 第10章 并发、Send、Sync、锁与原子操作

### RS-CON-001：正确理解 `Send`/`Sync` 与 `Arc` 的边界，按竞争形态选择锁、原子操作或消息传递

- **规则 ID**：`RS-CON-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/state-gate/src/lib.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --test concurrency`
- **自动化覆盖**：`state-gate::concurrency` 验证 `Arc<SharedGate>`（单 `Mutex<GateState>`）在多线程并发与关闭竞争下的容量和汇总不变式
- **自动化边界**：`rustc` 编译期强制检查 `Send`/`Sync` 自动 trait 边界，`state-gate::concurrency` 验证了 `Arc<SharedGate>`（内部由同一把 `Mutex<GateState>` 原子保护 `capacity`、`active`、`peak_active`、`completed` 与 `closed`）在多线程竞争与并发关闭下的安全共享与精确汇总；但究竟选用消息传递（channel）、互斥锁、读写锁还是无锁原子更契合具体负载竞争形态，仍须设计与剖析评审。

#### 要求

1. 准确理解 `Send`、`Sync` 与 `Arc<T>` 的语义边界（`LANG` / `STD`）：
   - `T: Send` 表示值的所有权可安全跨线程转移；`T: Sync` 表示 `&T` 可安全跨线程共享（等价于 `&T: Send`）；
   - **`Arc<T>` 不自动赋予内部数据 `T` 线程安全性**：`Arc<T>` 仅在其内部类型同时满足 `T: Send + Sync` 时才实现 `Send + Sync`；用 `Arc<RefCell<T>>` 无法跨线程共享，强行用 `unsafe impl Sync` 绕过将直接构成数据竞争未定义行为（UB）。
2. 按共享与竞争特征选用同步原语：
   - **独立任务间传递所有权与解耦流水线**：优先消息传递（如标准库 `std::sync::mpsc` 有界 `sync_channel` 或成熟有界通道）；
   - **单一基础标量计数/状态标志**：优先原子类型（`AtomicU64`、`AtomicBool` 等）；
   - **多字段联动不变量**（如 `active`、`peak_active` 与 `closed` 必须原子一致变化）：使用 `Mutex<State>` 将全部关联字段放进同一受保护结构体；
   - **明显读远多于写且临界区明确**：经评估可选用 `RwLock<T>`，但需留意不同操作系统实现上的写者饥饿与读写锁元数据开销，勿盲目把所有 `Mutex` 替换成 `RwLock`。

#### 理由

把联动状态拆散到多个独立原子变量会破坏复合不变量（例如先读 `closed` 再增 `active` 产生竞态窗口）；而误解 `Arc` 语义或盲目选用高争用读写锁则会引发编译障碍或性能退化。

#### 正例

【A类·合规样板】[`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 将必须原子联动校验的 `capacity`、`active`、`peak_active`、`completed` 与 `closed` 全部聚合进同一把 `Mutex<GateState>`（由外层 `Arc<SharedGate>` 安全跨线程共享），从根源消除了“先降 `active`、解锁后再加独立 `AtomicU64`”导致 `close()` 读到少计汇总的跨状态竞态。

#### 反例

【D类·局部设计片段】把联动校验的 `active` 与 `closed` 拆成两个独立原子变量，导致并发线程在检查 `closed == false` 与递增 `active` 之间穿插关闭操作，破坏“关闭后不得新增活跃许可”的不变量：

```rust
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};

// 反例：两个独立原子检查-更新之间存在竞态窗口，无法保证 active 与 closed 原子一致
struct BadSplitGate {
    closed: AtomicBool,
    active: AtomicUsize,
}
```

#### 例外与边界

- **无竞争单线程模块**：仅在单线程事件循环或当前线程内部使用的状态无需引入 `Arc`/`Mutex`，避免无谓同步开销。

#### 参考资料

- [The Rust Programming Language - Extensible Concurrency with the `Sync` and `Send` Traits](https://doc.rust-lang.org/book/ch16-04-extensible-concurrency-sync-and-send.html)（`OFFICIAL`）
- [Rust Standard Library - `std::sync::Arc` & `std::sync::Mutex`](https://doc.rust-lang.org/std/sync/index.html)（`STD`）

---

### RS-CON-002：最小化锁临界区、固定多锁获取顺序并明确处理中毒锁（`PoisonError`）

- **规则 ID**：`RS-CON-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/state-gate/src/lib.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --lib`、`cargo +1.100.1 test --locked -p state-gate --test concurrency`
- **自动化覆盖**：`state-gate` 单元测试与 `state-gate::concurrency` 验证窄单锁临界区、并发释放/关闭一致性及 `PoisonError -> GateError::LockPoisoned` 映射
- **自动化边界**：`state-gate` 单元测试验证了持有互斥锁的线程 panic 后，`PermitGate` 全部读/写/释放入口稳定返回 `Err(GateError::LockPoisoned)` 而非触发级联 `.unwrap()` panic（且不向生产公开测试后门）；`state-gate::concurrency` 验证了并发关闭与显式释放/RAII `Drop` 竞争下的单锁原子一致性；但跨模块多锁获取顺序是否全局无环、临界区内是否隐含重 I/O 或递归重入，仍须人工评审把关。

#### 要求

1. **严格最小化持锁临界区**：仅在读写受保护内存状态时持锁；序列化、磁盘/网络 I/O、耗时计算及可能回调外部代码的操作必须在获取锁之前或释放锁（离开内部作用域或显式 `drop(guard)`）之后执行。
2. **严禁同一线程重入同一不可重入互斥锁**（`std::sync::Mutex` 不可重入，同线程二次 `lock()` 将直接死锁）；涉及同时获取多把锁时，必须在文档与代码中确立并遵守**全局统一的加锁先后顺序**（或合并为单把锁），消除 AB-BA 死锁。
3. **显式制定中毒锁（`PoisonError`）处理策略（`STD`）**：
   - 标准库 `Mutex` 在持锁线程展开 panic 时通常会将锁标记为 poisoned。某些 panic 上下文可能漏报，不能据此证明内存安全。中毒后 `lock()` 返回 `Err(PoisonError)`，作为**提示性信号**警示受保护数据的复合不变量可能处于半更新状态（注意：对于 `RwLock`，通常仅当线程持有**独占写锁 `write()`** 期间发生 panic 才会导致中毒，持有共享读锁 `read()` 时发生 panic 一般不会触发同样的中毒标记；且 `-C panic=abort` 下进程直接中止，无锁中毒恢复路径）；
   - 在可恢复库与服务代码中，应将其显式映射为领域错误（如 `GateError::LockPoisoned`），**禁止无思考地一律 `.unwrap()` 或盲目调用 `.into_inner()` 忽略潜在半损坏状态**；仅当能够证明受保护数据不存在半更新不变量损坏、或在 `into_inner()` 后立即执行完整重建/校验恢复时，才允许显式恢复并记录注释。

#### 理由

Rust 编译期能排除数据竞争，但**不会排除死锁**（见 Rust Reference `behavior-not-considered-unsafe.html`）。缩小临界区、统一加锁顺序和明确处理 `PoisonError`，是避免线程永久挂起与半损坏状态静默扩散的关键防线。

#### 正例

【A类·合规样板】[`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 中 `release_inner` 在极短的同一把 `Mutex<GateState>` 临界区内原子完成 `active` 递减与 `completed` 递增（确保任何并发 `close()` 绝不会在两者之间读到不一致的最终汇总），并将中毒锁统一映射为 `GateError::LockPoisoned`（不向生产 API 暴露测试钩子，中毒测试收口在 `#[cfg(test)]` 单元测试中）：

```rust
fn release_inner(shared: &SharedGate) -> Result<(), GateError> {
    let mut guard = shared.state.lock().map_err(|_| GateError::LockPoisoned)?;
    if guard.active > 0 {
        guard.active -= 1;
        guard.completed = guard.completed.saturating_add(1);
    }
    Ok(())
}
```

#### 反例

【D类·局部设计片段】持锁期间执行慢网络调用，且在两处不同函数以相反顺序加锁导致 AB-BA 死锁：

```rust
// 反例：路径 1 先锁 A 再锁 B，路径 2 先锁 B 再锁 A，高并发下必然存在死锁风险；
// 且持锁期间执行阻塞 I/O 会拖垮所有等待线程。
```

#### 例外与边界

- **明确采用 `fail-fast` 中毒传播策略的内部组件**：若设计明确约定“内部不变量一旦因 panic 中毒则本组件不可继续服务，立即向上返回中毒错误或安全停机”，须通过错误返回或受控终止策略表达，避免静默忽略 `PoisonError`。

#### 参考资料

- [The Rust Reference - Behavior Not Considered Unsafe (Deadlocks)](https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html)（`LANG` / `OFFICIAL`）
- [Rust Standard Library - `std::sync::Mutex` Poisoning](https://doc.rust-lang.org/std/sync/struct.Mutex.html#poisoning)（`STD`）

---

### RS-CON-003：原子内存序（`Relaxed`/`Acquire`/`Release`/`AcqRel`/`SeqCst`）必须与真实同步协议匹配

- **规则 ID**：`RS-CON-003`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有 `std::sync::atomic::*` 读写、`compare_exchange` 与 `fence` 调用；判定条件：每个原子操作的 `Ordering` 均与真实线程间可见性协议匹配（仅统计/无跨变量发布依赖时可用 `Relaxed`，发布-订阅/锁交接配对使用 `Release`/`Acquire`/`AcqRel`，仅确需全局单全序时用 `SeqCst`），关键非 `SeqCst` 同步点附注释说明配对关系；提交证据：评审记录确认无错配 `Relaxed` 破坏发布可见性，也无无依据强求全仓 `SeqCst`。
- **自动化边界**：本条为纯人工评审规则；弱内存序架构（如 ARM64）上的乱序重排缺陷在 x86-64 测试机上可能长期潜伏而不复现，无法靠普通单元测试穷尽证明。

#### 要求

1. **依据真实同步协议选用内存序，不做“全部一律 `SeqCst`”或“为了快全部 `Relaxed`”的极端要求**：
   - **`Relaxed`**：仅保证单个原子变量自身操作的原子性与修改顺序，**不建立跨变量的 happens-before 同步关系**；仅适用于独立统计计数器、单调 ID 分配（不伴随周边数据发布）或外部已有其他锁同步的场景；
   - **`Release` 与 `Acquire`**：读操作必须观察到相应的发布写入或其释放序列中的值，才可据此建立跨线程同步。读改写的 `AcqRel` 同时约束读和写。仅在两处分别写上内存序名称，无法证明读取到了对应发布。
   - **`SeqCst`**：在 `Acquire`/`Release` 基础上增加所有 `SeqCst` 操作的全局单一总序；仅当算法正确性确实依赖多原子变量间的全局总序（如 Dekker 类双标志协议）时使用，不得把所有简单计数器一律强求 `SeqCst`。
2. 对使用非平凡原子协议（如无锁状态机、CAS 循环）的代码，必须在注释中写明配对的 `Release` 写点与 `Acquire` 读点，以及 `compare_exchange` 失败内存序为何安全。
3. 记住 **x86-64 的较强内存模型往往在本地测试中掩盖缺失 `Acquire`/`Release` 的缺陷**，而在 ARM64 等弱内存序架构及不同编译器重排下，跨线程可见性违规更可能暴露为难以复现的数据不一致（切勿将 x86-64 上未复现当作内存序正确，也不应宣称迁移到弱序架构就必然在首次运行时立刻触发）。

#### 理由

缺少必要同步可能导致读取到未正确发布的状态。更强内存序带来的成本取决于操作、编译器和目标架构，需在目标环境测量。

#### 正例

【D类·局部设计片段】经典发布-消费协议使用 `Release` 写与 `Acquire` 读配对，而纯递增指标计数使用 `Relaxed`：

```rust
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};

// 独立统计计数，不保护其他共享变量：Relaxed 足够
static REQUEST_COUNT: AtomicU64 = AtomicU64::new(0);
pub fn record_metric() {
    REQUEST_COUNT.fetch_add(1, Ordering::Relaxed);
}

// 标志位同步：发布方写 Release，消费方读 Acquire
static READY: AtomicBool = AtomicBool::new(false);
pub fn signal_ready() { READY.store(true, Ordering::Release); }
pub fn is_ready() -> bool { READY.load(Ordering::Acquire) }
```

#### 反例

【D类·局部设计片段】用 `Ordering::Relaxed` 充当数据发布标志，在弱序架构下消费线程可能先读到 `READY == true` 却读到未同步的旧数据。

#### 例外与边界

- **无须手工编排原子协议的常规业务**：绝大多数常规业务并发状态（尤其是涉及多字段联动不变量的状态）优先使用 `Mutex`、`OnceLock` 或通道即可，无需手写无锁原子算法。

#### 参考资料

- [Rust Standard Library - `std::sync::atomic::Ordering`](https://doc.rust-lang.org/std/sync/atomic/enum.Ordering.html)（`STD` / `LANG`）
- [The Rustonomicon - Atomics](https://doc.rust-lang.org/nomicon/atomics.html)（`OFFICIAL`）

---

### RS-CON-004：不把无数据竞争等同于业务并发正确，并发测试必须验证最终共享状态与核心不变量

- **规则 ID**：`RS-CON-004`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --test concurrency`
- **自动化覆盖**：`state-gate::concurrency` 使用确定性 `Barrier`（零 `sleep`）验证多线程容量上限、关闭/释放竞态回归与最终状态守恒
- **自动化边界**：`state-gate::concurrency` 通过 `std::sync::Barrier` 同步多线程起跑（不使用 `thread::sleep` 时序），验证了并发下峰值活跃数不越界、全部线程结束后活跃数归零、完成总数守恒及关闭状态机契约；但有限次多线程压力测试**只能捕获暴露出的竞态缺陷，不能数学证明所有调度交错下绝对无竞态或死锁**，核心协议仍须结合设计评审与状态机分析。

#### 要求

1. **严禁将“编译通过无数据竞争”等同于“业务并发逻辑正确”**：Rust 借用检查与 `Send`/`Sync` 排除的是低级数据竞争（data race），**不排除逻辑竞态（race condition）**——例如先解锁读旧余额、再加锁扣款导致的超卖、重复扣减或丢失更新。
2. **并发测试必须断言最终共享状态与不变量**（如总完成数、峰值并发上限、最终余额/库存/活跃数归零、每个并发工作线程均正常 `join()`），而非仅断言“程序跑完没有崩溃”。
3. **禁止依赖 `thread::sleep` 制造偶然时序来宣称并发行为已得到证明**：优先使用 `Barrier`、通道握手机制、条件变量或可控测试钩子触发真实竞争与同步点。
4. 诚实陈述并发测试覆盖边界：绝不把跑通几十次多线程循环的测试结果包装为“已证明绝对无并发缺陷”。

#### 理由

两步分别加锁的“读-算-写”即使通过编译和 Clippy，也可能在并发下丢失更新；依赖 `sleep(100ms)` 的测试则既拖慢 CI 套件，又在负载波动时变成间歇性 flaky test。

#### 正例

【A类·合规样板】[`examples/state-gate/tests/concurrency.rs`](./examples/state-gate/tests/concurrency.rs) 使用 `std::sync::Barrier` 同步 4 个线程并发争抢容量为 2 的许可门禁，全部线程 `join()` 后精确断言 `active == 0`、`1 <= peak <= 2`、`total_completed == Ok(160)` 及 `close()` 返回精确汇总，同时通过 200 轮 `Barrier` 并发关闭 vs 显式 `release()` / RAII `Drop` 竞争回归与单元测试中的确定性旧竞态对照模型，验证单锁同步下绝不返回少计汇总，全程零 `thread::sleep`。

#### 反例

【D类·局部设计片段】用 `thread::sleep` 猜测后台线程已跑完且只断言“没 panic”：

```rust
// 反例：靠 sleep 猜时序，既未 join 线程也未校验共享状态最终不变量
std::thread::spawn(move || { /* update state */ });
std::thread::sleep(std::time::Duration::from_millis(50));
```

#### 例外与边界

- **需要验证超时机制本身的行为测试**：测试超时触发路径时，优先采用可控虚拟时钟（如生态提供的模拟时钟）或极短有界超时配合显式同步原语，不把长 `sleep` 当作线程同步手段。

#### 参考资料

- [The Rustonomicon - Data Races and Race Conditions](https://doc.rust-lang.org/nomicon/races.html)（`OFFICIAL`）
- [Rust Standard Library - `std::sync::Barrier`](https://doc.rust-lang.org/std/sync/struct.Barrier.html)（`STD`）

---

### 第11章 Future、异步运行时与任务管理

### RS-ASYNC-001：理解惰性 `Future` 轮询与运行时边界，严格区分 Rust 语言异步能力与 Tokio 等运行时特性

- **规则 ID**：`RS-ASYNC-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`LANG`、`STD`、`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：异步函数（`async fn`）、手写 `Future` 实现、公共库异步接口与运行时依赖声明；判定条件：不遗漏 `.await` 或显式调度而误以为调用 `async fn` 即已开始执行，公共库尽量保持运行时无关或显式通过 Cargo Feature / 文档声明所依赖的运行时（如 Tokio），文档与代码不将 Tokio 专属原语写成 Rust 语言内置保证；提交证据：评审记录确认 `Future` 均被正确驱动且运行时边界清晰。
- **自动化边界**：本仓库基础 `examples/` 保持零外部依赖，`ecosystem/async-lifecycle` 仅覆盖 Tokio 异步任务生命周期与背压专题；`rustc` 具备 `unused_must_use` 告警可提醒未使用的 `Future`，但运行时选型与跨运行时兼容性属于纯人工评审边界。

#### 要求

1. **牢记 Rust `Future` 是惰性的（lazy / pull-based）**（`LANG` / `STD`）：调用 `async fn` 仅构造一个状态机值，**在被 `.await`、提交给执行器（如 `tokio::spawn`）或显式轮询（`Future::poll`）之前，函数体内的代码一行都不会执行**。
2. **严格区分语言/标准库能力与第三方运行时能力**：
   - Rust 语言与标准库提供 `async`/`await` 语法、`core::future::Future`、`core::task::{Context, Poll, Waker}`、`Pin`；
   - 任务调度器（`spawn`）、异步 I/O 驱动、定时器（`sleep`/`timeout`）、异步锁、异步通道与 `select!` 宏由**具体异步运行时生态**（如 Tokio、smol、embassy 等，`ECOSYSTEM`）提供，彼此在任务调度、I/O 反应器与特性集合上并不自动互通。
3. **公共库审慎绑定运行时**：若纯协议或编解码库不直接依赖 I/O 驱动，优先采用 Sans-I/O 设计（参考 Microsoft `M-IMPL-IO`，`INDUSTRY`）或仅依赖标准 `Future` trait；若库确需依赖特定运行时（如 Tokio），必须在文档与 `Cargo.toml` 中明确声明所需运行时版本与最小 Feature 集合。

#### 理由

混淆“调用 `async fn`”与“后台开始执行”会导致关键异步任务被静默丢弃；而公共库在未明示的情况下暗中依赖 Tokio 运行时上下文（例如在内部调用 `tokio::spawn`），会让使用其他执行器或未初始化运行时的调用方在运行期直接 panic。

#### 正例

【E类·概念示意】（需异步运行时驱动）明确 `.await` 驱动惰性 `Future`，并在公共库文档中清晰标注运行时要求或采用纯同步状态机 + 异步外层适配：

```rust
// 概念示意：调用 async fn 后必须 .await 或交由运行时执行器调度，否则不会执行
async fn fetch_and_validate(client: &Client, id: u64) -> Result<Record, AppError> {
    let raw = client.fetch_raw(id).await?;
    parse_record(&raw) // 纯计算与校验逻辑保持同步、与运行时解耦
}
```

#### 反例

【E类·概念示意】忽略 `async fn` 返回的 `Future` 或将 `tokio::time::timeout` 误称为 Rust 标准库内置特性：

```rust
// 反例：仅调用 async fn 未 .await 且压制告警，审计上报根本不会执行！
let _ = send_audit_log(event);
```

#### 例外与边界

- **单运行时企业内部微服务（`APP`）**：明确选定单一运行时（如 Tokio）的业务服务可以直接使用该运行时的原生原语，不必为假设中的“未来替换执行器”强行封装一套低效的通用运行时抽象层。

#### 参考资料

- [The Rust Programming Language - Futures and the Async Syntax](https://doc.rust-lang.org/book/ch17-00-async-await.html)（`OFFICIAL`）
- [Rust Asynchronous Programming Book](https://rust-lang.github.io/async-book/)（`OFFICIAL`）
- [Tokio Official Documentation](https://tokio.rs/)（`ECOSYSTEM`）

---

### RS-ASYNC-002：禁止在异步执行器工作线程上执行长时间同步阻塞或重 CPU 计算，须合理隔离至专用阻塞池

- **规则 ID**：`RS-ASYNC-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`ECOSYSTEM`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有 `async fn` 及其同步调用链中的 I/O、睡眠、锁等待与计算密集循环；判定条件：异步上下文中不直接调用 `std::thread::sleep`、阻塞网络/数据库驱动、大文件同步读写或长时间不让出的 CPU 密集循环；长阻塞操作隔离到运行时阻塞线程池（如 `tokio::task::spawn_blocking`）或独立计算线程池（如 `rayon`），长纯计算循环适当安排让出点；提交证据：评审意见确认异步路径无阻塞调用且阻塞池并发有界。
- **自动化边界**：本仓库未接入异步运行时与运行期阻塞检测探针；`rustc` 无法区分同步函数是否会阻塞当前 OS 线程，必须通过人工评审与压测定位。

#### 要求

1. **禁止在异步工作线程中直接阻塞**：在协作式异步执行器（如 Tokio 多线程/单线程运行时）的任务中，严禁直接调用：
   - `std::thread::sleep`（应使用运行时异步定时器）；
   - 同步阻塞网络、同步数据库驱动、慢磁盘 `std::fs` 大文件读写；
   - 长时间等待外部条件变量或争用严重的重同步锁。
2. **正确隔离阻塞与重 CPU 负载**：
   - 无法避免的同步阻塞 I/O 或同步 SDK 调用，移交至运行时提供的专用阻塞线程池（例如 Tokio 的 `tokio::task::spawn_blocking`，`ECOSYSTEM`），并注意阻塞池并发有界与不可抢占中止特性（参见 `RS-ASYNC-006`）；
   - 重 CPU 密集型计算（加密、压缩、图像处理、大批量解析）应隔离至独立计算线程池（如 `rayon`）或按工作块插入合理让出点（参考 Microsoft `M-YIELD-POINTS`，`INDUSTRY`），防止饿死同一工作线程上成百上千个并发 I/O 任务。

#### 理由

协作式异步运行时通常只创建与 CPU 核心数相当的少量工作线程来复用成千上万并发任务；只要少数任务在工作线程上同步阻塞或长时间独占 CPU，同线程上的定时器、心跳与网络 I/O 就会全面停摆，引发雪崩超时。

#### 正例

【E类·概念示意】（基于 Tokio `ECOSYSTEM` 语义）将同步文件读取或重 CPU 校验移交 `spawn_blocking`，不占用异步工作线程：

```rust
// 概念示意（Tokio 生态）：隔离同步阻塞操作至专用阻塞池
async fn load_large_archive(path: PathBuf) -> Result<Vec<u8>, std::io::Error> {
    tokio::task::spawn_blocking(move || std::fs::read(path))
        .await
        .map_err(|join_err| std::io::Error::other(join_err.to_string()))?
}
```

#### 反例

【E类·概念示意】在 `async fn` 中直接调用 `std::thread::sleep` 等待重试退避，阻塞整个异步执行器工作线程：

```rust
// 反例：std::thread::sleep 会冻住整个 Tokio worker 线程，而非仅挂起当前任务
async fn bad_backoff() {
    std::thread::sleep(std::time::Duration::from_secs(2));
}
```

#### 例外与边界

- **短小且有界的内存计算**：结合执行器负载与延迟预算评估调度开销。请求循环启动前的一次初始化与频繁占用工作线程的阻塞调用应分别评审。

#### 参考资料

- [Tokio Documentation - Bridging with Sync Code & `spawn_blocking`](https://tokio.rs/tokio/topics/bridging)（`ECOSYSTEM`）
- [Microsoft Pragmatic Rust Guidelines - Performance (`M-YIELD-POINTS`)](https://microsoft.github.io/rust-guidelines/guidelines/performance/index.html)（`INDUSTRY`）

---

### RS-ASYNC-003：谨慎在异步路径中选择同步锁与异步锁，禁止在无充分理由下持同步锁跨越 `.await`

- **规则 ID**：`RS-ASYNC-003`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`STD`、`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：`async fn` 与 `async` 块中对 `std::sync::Mutex`/`RwLock` 及运行时异步锁（如 `tokio::sync::Mutex`）的全部加锁点；判定条件：同步锁守卫（`std::sync::MutexGuard`）必须在任何 `.await` 之前在独立作用域或显式 `drop(guard)` 中释放，仅保护极短内存状态读写时优先使用同步锁，仅当确实需要跨 `.await` 串行化 I/O 资源且已审查死锁与取消影响时才选用异步锁或改为 Actor/通道；提交证据：评审记录确认无持同步锁跨 `.await`（包括编译器未报错的单线程执行器路径）。
- **自动化边界**：本仓库当前未接入针对 `clippy::await_holding_lock` 的专用异步反例夹具；多线程 `tokio::spawn` 下 `MutexGuard: !Send` 可在编译期拦截部分错误，但单线程/未 `spawn` 的 `async fn` 不会被 `!Send` 拦住，必须人工评审。

#### 要求

1. **严禁持有 `std::sync::MutexGuard` / `RwLockGuard` 跨越 `.await`**：
   - 在多线程工作窃取执行器中，任务在 `.await` 恢复时可能调度到另一线程，且持锁挂起会长期阻塞试图获取同一同步锁的其他工作线程，极易引发执行器死锁；
   - 在单线程执行器中，若持锁任务挂起，同一线程上的另一任务又阻塞等待该锁，持锁任务可能无法恢复并释放锁，从而死锁。编译通过不证明调度可以继续。
2. **正确选择同步锁、异步锁与消息传递（Tokio 官方实践，`ECOSYSTEM`）**：
   - **仅保护内存数据结构（不跨 `.await`）**：优先使用同步 `std::sync::Mutex`（锁内迅速读写并立即释放，比异步锁开销更低），注意用花括号 `{ let mut g = lock.lock()?; ... }` 收窄守卫生命周期，不要依赖隐式末尾析构；
   - **必须跨 `.await` 独占访问异步 I/O 资源**（如复用同一网络连接执行多步异步握手）：优先评估“单任务独占资源 + 有界消息通道（Actor 模式）”，确需跨 `.await` 持锁时才使用运行时异步锁（如 `tokio::sync::Mutex`），并严防两把异步锁互等死锁及持锁取消后的中间状态不一致。

#### 理由

把所有锁一律换成异步 `tokio::sync::Mutex` 会徒增调度复杂度并放大临界区；而在 `async fn` 中无意让同步 `MutexGuard` 活过 `.await` 则是 Rust 异步服务中最经典的线上全员卡死根因之一。

#### 正例

【E类·概念示意】用独立块作用域在 `.await` 前明确释放同步锁守卫：

```rust
async fn increment_and_send(state: &std::sync::Mutex<u64>, client: &Client) -> Result<(), AppError> {
    let next_seq = {
        let mut guard = state.lock().map_err(|_| AppError::LockPoisoned)?;
        *guard += 1;
        *guard
    }; // MutexGuard 在此处确定释放，不跨越下面的 .await
    client.send_sequence(next_seq).await
}
```

#### 反例

【E类·概念示意】持同步锁跨越 `.await`（即使在单线程执行器下能编译通过，也可能与同线程并发任务发生死锁）：

```rust
// 反例：guard 跨越了 .await 点！
async fn bad_hold_sync_lock(state: &std::sync::Mutex<u64>, client: &Client) -> Result<(), AppError> {
    let mut guard = state.lock().map_err(|_| AppError::LockPoisoned)?;
    *guard += 1;
    client.send_sequence(*guard).await // 持同步锁挂起！
}
```

#### 例外与边界

- **绝对无并发争用的测试夹具除外原则**：生产异步代码不存在无理由持同步锁跨 `.await` 的例外。

#### 参考资料

- [Tokio Tutorial - Shared State (On using `std::sync::Mutex` vs `tokio::sync::Mutex`)](https://tokio.rs/tokio/tutorial/shared-state)（`ECOSYSTEM`）
- [Clippy Lint - `await_holding_lock`](https://rust-lang.github.io/rust-clippy/stable/index.html#await_holding_lock)（`TOOL`）

---

### RS-ASYNC-004：受控管理已派生异步任务的句柄、错误传播与生命周期，不得误以为丢弃 `JoinHandle` 会取消任务

- **规则 ID**：`RS-ASYNC-004`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`ecosystem/async-lifecycle/src/lib.rs`、`ecosystem/async-lifecycle/tests/async-lifecycle.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --test async-lifecycle`
- **自动化覆盖**：`ecosystem/async-lifecycle`（`tokio 1.54.2`）验证 `drop(JoinHandle)` 仅分离而非取消、`AbortHandle::abort` 中止及 `JoinError` 传播
- **自动化边界**：独立生态工作区 `ecosystem/async-lifecycle`（依赖 `tokio 1.54.2`）已通过运行期测试验证“丢弃 `JoinHandle` 仅 detach 而任务仍执行副作用”、“通过 `AbortHandle` 显式取消并触发 RAII 析构”、“`abort()` 与正常完成竞争”以及 `JoinSet` 回收业务错误与 `JoinError::is_panic()`；但真实线上服务中所有 `spawn` 点的归属与监督拓扑仍须人工评审。

#### 要求

1. **严禁误以为“丢弃 Tokio `JoinHandle` 会自动取消已调度任务”**（`ECOSYSTEM`，Tokio 官方文档明确说明）：
   - 丢弃 `JoinHandle` 仅**分离（detach）**该后台任务，任务仍可能在运行时中执行并产生副作用，但调用方彻底失去了等待其完成、接收其错误或直接取消的句柄；
   - 若调用方需要保留取消控制权而移交或释放主句柄，可先通过 `handle.abort_handle()` 获取轻量 `AbortHandle`（注意：`abort()` 请求可能与任务恰好正常完成发生竞争，后续 `await` 既可能返回 `Err(JoinError)` [cancelled]，也可能返回已完成时的 `Ok(val)`）。
2. **后台任务必须具备明确的归属与结束条件**：
   - 避免随处“发射后不管（fire-and-forget）”地调用 `spawn(...)` 并直接丢弃句柄，否则服务关闭或请求失败时会遗留持续消耗连接与内存的孤儿任务；
   - 优先通过任务集合（如 Tokio `JoinSet`）、有界任务监督者或统一优雅关闭信号追踪所有已派生任务。
3. **显式处理任务结果与 panic**：`await` 任务句柄后需同时处理外层 `JoinError`（任务被取消或内部 panic）与内层业务 `Result<T, E>`；对确需独立运行的后台守护任务，必须在任务内部最外层统一捕获并记录业务错误与退出原因（参见 `RS-OBS-003`）。
4. 了解 `tokio::spawn` 等多线程执行器的 `Send + 'static` 约束根源：任务可能跨线程迁移且独立于父栈帧存活，因此需传递拥有所有权的数据或 `Arc<T>`，不要为了满足 `'static` 滥用 `Box::leak`。
5. 监督者本身也要有人等待。样板中显式关闭会等待监督者，区分监督者 panic 与取消。丢弃 runner 或尚未完成的关闭 Future 只请求取消，由仍在运行的监督者负责回收。运行时退出或监督者异常时不能承诺拿到完整汇总。

#### 理由

失控的“发射后不管”后台任务会导致关闭时写入被截断、错误悄无声息消失、高流量下内存与数据库连接无限增长。

#### 正例

【A类·合规样板】（Tokio `1.54.2` `ECOSYSTEM`）参见 [`ecosystem/async-lifecycle/src/lib.rs`](./ecosystem/async-lifecycle/src/lib.rs) 中 `BoundedJobRunner` 使用 `JoinSet` 统一追踪所有派生任务、逐项统计 `Ok(Ok(_))` / `Ok(Err(_))` / `JoinError::is_panic()` / `JoinError::is_cancelled()`，并在 [`ecosystem/async-lifecycle/tests/async-lifecycle.rs`](./ecosystem/async-lifecycle/tests/async-lifecycle.rs) 中对照验证 `drop(handle)` 的 detach 行为与 `AbortHandle::abort()` 的显式取消及竞争分支。

#### 反例

【E类·概念示意】在超时后直接丢弃 `JoinHandle`，误以为后台请求已被停止：

```rust
// 反例：直接丢弃 handle 只是 detach，run_expensive_sync 仍在后台继续运行并产生副作用！
let handle = tokio::spawn(run_expensive_sync(req));
drop(handle);
```

#### 例外与边界

- **经架构登记的进程级长生命周期守护任务**：如全局指标采集循环，须绑定顶层 `CancellationToken` / 关闭通道并在进程退出阶段显式 `await` 其收敛。

#### 参考资料

- [Tokio API Documentation - `tokio::task::JoinHandle`](https://docs.rs/tokio/1.54.2/tokio/task/struct.JoinHandle.html)（`ECOSYSTEM`）
- [Tokio `JoinSet` 的等待、取消与析构](https://docs.rs/tokio/1.54.2/tokio/task/struct.JoinSet.html)（`ECOSYSTEM`）

---

### 第12章 取消、超时、重试、背压与资源释放

### RS-ASYNC-005：明确区分丢弃 `Future` 与中止已调度任务，在 `select!`/超时路径严格审查 Cancellation Safety

- **规则 ID**：`RS-ASYNC-005`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`LANG`、`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有 `select!` 宏分支、`timeout(...)` 包裹的 `Future` 及自定义多阶段 `async fn`；判定条件：在循环中使用 `select!` 时，未完成分支被丢弃不会丢失已读半包数据或破坏状态机不变量（使用具备 cancel safety 的操作，或将需跨轮保活的 `Future` 移出循环并通过 `&mut fut` 轮询），并在关键异步 API 文档中注明是否 cancel-safe；提交证据：评审记录说明 `select!` 各分支的取消安全性。
- **自动化边界**：本条为纯人工评审规则；Cancellation Safety 属于异步状态机语义契约，编译器无法自动证明被丢弃的 `Future` 不曾消耗部分输入缓冲。

#### 要求

1. **区分三类取消与借用语义**：
   - **丢弃拥有的普通 `Future`**：销毁状态机时释放其仍持有的资源，不再轮询它。已派生的独立任务、已发出的请求和写入可能继续生效。`select!` 选中其他分支时要核实被丢弃的究竟是什么；
   - **仅丢弃 `&mut Future` 借用（不销毁底层 `Future`）**：在 `loop { select! { ... } }` 中将 `Future` 在循环外 `tokio::pin!(fut)` 并以 `&mut fut` 轮询时，另一分支先就绪只会结束本轮对 `&mut fut` 的借用，**不会丢弃底层 `Future` 状态机**，下一轮循环可继续推进；
   - **中止已调度任务（`JoinHandle::abort()` / `AbortHandle::abort()`）**：请求运行时在可取消时销毁任务，不会抢占正在执行的同步代码。保留并等待 `JoinHandle`，按实际结果区分正常完成、业务失败、panic 与取消。
2. **严格审查 Cancellation Safety（取消安全性）**：
   - 某个异步操作若在“已消耗部分数据/已执行前半段副作用、但尚未返回最终结果”时被丢弃会造成数据丢失或状态撕裂，则它是 **非 cancel-safe** 的（例如部分读入局部缓冲的组合读取 `read_exact`、多步未提交的异步写入流程）；
   - 在 `loop { select! { ... } }` 中，**禁止把非 cancel-safe 的新建 `Future` 直接放在循环内联分支中**；应改用文档确认 cancel-safe 的操作（如部分读取到外部持久化缓冲、等待 `&mut JoinHandle`），或将长寿命 `Future` 在循环外 `pin!` 后于循环内借用轮询。
3. **取消后保持共享状态一致性**：跨 `.await` 修改共享结构或外部协议状态时，确保在任意 `.await` 处被取消都不会留下半更新损坏状态（必要时配合 RAII 守卫在 `Drop` 中回滚内存中间状态）。

#### 理由

在循环 `select!` 中误把非 cancel-safe 的分帧读取直接作为分支，另一分支（如心跳定时器）每次触发都会丢弃并重建读取 `Future`，导致已从 TCP 流读走的前半帧字节永久丢失、协议流彻底错位。

#### 正例

【E类·概念示意】（Tokio `ECOSYSTEM`）将可跨轮保留的缓冲区放在循环外，或仅对具备取消安全性的 `&mut JoinHandle` / 外部缓冲读取执行 `select!`：

```rust
// 概念示意：&mut handle 在 tokio::select! 中具备 cancel safety，
// 另一分支先就绪时不会丢弃任务本身，后续仍可继续 await 该 handle。
tokio::pin!(worker_handle);
loop {
    tokio::select! {
        res = &mut worker_handle => { handle_result(res); break; }
        _ = heartbeat.tick() => { emit_heartbeat(); }
    }
}
```

#### 反例

【E类·概念示意】在循环内每次重新创建含内部缓冲的多步读取 `Future` 放入 `select!`：

```rust
// 反例：每当 tick 先触发，read_frame_into_local_buf 被丢弃，已读出的半帧数据直接丢失！
loop {
    tokio::select! {
        frame = read_frame_into_local_buf(&mut stream) => { process(frame?); }
        _ = tick.tick() => { report_metrics(); }
    }
}
```

#### 例外与边界

- **一次性竞态后立刻销毁整个连接/会话**：若超时或取消后直接关闭底层连接且不再复用该流，局部缓冲丢弃不会污染后续帧，但仍须确保内存与外部状态一致。

#### 参考资料

- [Tokio Documentation - `tokio::select!` Cancellation Safety](https://docs.rs/tokio/1.54.2/tokio/macro.select.html#cancellation-safety)（`ECOSYSTEM`）

---

### RS-ASYNC-006：为外部异步操作设置显式超时与协作式取消边界，认知超时不等于远端未执行及已启动阻塞任务不可抢占中止

- **规则 ID**：`RS-ASYNC-006`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`ecosystem/async-lifecycle/src/lib.rs`、`ecosystem/async-lifecycle/tests/async-lifecycle.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --test async-lifecycle`
- **自动化覆盖**：`ecosystem/async-lifecycle` 使用 Tokio 虚拟时钟验证客户端超时返回 `TimedOut` 不代表远端副作用未发生
- **自动化边界**：`ecosystem/async-lifecycle` 使用 Tokio 确定性虚拟时钟（`start_paused = true`，零 wall-clock `sleep`）验证了“客户端 `timeout` 返回 `TimedOut` 时，超时前已执行的外部副作用已经真实发生”；但生产服务中每个远端调用是否遗漏超时配置、以及协作取消标志与阻塞池回收策略仍须人工评审。

#### 要求

1. **所有外部网络与跨进程等待必须设定有界超时（或继承上游截止时间 Deadline）**：严禁对远程 HTTP/RPC/数据库连接或锁等待执行无时限 `await`，防止下游挂起耗尽连接池与任务槽位。 Tokio `timeout` 依赖 Future 交还执行权。一次 `poll` 长时间不返回可能超过期限仍成功完成，不能把它当成硬实时上限。
2. **认知“超时 ≠ 远端操作没有成功”**：客户端在等待响应期间超时返回，只能说明“在截止时间内未收到确定回执”——远端服务器可能已经执行并提交了写操作（如扣款、创建订单）；对写操作超时必须按“结果未知”处理，遵循幂等键查询核验，严禁盲目当作未发生而重复发起非幂等写入。
3. **认知 `spawn_blocking` 的中止边界**（`ECOSYSTEM`，Tokio 文档明确说明）：对于尚未开始执行的 `spawn_blocking` 任务，调用 `abort()` **可能**阻止其启动（但不能作为强保证，因可能与工作线程取出任务竞争）；而**一旦阻塞闭包已在 OS 线程中开始运行，通常无法通过 `abort()` 强制抢占终止**；长耗时阻塞工作必须通过协作式取消标志（如共享 `AtomicBool`）定期检查并主动退出、释放资源。

#### 理由

无超时调用会在下游抖动时迅速积压成千上万挂起任务；而把“写请求超时”误判为“远端未执行”并换新请求号重试，是分布式系统产生重复扣款与脏数据的头号元凶。

#### 正例

【A类·合规样板】（Tokio `1.54.2` `ECOSYSTEM`）[`ecosystem/async-lifecycle/tests/async-lifecycle.rs`](./ecosystem/async-lifecycle/tests/async-lifecycle.rs) 中 `timeout_does_not_prove_remote_side_effect_never_happened` 使用确定性虚拟时钟证明 `run_with_timeout` 超时返回 `Err(RunnerError::TimedOut)` 时，外部副作用计数仍为 `1`（调用方必须按结果未知核验）；对阻塞计算则传入协作取消标志：

```rust
// 【D类·局部设计片段】协作式取消允许正在运行的阻塞循环及时、安全地退出并释放资源
fn scan_chunks_cancellable(chunks: &[Chunk], cancelled: &std::sync::atomic::AtomicBool) -> Result<Summary, CancelError> {
    for chunk in chunks {
        if cancelled.load(std::sync::atomic::Ordering::Acquire) {
            return Err(CancelError::Cancelled);
        }
        process_chunk(chunk)?;
    }
    Ok(Summary::done())
}
```

#### 反例

【E类·概念示意】对支付扣款接口超时后不做状态查询，直接生成新订单号重新扣款；或指望 `spawn_blocking_handle.abort()` 立刻停掉已经开始运行的 60 秒同步加密循环。

#### 例外与边界

- **明确长连接流订阅（如消息消费循环、SSE/WebSocket 监听）**：连接本身无固定总时长上限，但仍须配置心跳检测、读空闲超时及受控关闭信号。

#### 参考资料

- [Tokio API Documentation - `tokio::task::spawn_blocking`](https://docs.rs/tokio/1.54.2/tokio/task/fn.spawn_blocking.html)（`ECOSYSTEM`）
- [Tokio 超时的轮询边界](https://docs.rs/tokio/1.54.2/tokio/time/fn.timeout.html)（`ECOSYSTEM`）

---

### RS-ASYNC-007：重试策略必须以幂等性为前提并配置最大次数、截止时间与退避，防范部分成功与重复副作用

- **规则 ID**：`RS-ASYNC-007`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`OFFICIAL`、`ECOSYSTEM`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有重试循环、客户端自动重试中间件及批量失败补偿逻辑；判定条件：仅对可重试瞬时错误且具备幂等保证（或携带相同幂等键）的操作启用重试，必须显式设定最大重试次数（如 `RetryCount` 校验）、总截止时间与带抖动（jitter）的指数退避，且不可重试业务错误（参数非法、鉴权失败、余额不足）立即终止不重试；提交证据：评审记录标明幂等依据、重试上界与部分成功处理方案。
- **自动化边界**：本条为纯人工评审规则；`retry-config` 样板已验证重试次数配置范围与状态保持，但具体远端接口是否满足幂等性及退避抖动策略仍须设计与评审把关。

#### 要求

1. **无幂等前提禁止自动重试写操作**：只读查询或携带稳定幂等键且服务端按原键去重的写操作方可自动重试；对无幂等保护的扣费、发信、发券等副作用操作，超时或网络断开后必须先核验状态或交由显式补偿流程处理。
2. **重试必须四要素齐全**：
   - **明确的错误分类**：仅重试瞬时故障（连接重置、503、限流、乐观锁冲突），**绝不重试确定性客户端/业务错误**（400、401、403、格式错误）；
   - **有界最大次数**：严禁无限 `loop` 重试；
   - **总截止时间（deadline）**：防止多次重试累加超过上游调用方超时预算；
   - **带随机抖动的指数退避（exponential backoff + jitter）**：防止故障恢复瞬间所有客户端同步重击引发惊群（thundering herd）。
3. **直面部分成功（partial success）**：批量或跨系统调用出现部分子项成功、部分失败时，严禁假装整体成功或盲目全量重做已成功子项，必须明确记录进度或执行补偿。

#### 理由

对非幂等写操作盲目重试会造成重复扣款，无退避的密集重试会把本已过载的下游彻底打死，而忽略总截止时间则会造成“上游早已超时放弃、下游仍在徒劳重试”的级联雪崩。

#### 正例

【E类·概念示意】结合最大次数、总截止时间、可重试错误判定与原幂等键执行受控重试：

```rust
// 概念示意：重试携带同一个 idempotency_key，受 max_attempts 与 deadline 双重约束
for attempt in 0..=max_retries {
    match send_with_key(&idempotency_key, &payload).await {
        Ok(resp) => return Ok(resp),
        Err(err) if err.is_retryable() && attempt < max_retries && now() < deadline => {
            wait_backoff_with_jitter(attempt, deadline).await;
        }
        Err(err) => return Err(err),
    }
}
```

#### 反例

【E类·概念示意】对任意 `Err(_)` 无退避、无次数上限地死循环重试，且每次重试重新生成新的请求 ID。

#### 例外与边界

- **本地内存乐观锁/CAS 重试**：如无锁计数器的 `compare_exchange` 循环不涉及外部副作用，但仍应留意高竞争退让与上界保护。

#### 参考资料

- [AWS Architecture Blog / Industry Best Practice - Timeouts, Retries and Backoff with Jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)（`INDUSTRY`）

---

### RS-ASYNC-008：对并发任务与异步通道施加有界队列和背压限制，并实现可等待回收的优雅关闭

- **规则 ID**：`RS-ASYNC-008`
- **约束等级**：【强制】
- **适用场景**：`APP`、`INFRA`、`LIB`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env AsyncRuntime`
- **规则依据**：`ECOSYSTEM`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`ecosystem/async-lifecycle/src/lib.rs`、`ecosystem/async-lifecycle/tests/async-lifecycle.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --test async-lifecycle`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --doc`
- **自动化覆盖**：`ecosystem/async-lifecycle` 集成测试验证 `QueueFull`、满载取消、`JoinSet` 并发上限、排空与终态对账，doctest 演示批处理调用
- **自动化边界**：`ecosystem/async-lifecycle`（依赖 `tokio 1.54.2`）通过集成测试验证了有界 `mpsc::channel` 的 `QueueFull` 背压拒绝、`JoinSet` 并发峰值不越界、优雅关闭排空在途任务及取消关闭释放 RAII 计数；但生产服务停机超时阈值与底层外部连接刷新顺序仍须人工评审。

#### 要求

1. **优先使用有界通道与显式并发上限**：
   - 生产者-消费者链路默认使用**有界队列**（如 `tokio::sync::mpsc::channel(bound)` 或标准库 `std::sync::mpsc::sync_channel(bound)`），使下游处理变慢时自然向上游传导背压（backpressure），或通过 `try_send` 明确快速拒绝/限流；
   - **禁止在面向外部流量的请求链路中默认使用无界通道（`unbounded_channel`）**，亦禁止对任意大小的外部列表无上限循环 `spawn` 并发任务（应通过信号量 `Semaphore`、`PermitGate` 或有界并发流限制同时在途数）。
   - 等待空位时仍须能响应取消。样板约定成功入队才计入 `accepted`，等待调度的 `queued` 只是中间状态。首次轮询才算 `started`。正常取得最终汇总时，`accepted = succeeded + business_failed + panicked + cancelled`，其中 `cancelled_before_start = accepted - started` 已包含在 `cancelled` 内。
2. **规范优雅关闭（graceful shutdown）顺序**：收到退出信号（如 `SIGTERM` / `Ctrl+C`）后，依次执行：
   1. 停止接收新流量或新任务；
   2. 广播协作式关闭信号；
   3. 在有界停机窗口内等待在途关键任务收敛；
   4. 显式 `flush` / `close` 缓冲与外部连接，最后再退出进程并报告未收敛任务。

#### 理由

无界排队可能耗尽内存。关闭时若未等待任务结束，就无法从关闭结果判定请求和日志是否已完成。

#### 正例

【A类·合规样板】有界并发与优雅排空在纯标准库侧参见 [`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 中的 `PermitGate`，在 Tokio 异步侧参见 [`ecosystem/async-lifecycle/src/lib.rs`](./ecosystem/async-lifecycle/src/lib.rs) 中的 `BoundedJobRunner`（有界 `mpsc::channel`，`try_submit` 满队列立即拒绝，有限批处理 `run_bounded_batch` 等待容量，以 `JoinSet::len` 限制峰值并发、关闭提交通道后经 `JoinSet` 排空所有在途任务并确认 `active_at_shutdown == 0`）。 两项容量均限制在 `1..=Semaphore::MAX_PERMITS`。通道上限取自 Tokio，样板对并发数采用同一保守上限。取消不能回滚已经发生的副作用。

#### 反例

【E类·概念示意】对外部批量请求数组的每个元素无上限直接 `tokio::spawn`，或使用无界通道缓存所有待发送事件——下游短暂抖动即导致内存暴涨 OOM。

#### 例外与边界

- **总量静态有界且极小的控制面消息通道**：例如固定数量工作线程向协调者发送单次停机回执，若最大消息数在架构上严格受固定常量约束并有注释说明，可使用无界通道避免发送端死锁。

#### 参考资料

- [Tokio 有界通道](https://docs.rs/tokio/1.54.2/tokio/sync/mpsc/fn.channel.html)（`ECOSYSTEM`）
- [Tokio 信号量上限](https://docs.rs/tokio/1.54.2/tokio/sync/struct.Semaphore.html#associatedconstant.MAX_PERMITS)（`ECOSYSTEM`）

- [Tokio Tutorial - Channels & Graceful Shutdown](https://tokio.rs/tokio/topics/shutdown)（`ECOSYSTEM`）

---

## 第五篇 底层与跨语言工程

### 第13章 Unsafe Rust、安全抽象与不变量

### RS-UNSAFE-001：仅在安全 Rust 无法表达或有实测证据支撑的底层边界使用 `unsafe`，并最小化 `unsafe` 块范围

- **规则 ID**：`RS-UNSAFE-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：仓库内任何新增 `unsafe` 代码及无 `unsafe` 需求 crate 的 `#![forbid(unsafe_code)]` / `#![deny(unsafe_code)]` 声明；判定条件：无底层 FFI/内存原语需求的应用与普通业务 crate 默认声明 `#![forbid(unsafe_code)]`；确需 `unsafe` 时必须先论证为何安全 Rust 无法满足（或提供实测剖析证明优化收益显著），并将 `unsafe` 隔离到最小私有边界；提交证据：PR 说明包含必要性论证、替代方案对比或基准证据。
- **自动化边界**：本仓库通过 `repo_checks.py` 检查现有基础样板 crate 根声明了 `#![forbid(unsafe_code)]`（不在根 Workspace 永久全局封死，以便未来底层样板可受控启用）；但一处新增 `unsafe` 的业务必要性与安全替代可行性仍属纯人工评审。

#### 要求

1. **默认不使用 `unsafe`**（参考 Microsoft `M-UNSAFE`，`INDUSTRY`）：常规业务应用与普通库 crate 应在 crate 根显式声明 `#![forbid(unsafe_code)]`（或允许特定子模块受控启用时的 `#![deny(unsafe_code)]`）。
2. 仅在以下三类经评审确认的合理场景中允许引入 `unsafe`：
   - 与 C / 操作系统 / 硬件接口交互（FFI、系统调用、内存映射）；
   - 实现安全 Rust 无法表达的底层数据结构或并发原语；
   - 经真实性能剖析确认的热路径瓶颈，且安全写法无法消除关键开销并有复现基准对比。
3. **严禁仅为绕过借用检查器、消除生命周期报错或“感觉能更快”而引入 `unsafe`**（参见 `RS-AGT-006`）。
4. 将 `unsafe` 封装在**最小私有模块与最小 `unsafe {}` 块**内，仅在内部能够完全兜住所有安全前提时才对外暴露安全抽象；若底层接口必须由调用方担保无法在运行期/类型系统完全检查的前提（例如接收外部裸指针和外部长度），则**绝不能强行包装成安全函数**，必须诚实保持为 `unsafe fn` 并完整文档化 `# Safety`。

#### 理由

`unsafe` 并不关闭借用检查器，而是将五类编译器无法自动核验的内存安全义务（解引用原始指针、调用 `unsafe fn`/FFI、访问可变静态变量、实现 `unsafe trait`、访问 union 字段）移交给人来担保；一旦违反这些操作或语言规则要求的安全前提，就可能引入未定义行为（UB）。

#### 正例

【A类·合规样板】本仓库全部四套纯标准库业务样板（`retry-config`、`label-catalog`、`quota-ledger`、`state-gate`）均在 crate 根显式声明 `#![forbid(unsafe_code)]`，以 100% 安全 Rust 实现全部功能。

#### 反例

【E类·概念示意】在未经剖析的普通遍历中为了省去一次切片边界检查直接使用 `slice.get_unchecked(i)`，一旦索引计算存在 off-by-one 缺陷立刻触发越界读取 UB。

#### 例外与边界

- **底层系统库 / 嵌入式驱动 / FFI 封装 crate**：核心职责即操作硬件或外部 ABI，可在 crate 内划分受控的 `raw` / `sys` 子模块集中封装 `unsafe`，其余高层模块保持安全代码。

#### 参考资料

- [The Rust Programming Language - Unsafe Rust](https://doc.rust-lang.org/book/ch20-01-unsafe-rust.html)（`OFFICIAL`）
- [The Rustonomicon - Meet Safe and Unsafe](https://doc.rust-lang.org/nomicon/meet-safe-and-unsafe.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Correctness (`M-UNSAFE`)](https://microsoft.github.io/rust-guidelines/guidelines/correctness/)（`INDUSTRY`）

---

### RS-UNSAFE-002：所有 `unsafe` 块须附 `// SAFETY:` 说明，所有公开 `unsafe fn`/`unsafe trait` 须在文档 `# Safety` 写明调用方前提，且在 Edition 2024 显式隔离 `unsafe fn` 内危险操作

- **规则 ID**：`RS-UNSAFE-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：全部 `unsafe { ... }` 块、`unsafe fn`、`unsafe trait`、`unsafe impl` 定义与文档注释；判定条件：每个 `unsafe` 块紧邻 `// SAFETY:` 注释逐条证明为何满足被调操作的安全前提（而非空洞的“这里是安全的”），每个 `unsafe fn`/`unsafe trait` 文档包含 `# Safety` 小节列全调用方义务，`unsafe fn` 体内危险操作均包裹在最小显式 `unsafe {}` 块中（配合 Edition 2024 默认 `warn` 的 `unsafe_op_in_unsafe_fn`）；提交证据：人工安全审查逐条核对前提与实现一致。
- **自动化边界**：Edition 2024 中 `rustc` 默认以 `warn` 启用 `unsafe_op_in_unsafe_fn`（Clippy 亦有 `undocumented_unsafe_blocks` 属 `restriction` 组）；但注释内容是否真正在逻辑上成立、是否遗漏隐含前提，只能由人工安全审查确认。

#### 要求

1. **区分 `unsafe` 的四种语法职责**：
   - `unsafe fn` / `unsafe trait`：**声明存在编译器无法检查的安全前提**，将遵守前提的责任交给调用方 / 实现方；
   - `unsafe { ... }` / `unsafe impl`：**宣称开发者已人工核实全部安全前提得到满足**。
2. **Rust 2024 的 `unsafe_op_in_unsafe_fn` 行为（`TOOL` / `OFFICIAL`）**：自 Rust Edition 2024 起，`unsafe_op_in_unsafe_fn` lint **默认处于 `warn` 级别**（在 `-D warnings` 下会阻断），要求 `unsafe fn` 函数体内部的每一个不安全操作都必须显式放进独立的 `unsafe { ... }` 块中，把“对外声明不安全接口”与“内部执行不安全操作”彻底解耦。
3. **强制编写实质性的 `// SAFETY:` 与 `# Safety` 契约**：
   - 每个 `unsafe { ... }` 与 `unsafe impl` 上方必须紧跟 `// SAFETY:` 注释，逐项对应被调用操作要求的前提并指出为何在当前上下文必然成立；
   - 每个公开 `unsafe fn` / `unsafe trait` 的 rustdoc 必须包含 `# Safety` 小节，精确列出调用方或实现方必须满足的每一条前提。

#### 理由

没有逐条对应前提的 `unsafe` 块在几个月后的重构中极易被打破；而在 `unsafe fn` 内部显式包裹最小 `unsafe {}` 块，能防止维护者在修改函数体其他普通代码时意外引入未审查的不安全调用。

#### 正例

【D类·局部设计片段】Edition 2024 风格：`unsafe fn` 文档明示 `# Safety` 前提，函数体内仅将真正的不安全操作包裹在带 `// SAFETY:` 说明的最小 `unsafe {}` 块内：

```rust
/// 读取已由调用方保证在边界内的切片元素。
///
/// # Safety
/// 调用方必须保证 `index < slice.len()`。
pub unsafe fn read_in_bounds(slice: &[u8], index: usize) -> u8 {
    // SAFETY: 调用方已依据函数 `# Safety` 契约保证 `index < slice.len()`，
    // 因而指针偏移位于同一分配对象边界内且指向已初始化的 `u8`。
    unsafe { *slice.get_unchecked(index) }
}
```

#### 反例

【D类·局部设计片段】缺少 `# Safety` 文档、在 `unsafe fn` 体内裸调不安全操作、以及写出毫无证明力的 `// SAFETY: safe` 注释。

#### 例外与边界

- 无例外：凡引入 `unsafe`，必须具备完整安全契约与审查记录。

#### 参考资料

- [The Rust Edition Guide - Rust 2024 `unsafe_op_in_unsafe_fn`](https://doc.rust-lang.org/edition-guide/rust-2024/unsafe-op-in-unsafe-fn.html)（`OFFICIAL` / `TOOL`）
- [Rust API Guidelines - Documentation (`C-SAFETY`)](https://rust-lang.github.io/api-guidelines/documentation.html)（`OFFICIAL`）

---

### RS-UNSAFE-003：严守原始指针有效性、对齐、别名、`MaybeUninit` 初始化与手工 `Send`/`Sync` 实现的 soundness 契约

- **规则 ID**：`RS-UNSAFE-003`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有原始指针解引用/转换、`MaybeUninit<T>` 初始化流程、`transmute` 及 `unsafe impl Send/Sync`；判定条件：指针解引用满足非空、对齐、指向有效分配、已初始化与无别名冲突；未初始化内存统一使用 `MaybeUninit<T>`（严禁对未初始化内存构造 `&T`/`&mut T`）；安全抽象对**所有**满足其公开安全签名的调用序列均保持 soundness（包含 panic 与 `mem::forget`）；手工 `Send`/`Sync` 逐项验证泛型边界与内部可变性；提交证据：逐项安全检查清单与审查人签核。
- **自动化边界**：本条为纯人工评审规则；`rustc` 无法验证 `unsafe` 代码块内部的指针有效性、别名合法性与未初始化状态。

#### 要求

1. **严守引用有效性、对齐、零大小类型（ZST）与 `UnsafeCell` 别名红线（Rust Reference `behavior-considered-undefined.html`，`LANG`）**：
   - 构造引用时需满足非空、对齐与所指类型的有效性要求。非零大小的访问需要有效且足够长的存储。`bool` 的位模式只能为 0 或 1，结构体填充字节与 `MaybeUninit<T>` 的要求不同。有效 `&mut T` 要避免冲突访问；
   - **共享引用下的写入边界**：共享借用期间，只有通过合法的 `UnsafeCell` 表示才能在相应位置使用内部可变性，仍须避免数据竞争和冲突借用。底层存储含有 `UnsafeCell` 不会放宽已经借出的普通 `&T` 对 `T` 的要求。完整别名模型仍在研究中，不将特定实验模型当作稳定保证；
   - **零大小类型（ZST）特殊边界**：即使 `size_of::<T>() == 0` 或切片 `len == 0`，引用与 `slice::from_raw_parts` 依然要求指针**非空且满足对齐**（通常使用 `NonNull::dangling()`），裸空指针同样违背有效性前提；
   - **严禁使用已废弃的 `mem::uninitialized()` 或对未初始化缓冲先转成 `&mut [T]` 再写入**：必须使用 `std::mem::MaybeUninit<T>`（Rust `1.36.0` 稳定），通过原始指针写入全部元素后再调用 `assume_init()`。
2. **安全抽象的 Soundness 铁律**：一旦一个 `unsafe` 实现对外暴露为**安全函数或安全类型**，它必须对**任意安全 Rust 调用方能构造出的所有合法参数组合、重入回调、panic 展开及 `mem::forget` 泄漏**都绝不触发 UB；若安全接口允许外部安全代码触发 UB，该抽象本身即为 **unsound**（属于严重缺陷）。注意：编译通过、单元测试通过或单次 Miri 运行通过都不能替代严格的 soundness 论证，且严禁在常规测试中故意执行 UB 来“验证反例”。
3. **审慎审查手工 `unsafe impl Send` / `unsafe impl Sync`**：必须明确写出内部泛型参数所需的 `where T: Send` / `where T: Sync` 边界；若结构暴露内部可变性或共享句柄，绝不可遗漏 `T: Send` 边界（否则允许把 `!Send` 类型跨线程移动并在另一线程析构）。

#### 理由

哪怕未解引用，仅仅在内存中构造一个指向未初始化 `bool` 或违反独占别名的 `&mut T` 在 Rust 语义下就已构成即时未定义行为，可能被优化器做灾难性假设；遗漏泛型边界的 `unsafe impl Sync` 则会把整个并发安全模型彻底击穿。

#### 正例

【D类·局部设计片段】使用 `MaybeUninit` 逐元素初始化定长数组，绝不在初始化完成前构造 `&mut [T]`：

```rust
use std::mem::MaybeUninit;

pub fn init_squares() -> [u32; 4] {
    let mut buf: [MaybeUninit<u32>; 4] = [const { MaybeUninit::uninit() }; 4];
    for (idx, slot) in buf.iter_mut().enumerate() {
        slot.write((idx as u32) * (idx as u32));
    }
    // SAFETY: 循环已对全部 4 个元素调用 `MaybeUninit::write` 完成初始化。
    buf.map(|slot| unsafe { slot.assume_init() })
}
```

#### 反例

【E类·概念示意】对 `MaybeUninit<[u8; 64]>` 未写入就强转 `&mut [u8]` 传给安全函数，或为泛型容器写 `unsafe impl<T> Send for MyBox<T> {}` 而遗漏 `where T: Send` 约束。

#### 例外与边界

- 无例外：Soundness 处于手册冲突裁决第 1 优先级，不得为性能或便捷性妥协。

#### 参考资料

- [The Rust Reference - Behavior Considered Undefined](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)（`LANG` / `OFFICIAL`）
- [Rust Standard Library - `std::mem::MaybeUninit`](https://doc.rust-lang.org/std/mem/union.MaybeUninit.html)（`STD`，`1.36.0` 稳定）
- [The Rustonomicon - Send and Sync](https://doc.rust-lang.org/nomicon/send-and-sync.html)（`OFFICIAL`）

---

### RS-UNSAFE-004：对含 `unsafe` 的独立安全抽象说明 Miri 验证范围与未定论内存模型的保守工程边界

- **规则 ID**：`RS-UNSAFE-004`
- **约束等级**：【推荐】
- **适用场景**：`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`TOOL`、`UNSTABLE`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：包含 `unsafe` 的底层库设计与验证计划文档；判定条件：设计遵循保守的指针来源（provenance）与别名纪律（避免依赖 Stacked Borrows / Tree Borrows 尚未最终定论的灰色边缘语义），明确说明在支持环境中如何用 Miri 验证纯 Rust `unsafe` 路径，同时诚实标注 Miri 无法覆盖外部 FFI、未执行路径及全部并发交错；提交证据：设计文档或评审记录写明保守安全前提与验证范围。
- **自动化边界**：本仓库当前未接入 Nightly 与 Miri 运行环境（且基础样板全部 `#![forbid(unsafe_code)]`）；本条为纯人工评审规则，不将 Miri 声明为已接入的自动化门禁。

#### 要求

1. **直面尚未完全定论的内存模型边界，采取保守工程写法**：Rust 别名模型（如 Stacked Borrows 与 Tree Borrows 演进）及部分指针 provenance 细节仍在 Unsafe Code Guidelines 工作组演进规范中；工程代码**严禁编写依赖边缘灰色别名语义或整数-指针往返投机的技巧代码**，优先使用标准库显式指针 API（如 `addr_of!`/`addr_of_mut!`、strict provenance 方法，并核对 MSRV 兼容性）。
2. **正确认识 Miri 的价值与局限**：
   - Miri（依赖 Nightly 组件，`TOOL`/`UNSTABLE` 生态工具）非常适合在开发与 CI 专项任务中解释执行纯 Rust `unsafe` 单元测试，能高效捕获悬垂指针、越界读写、未初始化读取、对齐错误与别名违规；
   - 但 **Miri 不能证明绝对无 UB**：它只检查实际执行到的测试路径，无法穿透外部 C/FFI 二进制函数，且对多线程弱序交错只有有限覆盖；未实际运行 Miri 时不得将其写成已验证项。

#### 理由

在内存模型尚未完全冻结的灰色地带走钢丝，极易在未来编译器升级优化后暴露隐蔽 UB；理性使用 Miri 并诚实陈述其边界，能显著提升底层库可靠性而不制造虚假安全感。

#### 正例

【E类·概念示意】对原始指针操作坚持直接从同一来源指针派生、避免整数强转回指针，在需要底层 `unsafe` 的独立项目中记录 Miri 执行命令、所覆盖用例及无法覆盖的 FFI 边界。

#### 反例

【E类·概念示意】把指针转为 `usize` 做算术后再强转回 `*mut T` 访问相邻对象，或在从未安装运行 Miri 的情况下宣称“已通过完整内存安全验证”。

#### 例外与边界

- **无 `unsafe` 的常规业务工程**：已启用 `#![forbid(unsafe_code)]` 的 crate 无需额外配置 Miri 流水线。

#### 参考资料

- [Rust Unsafe Code Guidelines Reference](https://rust-lang.github.io/unsafe-code-guidelines/)（`OFFICIAL` / 演进参考）
- [Miri - An Interpreter for Rust's MIR](https://github.com/rust-lang/miri)（`TOOL` / `OFFICIAL`）

---

### 第14章 FFI、ABI 与跨语言集成

### RS-FFI-001：显式指定正确 `extern` ABI，在 Edition 2024 使用 `unsafe extern` 与 `#[unsafe(...)]` 链接属性，并严禁未受控 panic 跨越 `extern "C"` 边界

- **规则 ID**：`RS-FFI-001`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有 `extern` 块、导出给外部语言调用的 `extern` 函数以及 `no_mangle`/`export_name`/`link_section` 属性；判定条件：Edition 2024 中外部块使用 `unsafe extern "<ABI>"`、导出链接属性使用 `#[unsafe(no_mangle)]` 等语法并附 `// SAFETY:` 说明符号唯一性；导出给 C 的函数边界妥善处理错误并阻止未受控 panic 跨界（按需使用 `catch_unwind` 转错误码或理解 `extern "C"` 中止语义与 `extern "C-unwind"` 适用前提）；提交证据：FFI 评审记录核对 ABI、符号唯一性与跨界错误处理。
- **自动化边界**：本仓库当前未集成 C 编译器与原生 FFI 链接测试夹具；`rustc` 会在 Edition 2024 拒绝裸 `extern` 块与非 `unsafe(...)` 的 `no_mangle` 属性，但外部 C 头文件签名一致性与 panic 边界契约须人工审查。

#### 要求

1. **遵循 Rust 2024 的 FFI 安全语法（`LANG` / `OFFICIAL`）**：
   - Edition 2024 要求外部声明块带 `unsafe`，本手册进一步要求显式写出 ABI，形式为 **`unsafe extern "<ABI>" { ... }`**（凸显“作者负责核对外部符号签名与真实二进制实现完全一致”的安全义务；注意 Edition 2024 要求的是 `unsafe extern` 语法，**并不要求所有目标都采用 `"C"` ABI**）；
   - 影响全局链接器符号表的属性必须写作 **`#[unsafe(no_mangle)]`**、**`#[unsafe(export_name = "...")]`**、**`#[unsafe(link_section = "...")]`** 并说明无全局符号冲突。
2. **显式指定并区分默认 ABI 语义**：
   - 普通 Rust 函数（`fn foo()`）默认使用未稳定的 `"Rust"` ABI（不可用于跨语言或跨不同编译器版本的动态链接）；而省略 ABI 字符串的 `extern fn foo()` / `unsafe extern { ... }` 默认等价于 `"C"` ABI；
   - 为避免歧义，跨语言接口应始终**显式写出目标平台 ABI 字符串**（如通用 C 接口用 `"C"`、Windows 系统 API 按需用 `"system"`），绝不依赖省略写法或误以为普通 Rust 函数与 C ABI 兼容。
3. **严格管理跨越 FFI 边界的 `panic`**：
   - 在常规 `extern "C"` 函数中，若 Rust 内部发生 panic 试图展开跨越 `extern "C"` 边界，现代 Rust 会强制**中止（abort）进程**以防止未定义行为；对被 C 宿主调用的 Rust 导出函数，应在 FFI 边界通过 `std::panic::catch_unwind`（结合 `AssertUnwindSafe` 审慎审查）将意外 panic 转换为 C 侧可识别的错误码，而非直接打崩宿主进程； `catch_unwind` 只处理可展开的 Rust panic。外部异常穿过不允许展开的 ABI 进入 Rust 可能导致未定义行为。
   - 仅当两端编译器与平台 ABI 明确兼容跨语言异常展开（如特定 C++ 互操作场景）时，才审慎评估 `extern "C-unwind"` / `extern "system-unwind"`。

#### 理由

一个错误的外部函数签名（例如把 C `int` 误声明为 Rust `i64`）不会被 `rustc` 捕获，却会在运行期直接破坏栈帧；未受控的 Rust panic 跨 `extern "C"` 会直接杀掉整个调用方宿主进程。

#### 正例

【D类·局部设计片段】Edition 2024 规范声明 `unsafe extern "C"` 与 `#[unsafe(no_mangle)]`，导出函数边界捕获意外展开并映射错误码：

```rust
use std::ffi::c_int;

// SAFETY: 外部 C 库提供符合该确切签名的 `c_checksum` 函数。
unsafe extern "C" {
    fn c_checksum(ptr: *const u8, len: usize) -> u32;
}

// SAFETY: 符号名 `lingxiao_compute_v1` 在最终链接单元全局唯一。
#[unsafe(no_mangle)]
pub extern "C" fn lingxiao_compute_v1(input: c_int) -> c_int {
    match std::panic::catch_unwind(|| input.checked_add(1).unwrap_or(-1)) {
        Ok(val) => val,
        Err(_) => -1,
    }
}
```

#### 反例

【E类·概念示意】在导出给 C 调用的 `extern "C"` 函数中直接 `.unwrap()`，或在 Edition 2024 中省略 `unsafe` 声明 `extern "C" { ... }` 与 `#[no_mangle]`。

#### 例外与边界

- **明确约定致命错误即中止的嵌入式/独立进程 FFI 回调**：若宿主契约明确要求 `panic = "abort"`，在文档中写明后无需冗余 `catch_unwind`。

#### 参考资料

- [The Rust Edition Guide - Rust 2024 `unsafe extern` & Unsafe Attributes](https://doc.rust-lang.org/edition-guide/rust-2024/unsafe-extern.html)（`OFFICIAL`）
- [The Rust Reference - External Blocks & ABIs (`C-unwind`)](https://doc.rust-lang.org/reference/items/external-blocks.html)（`LANG` / `OFFICIAL`）

---

### RS-FFI-002：跨语言数据布局显式标注 `#[repr(C)]` 或 `#[repr(transparent)]` 并逐字段核验 C-ABI 兼容性

- **规则 ID**：`RS-FFI-002`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有跨越 FFI 边界传递的结构体、枚举、联合体及 newtype 句柄；判定条件：跨界复合类型均显式标注 `#[repr(C)]`、`#[repr(transparent)]` 或固定整型 `#[repr(u32)]`/`#[repr(i32)]`，且**逐字段核验**不含 Rust 专属非 FFI 安全类型（如 `String`、`Vec<T>`、`&str`、无 `repr` 的普通枚举或 `bool` 宽度假设），不把 `#[repr(C)]` 误认为能自动让所有内部字段满足 FFI 契约；提交证据：FFI 头文件与 Rust 结构体字段级对照表。
- **自动化边界**：本条为纯人工评审规则；`rustc` 的 `improper_ctypes` lint 可提示部分明显违规类型，但无法核对 C 头文件中的真实结构体对齐、位域、平台 `c_long` 差异或枚举底层整数宽度。

#### 要求

1. **绝不把默认 `#[repr(Rust)]` 结构体直接按值或按结构体指针传给 C**：Rust 默认布局不保证字段顺序与填充规则，编译器可自由重排字段。
2. **显式标注正确布局**：
   - 对应 C `struct` / `union`：标注 `#[repr(C)]`；
   - 对应单字段透明包装（如类型安全句柄 `struct ConnHandle(*mut c_void)`）：标注 `#[repr(transparent)]`；
   - 对应 C 枚举常量：优先使用固定宽度整数或显式指定底层整数表示（如 `#[repr(i32)]` / `#[repr(C)]`）并与 C 头文件逐一核对，注意 C 侧传入未知判别值直接转为 Rust `enum` 构成**未定义行为（UB）**，跨界入参应先按基础整型接收再显式校验映射！
3. **严禁宣称“加上 `#[repr(C)]` 即可保证任意内部字段都自动满足 FFI 契约”**：若 `#[repr(C)]` 结构体内部嵌套了 `String`、`Vec<T>`、`Option<usize>`、trait object 或未标注 `#[repr(C)]` 的子结构体，整体依然**不是**合法的 C ABI 类型。
4. 使用 `std::ffi::{c_char, c_int, c_long, c_void}` 等标准平台类型匹配 C 类型，警惕 `c_char`（在部分平台为有符号、部分为无符号）与 `c_long`（Windows x64 为 32 位、Linux x64 为 64 位）的平台差异。

#### 理由

把外部 C 传来的任意整数直接按 Rust `#[repr(C)] enum` 接收，一旦对方传了一个未定义枚举值就立刻构成 UB；而忽视 Windows LLP64 与 Linux LP64 上 `c_long` 的位宽差异则会引发跨平台内存越界。

#### 正例

【D类·局部设计片段】显式 `#[repr(C)]` 且所有字段均为标准定宽/C 兼容基础类型，枚举状态在 FFI 边界以 `i32` 接收后再校验转换：

```rust
use std::ffi::c_char;

#[repr(C)]
pub struct RawQuotaPacket {
    pub limit_bytes: u64,
    pub used_bytes: u64,
    pub status_code: i32,
    pub tag_ptr: *const c_char,
}
```

#### 反例

【E类·概念示意】给包含 `String` 和 `Vec<u8>` 的结构体贴上 `#[repr(C)]` 后直接传给 C，或将外部 `c_int` 未经校验直接 `transmute` 成 Rust `enum`。

#### 例外与边界

- **不透明指针（Opaque Pointer）**：若 C 侧只持有指向 Rust 对象的 `*mut c_void` 或空枚举不透明句柄且从不解引用其内部字段，则该 Rust 内部结构体无需 `#[repr(C)]`，只需保证由 Rust 侧成对分配与释放。

#### 参考资料

- [The Rust Reference - Type Layout (`repr(C)`, `repr(transparent)`)](https://doc.rust-lang.org/reference/type-layout.html)（`LANG` / `OFFICIAL`）
- [Rust Standard Library - `std::ffi`](https://doc.rust-lang.org/std/ffi/index.html)（`STD`）

---

### RS-FFI-003：跨语言字符串、缓冲区与句柄必须明确空指针校验、长度边界与分配/释放归属方

- **规则 ID**：`RS-FFI-003`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有跨 FFI 传递的指针、字节缓冲、C 字符串（`CStr`/`CString`）、不透明句柄与回调函数；判定条件：每个入参指针使用前均检查 `is_null()`，缓冲区明确成对传递 `(ptr, len)` 并注意 Rust `slice::from_raw_parts` 即使 `len == 0` 也禁止传入空指针，分配与释放严格遵守“谁分配、谁释放”对称原则，且跨 DLL 不共享不透明全局状态；提交证据：FFI 内存所有权归属说明与空指针/零长度边界测试计划。
- **自动化边界**：本条为纯人工评审规则；跨分配器错误释放（如 C `free()` 释放 Rust `Box` 内存）会导致堆损坏甚至静默内存破坏，无法由 Rust 编译器发现。

#### 要求

1. **完整核对 `std::slice::from_raw_parts` 安全前提与生命周期归属（`LANG` / `STD`）**：
   - **非空检查只能排除空指针**。仅接收或传递裸指针并不自动要求 `unsafe fn`。若函数安全性依赖调用方额外保证指针可读、借用期间无写入等条件，且函数自身无法建立这些条件，就须用 `unsafe fn` 并写清 `# Safety`；
   - 构造 `&[T]` 切片前，调用方必须完整担保：① `ptr` 非空且满足 `align_of::<T>()` 对齐；② `len * size_of::<T>() <= isize::MAX as usize` 且地址区间不发生地址空间回绕；③ 整段 `len` 个元素位于**单一分配对象边界内**且全部**连续、已初始化为有效 `T` 值**；④ 在切片有效借用期内保持可读、存活且满足别名约束。普通 `&[u8]` 借用有效期间不得修改相应字节，无论写入来自同线程回调、重入、外部 C 代码还是其他裸指针。加锁仅能协调访问，即使存储背后有 `UnsafeCell`，也不允许在普通切片仍有效时写入。需要内部可变性时应保留对应的 `UnsafeCell` 表示并遵守同步协议；
   - **严禁为临时有效指针返回无界任意生命周期 `'a`**：不要编写 `unsafe fn bad<'a>(ptr: *const u8, len: usize) -> &'a [u8]`（该签名允许调用方把仅在本次调用期间有效的指针绑定到 `'static`）；应选择以下三种安全生命周期设计之一：① **受控作用域消费**（如接收闭包 `FnOnce(&[u8]) -> R`，借用无法逃逸本次调用）；② **返回引用绑定到真实所有者借用**（如 `&'a Owner -> &'a [u8]`）；③ **满足前提后立即复制为拥有值**（`Vec<u8>`）；
   - **审慎处理 `(NULL, 0)` 零长度协议约定**：Rust `slice::from_raw_parts(ptr, 0)` 仍要求 `ptr` 非空（例如 `NonNull::dangling()`）；仅当具体外部接口契约明确允许以 `(NULL, 0)` 表示空缓冲时，在 Rust 边界显式特判 `if len == 0 { ... &[] }`——**不得无条件宣称所有 C API 在 `(NULL, 0)` 下均合法**（例如 ISO C11 中 `memcpy(dst, NULL, 0)` 本身即属未定义行为，须以具体接口契约与适用标准为准）。
2. **明确字符串编码与 NUL 终止契约**：按协议使用 `CStr` / `CString` 表示单个 NUL 终止字符串，排除内部 NUL。C 字符串未必是 UTF-8，需要 `&str` 时通过 `to_str()` 等方式验证。
3. **坚持“谁分配、谁释放”与 DLL 状态隔离**（参考 Microsoft `M-ISOLATE-DLL-STATE`，`INDUSTRY`）：
   - `Box::into_raw` / `CString::into_raw` 交出的所有权须按原布局和分配器协议恰好回收一次。动态库可提供配对释放函数，按原契约调用 `Box::from_raw` / `CString::from_raw`。不得任意改用 C `free()`，也不得改变待回收 `CString` 的长度；
   - 不同动态库可能链接各自独立的分配器与全局状态，句柄生命周期与回调函数上下文指针必须明确存活期，防止悬垂回调。 注销后须等待已进入的回调结束再释放上下文或卸载库。禁止让 panic 或外部异常跨越不允许展开的 ABI。若显式采用允许展开的 ABI，仍须核对两侧契约和析构责任。`catch_unwind` 不能捕获 abort。

#### 理由

若 FFI 包装函数签名返回不受约束的任意生命周期 `'a`，哪怕 `# Safety` 写了“仅在当前调用期间有效”，调用方依然可能在类型系统纵容下把切片保存到调用返回之后导致悬垂读取；忽视总字节数上限 `isize::MAX`、单分配边界或跨分配器释放则会直接造成堆破坏或未定义行为。

#### 正例

【D类·局部设计片段】采用**受控作用域回调**（或显式复制为拥有 `Vec<u8>`），使临时切片借用绝无法逃逸调用期，并完整列出调用方与被调用方的安全前提边界：

```rust
/// 在当前调用作用域内以只读切片消费外部字节缓冲，阻止借用逃逸到调用期之外。
///
/// 职责划分：
/// - 被调用方负责：按具体接口约定特判 `len == 0`、拒绝 `len > 0` 时的空指针及 `len > isize::MAX as usize`。
/// - 调用方负责（非空检查无法证明以下前提）：
///
/// # Safety
/// 本协议允许 (NULL, 0)。对于通过上述检查的非空缓冲，调用方必须保证：
/// 1. `ptr` 指向单一有效已分配对象内连续且已初始化的 `len` 个 `u8` 字节（满足 `u8` 对齐 1，且地址范围不回绕）；
/// 2. 外部所有者保证缓冲在整个调用期可读、存活，且任何路径均不修改这些字节，
///    包括同线程回调、重入、其他裸指针和 C 代码。此调用期约定保守覆盖切片的有效借用期。
pub unsafe fn with_c_bytes<R>(
    ptr: *const u8,
    len: usize,
    f: impl FnOnce(&[u8]) -> R,
) -> Result<R, &'static str> {
    if len == 0 {
        return Ok(f(&[]));
    }
    if ptr.is_null() {
        return Err("null buffer pointer with non-zero length");
    }
    if len > isize::MAX as usize {
        return Err("buffer byte length exceeds isize::MAX");
    }
    // SAFETY: `len > 0 && len <= isize::MAX as usize` 且 `ptr` 非空（u8 对齐为 1）；
    // 单分配对象边界、已初始化、地址不回绕及调用期内无任何写入由 `# Safety` 担保，
    // 且闭包参数 `&[u8]` 的高阶生命周期禁止切片逃逸出本次调用。
    let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
    Ok(f(slice))
}
```

> 若调用方需要在函数返回后继续持有数据，应在满足同样 `# Safety` 前提后立即复制到拥有所有权的 `Vec<u8>`（例如 `with_c_bytes(ptr, len, |s| s.to_vec())`），或在存在明确 Rust 所有者对象时将返回切片生命周期绑定到 `&'a Owner`。

#### 反例

【E类·概念示意】编写返回无界任意生命周期的 `unsafe fn c_bytes_to_slice<'a>(ptr: *const u8, len: usize) -> Result<&'a [u8], &'static str>`（文档仅担保“调用期间有效”，签名却允许调用方绑定到 `'static` 造成悬垂）；或未特判零长度把 `(NULL, 0)` 直接传给 `slice::from_raw_parts`；或把 `CString::into_raw` 交给 C 调用标准库 `free()`。

#### 例外与边界

- 无例外：空指针校验、零长度特判与配对分配/释放是 FFI 内存安全底线。

#### 参考资料

- [Rust Standard Library - `std::slice::from_raw_parts` Safety](https://doc.rust-lang.org/std/slice/fn.from_raw_parts.html)（`STD` / `LANG`）
- [Rust Standard Library - `std::ffi::CString`](https://doc.rust-lang.org/std/ffi/struct.CString.html)（`STD`）
- [Rust `UnsafeCell` 与共享引用](https://doc.rust-lang.org/std/cell/struct.UnsafeCell.html)（`STD`）
- [Rust Reference 中的未定义行为](https://doc.rust-lang.org/reference/behavior-considered-undefined.html)（`LANG`）
- [Microsoft Pragmatic Rust Guidelines - FFI (`M-ISOLATE-DLL-STATE`)](https://microsoft.github.io/rust-guidelines/guidelines/ffi/)（`INDUSTRY`）

---

### RS-FFI-004：将原始 FFI 声明封装在隔离的安全包装层内，对外转换错误码与资源生命周期

- **规则 ID**：`RS-FFI-004`
- **约束等级**：【推荐】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：调用原生 C/系统库的 Rust crate 模块结构；判定条件：原始 `unsafe extern` 声明收口在 `*-sys` crate 或私有 `sys` 模块中，对外通过安全 RAII 包装类型将原始指针、长度和整型错误码转换为惯用 Rust 类型（`Result`、`&[u8]`、`Drop` 释放句柄），并在确需高级底层操作时按需提供显式 `as_raw` 安全逃生舱；提交证据：模块边界评审确认业务代码不直接散落调用原始 `extern` 函数。
- **自动化边界**：本条为纯人工评审规则；架构分层与包装完整性须由设计与代码评审把关。

#### 要求

1. **遵循 `*-sys` 与安全包装分层惯例**：将裸 `unsafe extern` 声明与 `#[repr(C)]` 结构体集中在独立的 `foo-sys` crate 或私有 `sys` 子模块，业务代码不直接操作裸指针与魔数错误码。
2. **用 Rust 类型系统承载外部契约**：在安全包装层中，用 `NonNull<RawHandle>` + `Drop` 管理外部对象生命周期，用领域 `Result<T, FfiError>` 替换 C 整型错误码与 `errno`，用 `&[u8]` / `&str` 替换 `(ptr, len)`。
3. **审慎提供底层逃生舱**（参考 Microsoft `M-ESCAPE-HATCHES`，`INDUSTRY`）：在基础设施封装库中，若高级用户确实需要与未包装的原生 API 互操作，可提供命名清晰的 `as_raw_handle()` / `into_raw()` 逃生方法并清晰标注所有权责任。

#### 理由

把几十处 `unsafe` 原始 C 调用分散在业务代码中会让安全前提审查失控；集中封装成安全 RAII 类型后，所有调用方自动享有 Rust 借用检查、错误传播与自动资源释放保护。

#### 正例

【D类·局部设计片段】私有封装原始句柄，在构造时检查空指针与错误码，在 `Drop` 中配对释放：

```rust
use std::ptr::NonNull;

pub struct SafeSession {
    raw: NonNull<sys::RawSession>,
}

impl Drop for SafeSession {
    fn drop(&mut self) {
        // SAFETY: `self.raw` 源自 `sys::session_open` 且仅在本对象析构时释放一次。
        unsafe { sys::session_close(self.raw.as_ptr()) };
    }
}
```

#### 反例

【E类·概念示意】在十余个业务路由处理函数里直接调用 `unsafe { sys::session_open(...) }` 并靠人工记住在每条 `return` 分支补写 `sys::session_close`。

#### 例外与边界

- **纯 `-sys` 绑定生成 crate**：其唯一职责就是提供与 C 头文件 1:1 对应的低层声明，安全包装由上层同名封装 crate 完成。

#### 参考资料

- [The Cargo Book - `*-sys` Packages Convention](https://doc.rust-lang.org/cargo/reference/build-scripts.html#-sys-packages)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Libraries Interoperability (`M-ESCAPE-HATCHES`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/interop/)（`INDUSTRY`）

---

### 第15章 宏、过程宏与代码生成

### RS-MACRO-001：优先使用函数与泛型，仅在语法消除样板确有必要时引入声明宏，最后才考虑过程宏

- **规则 ID**：`RS-MACRO-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：新增的 `macro_rules!` 声明宏与 `proc-macro` crate；判定条件：拟实现的复用确实无法用普通函数、泛型、Trait 或默认方法清晰表达，且优先采用 `macro_rules!` 而非重型过程宏；提交证据：评审说明为何普通函数/泛型不足及采用宏的维护收益。
- **自动化边界**：本条为纯人工评审规则；静态工具无法判断是否本可用更简单的泛型函数替代自定义宏。

#### 要求

1. **遵循复杂度递增阶梯**（参考 Microsoft `M-MACRO-LAST-RESORT`、`M-EXAMPLE-OVER-PROC`，`INDUSTRY`）：
   1. 普通函数与固有方法；
   2. 泛型与 Trait（含默认方法与 blanket impl）；
   3. 声明宏（`macro_rules!`）——用于消除跨不同类型/可变参数数量的语法样板；
   4. 过程宏（`derive` / attribute / function-like）——仅当需要解析结构体/枚举 AST（如自定义 derive 序列化/校验）且收益远超独立 `proc-macro` crate 与编译依赖成本（如 `syn`/`quote`）时引入。
2. 禁止为了少写两三行重复调用而编写晦涩的私有 DSL 宏，增加 IDE（`rust-analyzer` / RustRover）跳转、重构与新人理解负担。

#### 理由

宏展开发生在类型检查之前，往往带来更晦涩的错误定位、更慢的编译速度（尤其是引入过程宏及语法树解析依赖）以及较弱的 IDE 自动重构体验。

#### 正例

【A类·合规样板】本仓库四套工程样板全部使用标准 Trait（`From`/`TryFrom`/`Display`/`Error`）与清晰函数完成复用，零自定义宏依赖。

#### 反例

【D类·局部设计片段】明明一个普通泛型函数就能表达的校验逻辑，却写成不透明的 `macro_rules! check_nonzero!($x)`。

#### 例外与边界

- **主流成熟派生宏生态**：使用社区广泛验证的 `#[derive(Serialize, Deserialize)]` 等成熟 derive 宏能大幅降低手工错误风险，但引入新依赖须遵循 `RS-CARGO-004`。

#### 参考资料

- [The Rust Programming Language - Macros](https://doc.rust-lang.org/book/ch20-05-macros.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Macros (`M-MACRO-LAST-RESORT`, `M-EXAMPLE-OVER-PROC`)](https://microsoft.github.io/rust-guidelines/guidelines/macros/)（`INDUSTRY`）

---

### RS-MACRO-002：声明宏与过程宏须防范参数重复求值、卫生性破坏、绝对路径脆弱与晦涩错误定位

- **规则 ID**：`RS-MACRO-002`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有自定义 `macro_rules!` 与过程宏实现；判定条件：表达式参数 `$e:expr` 在宏体中只求值一次（多处使用时先绑定局部变量），展开代码中的标准库/本 crate 项统一使用绝对路径（`::core::...` / `$crate::...`）不依赖调用方作用域导入，过程宏校验失败时优先返回定位到精确 token `Span` 的 `compile_error!` 而非粗暴 `panic!`；提交证据：评审记录与覆盖副作用实参及未导入作用域的宏测试用例。
- **自动化边界**：本条为纯人工评审规则；宏在作者自己的测试模块（已 `use` 各种类型）中往往能编译通过，却会在外部调用方作用域出错，须由专项调用测试与评审核验。

#### 要求

1. **杜绝表达式参数重复求值**：在 `macro_rules!` 中若需多次引用 `$expr:expr`，必须先绑定到宏内局部 `let value = $expr;`，防止调用方传入带副作用或昂贵计算的表达式（如 `next_id()`）被意外执行多次。
2. **使用稳健的完全限定路径**：导出的宏内部引用标准库或本 crate 类型/函数时，统一使用 `::core::result::Result::Ok`、`::std::...` 或 `$crate::...` 路径，**严禁假定调用方已在当前作用域中 `use` 了相关类型或未遮蔽 `Result`/`Option`**。
3. **重视过程宏错误诊断质量**：过程宏遇到非法属性或不支持的语法形态时，应返回定位到具体错误输入 token `Span` 的编译错误（`compile_error!`），不要直接 `panic!` 甩出指向宏内部源码的模糊报错；同时尊重 Rust 卫生性（hygiene），不偷偷捕捉调用方局部变量名。

#### 理由

宏展开后静默求值两次 `pop()` 或 `fetch_add(1)` 会制造极其隐蔽的逻辑 bug；而依赖调用方恰好导入了某 Trait 或未定义同名 `type Result<T>` 的脆弱宏，一旦跨模块复用就会莫名编译失败。

#### 正例

【D类·局部设计片段】仅求值一次 `$val:expr`，并使用完全限定路径 `::core::option::Option`：

```rust
#[macro_export]
macro_rules! non_empty_option {
    ($val:expr) => {{
        let evaluated = $val;
        if evaluated.is_empty() {
            ::core::option::Option::None
        } else {
            ::core::option::Option::Some(evaluated)
        }
    }};
}
```

#### 反例

【D类·局部设计片段】在宏体内两次展开 `$val`，导致 `bad_non_empty!(next_line())` 调用两次 `next_line()` 吞掉一行输入，且未限定 `Option` 路径：

```rust
// 反例：$val 被求值两次，且依赖调用方作用域的 Option/None/Some 未被遮蔽
macro_rules! bad_non_empty {
    ($val:expr) => {
        if $val.is_empty() { None } else { Some($val) }
    };
}
```

#### 例外与边界

- **显式按条件求值的控制流宏**（如断言/日志宏在条件不满足时不求值格式化参数）：必须通过宏名与文档清楚说明惰性求值行为。

#### 参考资料

- [The Rust Reference - Macros By Example & Procedural Macros](https://doc.rust-lang.org/reference/macros.html)（`LANG` / `OFFICIAL`）

---

### RS-MACRO-003：约束 `build.rs` 与代码生成的输入声明、可重复性、可追溯性与编译期开销

- **规则 ID**：`RS-MACRO-003`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：仓库中任何 `build.rs` 构建脚本与代码生成工具；判定条件：`build.rs` 仅写向 `OUT_DIR`（不擅自修改源码目录）、显式输出 `cargo::rerun-if-changed=` / `cargo::rerun-if-env-changed=` 精确声明重建输入、禁止在构建脚本中访问外网下载资产，生成产物可重复且注明来源与版本兼容范围；提交证据：评审记录核对构建脚本副作用、增量重建触发条件与离线可构建性。
- **自动化边界**：本条为纯人工评审规则；Cargo 默认在未声明 `rerun-if-changed` 时扫描整个包目录，且无法阻止构建脚本产生非确定性输出或隐蔽网络请求。

#### 要求

1. **严守 `build.rs` 输出边界**：构建脚本生成的代码或中间文件必须写入 Cargo 提供的 `OUT_DIR`，**严禁在 `build.rs` 中静默改写受版本控制的 `src/` 文件**，亦严禁在编译期联网拉取远程文件（破坏离线与可复现构建）。
2. **精确声明构建输入**：凡依赖外部 schema、模板、C 源码或环境变量的 `build.rs`，必须输出 `cargo::rerun-if-changed=<path>` 与 `cargo::rerun-if-env-changed=<VAR>`（注：Rust `1.77.0+` 支持 `cargo::` 新前缀，兼容 `MSRV 1.85.0`），避免每次构建无故全量重跑或修改输入后漏触发重建。
3. **保障生成代码的可追溯性与可重复性**：生成物保持确定性排序（不依赖 `HashMap` 随机遍历顺序）、头部注明源定义与生成工具版本；权衡构建期生成 vs 离线提交生成物（配合校验脚本防漂移）对下游编译时长与工具依赖的影响。

#### 理由

在 `build.rs` 中偷偷写源码目录或发起网络请求会让构建变得不可复现、难以离线审查，还会因为时间戳/随机顺序导致增量编译缓存频繁失效。

#### 正例

【D类·局部设计片段】只读输入、显式声明 `cargo::rerun-if-changed`、仅写 `OUT_DIR`：

```rust
fn main() {
    println!("cargo::rerun-if-changed=schema/protocol.txt");
    let out_dir = std::env::var_os("OUT_DIR").expect("Cargo sets OUT_DIR for build scripts");
    let _dest = std::path::Path::new(&out_dir).join("generated.rs");
    // 确定性生成并写入 _dest
}
```

#### 反例

【E类·概念示意】在 `build.rs` 里调用 `curl` 下载远程 OpenAPI 文件并覆盖写进 `src/client.rs`，导致离线编译失败且每次编译污染工作区。

#### 例外与边界

- **显式离线同步脚本（非 `build.rs`）**：类似本系列未来规划的派生文档/Skill 同步脚本，应由维护者在源码树外显式调用并经校验器核验零漂移，而非藏在 `cargo build` 隐式执行。

#### 参考资料

- [The Cargo Book - Build Scripts (`build.rs`)](https://doc.rust-lang.org/cargo/reference/build-scripts.html)（`TOOL` / `OFFICIAL`）

---


## 第六篇 API 与工程治理

### 第16章 公共 API、库设计与兼容性

### RS-API-001：根据调用方需求选择错误类型表达方式

- **规则 ID**：`RS-API-001`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/retry-config/src/lib.rs`、`examples/retry-config/tests/contract.rs`、`cargo +1.100.1 test --locked -p retry-config --test contract`
- **自动化覆盖**：`retry-config::contract` 验证 `RetryConfigError` 精确错误变体、`Display` 文本与 `std::error::Error`/`source()` 契约
- **自动化边界**：`retry-config::contract` 验证了领域错误枚举 `RetryConfigError` 的精确分类匹配、`Display` 文案与 `std::error::Error` 契约；但不同公共库或应用边界究竟采用精细错误枚举、不透明结构体错误还是聚合上下文错误，取决于调用方恢复需求与 API 演进承诺，必须由人工设计评审权衡。

#### 要求

1. **按调用方是否需要程序化分支恢复来选择错误表达形态**（Rust API Guidelines `C-GOOD-ERR` / Microsoft Libraries 参考）：
   - **需要调用方按原因分类恢复或重试的公共库/基础设施（`LIB`、`INFRA`）**：提供结构化错误枚举（如 `RetryConfigError`）或带分类查询方法（如 `kind()` / `is_retryable()`）的不透明错误结构体，避免把错误压扁成裸 `String`，确保调用方无需脆弱地解析报错文本；
   - **仅需记录日志、附加上下文并返回诊断的应用程序边界（`APP`）**：可采用统一应用边界错误或包装 `Box<dyn Error + Send + Sync>`（及对应成熟生态方案）承载上下文与底层原因链，不必为一次性 CLI/脚本强行设计庞大枚举层级。
2. **统一实现标准错误契约**：公开错误类型应实现 `Debug`、`Display` 与 `core::error::Error`（在封装底层错误时覆写 `Error::source()` 返回原因链，详见 `RS-ERR-004`），并保持 `Display` 清晰、简短且不含敏感凭据（详见 `RS-OBS-002`）。
3. **结合演进周期权衡封闭枚举与 `#[non_exhaustive]`**：若错误类别在领域契约上天然封闭（如固定输入解析三态）且希望调用方感知全部情况，可使用普通枚举；若面向外部未知调用方且预期在次版本新增错误变体，则按 [`RS-TYPE-004`](#rs-type-004理性评估-non_exhaustive-在公开结构体与枚举演进中的跨-crate-边界) 评估 `#[non_exhaustive]` 或不透明结构体封装。

#### 理由

错误表达是公开 API 的核心契约之一：库接口返回裸字符串会迫使下游用脆弱的子串匹配判断错误类型；而给内部应用边界过度堆砌几十个无人分支匹配的细粒度错误变体，则会大幅抬高样板与维护成本。

#### 正例

【A类·合规样板】在 [`examples/retry-config/src/lib.rs`](./examples/retry-config/src/lib.rs) 中，配置解析边界定义轻量且语义精确的 `RetryConfigError` 并实现 `Display` 与 `std::error::Error`；外部集成测试 [`examples/retry-config/tests/contract.rs`](./examples/retry-config/tests/contract.rs) 精确断言三类失败原因及 `&dyn Error` 契约：

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RetryConfigError {
    Empty,
    InvalidFormat,
    OutOfRange,
}

impl std::fmt::Display for RetryConfigError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Empty => f.write_str("retry count input must not be empty"),
            Self::InvalidFormat => {
                f.write_str("retry count must contain only ASCII decimal digits")
            }
            Self::OutOfRange => f.write_str("retry count must be within 0..=10"),
        }
    }
}

impl std::error::Error for RetryConfigError {}
```

#### 反例

【D类·局部设计片段】公共库接口直接返回 `Result<RetryCount, String>`，迫使下游通过检查报错文本是否包含 `"range"` 来区分格式错误与越界错误——任何文案微调都会悄悄击穿下游逻辑：

```rust
// 反例：裸 String 错误剥夺了调用方类型安全地按错误类别分支处理的能力
pub fn bad_parse_retry_count(raw: &str) -> Result<u8, String> {
    if raw.is_empty() {
        return Err("empty input".to_owned());
    }
    raw.parse::<u8>().map_err(|err| err.to_string())
}
```

#### 例外与边界

- **一次性内部原型脚本或仅向人类打印诊断的 CLI `main` 边界**：若结果永不作为库 API 供其他模块按类别分支恢复，可将具体库错误在入口层收敛为面向用户的诊断输出与明确进程退出码（如 [`examples/retry-config/src/main.rs`](./examples/retry-config/src/main.rs) 将 `RetryConfigError` 映射为退出码 `2`）。
- **涉及外部 SemVer 演进的开放错误枚举**：是否加 `#[non_exhaustive]` 或采用不透明错误结构体，另见 [`RS-TYPE-004`](#rs-type-004理性评估-non_exhaustive-在公开结构体与枚举演进中的跨-crate-边界) 与 [`RS-API-002`](#rs-api-002严格收敛公开可见性边界遵守-semver-兼容性契约审慎设计可演进的公共类型与错误接口)。

#### 参考资料

- [Rust API Guidelines - Interoperability (`C-GOOD-ERR`)](https://rust-lang.github.io/api-guidelines/interoperability.html)（`OFFICIAL`）
- [Rust Standard Library - `core::error::Error`](https://doc.rust-lang.org/std/error/trait.Error.html)（`STD`）
- [Microsoft Pragmatic Rust Guidelines - Libraries Resilience](https://microsoft.github.io/rust-guidelines/guidelines/libs/resilience/)（`INDUSTRY`）

---

### RS-API-002：严格收敛公开可见性边界，遵守 SemVer 兼容性契约，审慎设计可演进的公共类型与错误接口

- **规则 ID**：`RS-API-002`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：公共库 crate 的全部 `pub` 项、模块 `pub use` re-export、公开字段、公开 Trait 签名及版本变更说明；判定条件：非必须公开的实现细节使用私有/`pub(crate)` 封装，避免公开带有业务不变量的裸结构体字段，对外公开结构合理利用 `pub use` 形成稳定门面，新增公开方法/泛型约束/默认实现均核对 Cargo SemVer 破坏性清单；提交证据：公开 API 变更清单及兼容性评估说明。
- **自动化边界**：本条为纯人工评审规则；本仓库未接入 `cargo-semver-checks` 等自动 ABI/API 差异工具，SemVer 破坏性变化（如收紧泛型边界、向已发布 Trait 新增无默认方法、暴露裸字段后需要加不变量）必须经人工核对。

#### 要求

1. **最小化对外可达的公开表面积**：区分**从 crate 根对外可达的 `pub` 项**（直接位于公开模块链或经 `pub use` 重导出，构成真实 SemVer 承诺）与**私有模块内部声明的 `pub` 项**（外部不可直接访问，但应优先写作 `pub(crate)` / `pub(super)` 避免日后无意 `pub use` 泄露）：
   - 带不变量的类型（如 `RetryConfig`、`ByteCount`、`QuotaLedger`）**禁止公开裸内部字段**，应通过构造函数与受控访问器维护不变量；
   - 善用根模块 `pub use` 规划清晰扁平的公开命名空间，使内部子模块重组不破坏下游 `use` 路径。
2. **识别隐蔽的 SemVer 破坏性变更（Cargo SemVer Reference，`OFFICIAL`）**：
   - 向已有公开 Trait 新增**无默认实现**的方法，或为公开函数新增/收紧泛型 Trait 约束，均属破坏性变更（需提升主版本）；
   - 向已公开结构体新增私有或公有字段（若原先所有字段皆公有，调用方可能使用结构体字面量构造）会破坏下游编译；
   - 公开 Trait 若禁止下游自行实现（需要未来无痛加方法），使用 **Sealed Trait（私有超 Trait 密封模式）**，但不得过度滥用导致扩展能力丧失。
3. **归还调用方控制权**（参考 Rust API Guidelines & Microsoft Libraries 建议，`OFFICIAL`/`INDUSTRY`）：在合理成本内，接受借用切片而非强制要求调用方先构造 `Vec`/`String`，错误类型保留结构化信息与原因链而非压平成不可区分的字符串，不替库消费者偷偷启动全局后台线程或擅自决定进程退出。

#### 理由

一旦公开 API 流出给外部依赖方，撤回一个裸字段、收紧一个泛型约束或改变枚举布局都只能通过主版本破坏性升级解决，会给整个依赖生态带来沉重迁移成本。

#### 正例

【A类·合规样板】[`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 中 `ByteCount(u64)` 与 `QuotaLedger` 的内部字段均私有，对外仅暴露语义稳定的构造函数、只读查询与 `Result` 状态变更方法。

#### 反例

【D类·局部设计片段】把带限额不变量的 `pub struct QuotaLedger { pub limit: u64, pub used: u64 }` 字段全部设为 `pub`，下游直接修改 `ledger.used = u64::MAX` 彻底击穿不变量；后续试图改回私有字段时已构成 SemVer 破坏性变更。

#### 例外与边界

- **纯数据载体 DTO（无内部跨字段不变量）**：明确作为开放记录传递的配置或消息结构可公开字段，但需权衡未来加字段的兼容成本（必要时配合 `#[non_exhaustive]` 或 Builder）。

#### 参考资料

- [The Cargo Book - SemVer Compatibility](https://doc.rust-lang.org/cargo/reference/semver.html)（`OFFICIAL`）
- [Rust API Guidelines - Future Proofing (`C-SEALED`, `C-STRUCT-PRIVATE`)](https://rust-lang.github.io/api-guidelines/future-proofing.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Libraries](https://microsoft.github.io/rust-guidelines/guidelines/libs/)（`INDUSTRY`）

---

### RS-API-003：保护公共类型的 `Send`/`Sync` 自动 Trait 契约，审慎控制第三方依赖类型在公开 API 中的暴露

- **规则 ID**：`RS-API-003`
- **约束等级**：【推荐】
- **适用场景**：`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：公共库对外暴露的核心类型、错误类型、返回 `Future` 及出现在 `pub` 签名中的第三方 crate 类型；判定条件：承诺并发可用的公共类型及其错误类型满足 `Send + Sync + 'static`（并建议在单测中以编译期静态断言锁定，防止内部字段变动无意破坏自动 Trait），出现在公开签名中的第三方类型经审慎评估（标注公共依赖关系或通过自有类型隔离包装）；提交证据：公开签名依赖盘点与自动 Trait 静态断言检查说明。
- **自动化边界**：本条为纯人工评审规则；向结构体内部添加一个私有 `Rc<T>` 或 `Cell<T>` 不会引起库自身编译失败，却会静默撤销该公开类型的 `Send`/`Sync` 自动实现并破坏下游多线程/异步代码。

#### 要求

1. **主动守护公共类型的自动 Trait 契约（`C-SEND-SYNC` / Microsoft `M-TYPES-SEND`）**：
   - `Send`、`Sync`、`Unpin` 是编译器根据结构体全部私有字段自动推导的**隐式公共 API 契约**；
   - 对库内核心句柄、配置与错误类型（尤其是 `Error` 类型，以便兼容 `Box<dyn Error + Send + Sync>` 与多线程异步任务），在单元测试中编写编译期静态断言函数（如 `fn assert_send_sync<T: Send + Sync>() {}`），防止日后重构悄悄引入 `!Send` 私有字段导致隐蔽 SemVer 破坏。
2. **审慎暴露第三方 crate 类型（公开依赖边界，`OFFICIAL`/`INDUSTRY`）**：
   - 一旦第三方 crate 的类型（如某特定版本的 `http::HeaderMap`、`bytes::Bytes`、`serde_json::Value`）直接出现在本库公开函数的参数、返回值、错误枚举变体或 Trait 约束中，该第三方库即成为本库的**公开依赖（public dependency）**：下游往往被迫锁定同一主版本，否则极易遭遇双版本类型不兼容报错；
   - 对非事实标准或仍在快速演进的 `0.x` 依赖，优先用本库自有新类型或标准库类型（`&[u8]`、`std::io::Error`、`String`）隔离，避免把内部实现选型焊死在公开 API 上；若确需暴露生态公共类型（如 `bytes::Bytes`），应在文档中显式声明并按需 `pub use` 重导出以便下游对齐版本。

#### 理由

隐式丢失 `Send`/`Sync` 和在公共 API 暴露不稳定的第三方 `0.x` 类型，是 Rust 库生态中最容易让下游陷入依赖地狱（dependency diamond conflict）的两类设计陷阱。

#### 正例

【D类·局部设计片段】在库的测试模块中通过零成本编译期静态断言锁定公开类型的 `Send + Sync` 契约：

```rust
#[cfg(test)]
mod api_trait_guards {
    use super::{PermitGate, GateError};

    fn assert_send_sync<T: Send + Sync>() {}

    #[test]
    fn public_types_remain_send_and_sync() {
        assert_send_sync::<PermitGate>();
        assert_send_sync::<GateError>();
    }
}
```

#### 反例

【E类·概念示意】在发布到 `1.0` 的认证库公开错误枚举中直接写 `pub enum AuthError { Http(reqwest_011::Error) }`，之后将内部 HTTP 客户端升级到新版主版本时，整个 `AuthError` 被迫跟着破坏性升级。

#### 例外与边界

- **明确单线程设计的类型**（如基于 `Rc` / `!Send` 平台句柄的类型）：应在文档显式说明非线程安全，不强求实现 `Send`/`Sync`。
- **生态互操作胶水 crate**：专门为衔接两个生态库（如 `tower-http`、`axum-extra`）而生的适配库，暴露目标生态类型是其核心职责，但仍应清晰声明兼容主版本。

#### 参考资料

- [Rust API Guidelines - Interoperability (`C-SEND-SYNC`, `C-GOOD-ERR`)](https://rust-lang.github.io/api-guidelines/interoperability.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Libraries (`M-DONT-LEAK-TYPES`, `M-TYPES-SEND`)](https://microsoft.github.io/rust-guidelines/guidelines/libs/interop/)（`INDUSTRY`）

---

### RS-API-004：区分公共库与应用程序的 MSRV 策略，规范弃用标注、迁移指南与兼容窗口

- **规则 ID**：`RS-API-004`
- **约束等级**：【推荐】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`TOOL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：公共库与应用的 `Cargo.toml` 中 `rust-version` 变更、`#[deprecated(...)]` 属性与 `CHANGELOG.md` / 迁移说明；判定条件：库项目将 `rust-version` 视作明确版本策略（在 README/文档中公布 MSRV 提升节奏，并在 CI 实测该 MSRV），应用项目按团队固定工具链治理而不盲目承担历史 MSRV 包袱；废弃旧公开 API 时使用带 `since` 与 `note` 的 `#[deprecated]` 提供过渡窗口与替代指引；提交证据：版本发布说明或评审记录包含 MSRV 影响与弃用迁移步骤。
- **自动化边界**：本条为纯人工评审规则；本仓库对固定基线 `MSRV 1.85.0` 的合规性由 `--msrv` 验证，但未来何时合理提升 MSRV、弃用窗口长度与迁移文档质量属于治理决策。

#### 要求

1. **明确区分库（`LIB`）与应用（`APP`）的 MSRV 责任**：
   - **公共库**：下游用户可能受限于企业内网或 Linux 发行版工具链版本，库应显式在 `Cargo.toml` 声明 `rust-version`，公布 MSRV 变更策略（例如仅在次版本或主版本提升），并在 CI 中用该精确 MSRV 工具链实测编译与测试；
   - **最终应用/微服务**：直接控制构建镜像与部署工具链，应通过 `rust-toolchain.toml` 与 `Cargo.lock` 锁定固定开发/构建工具链，无需为不存在的外部旧编译器消费者背负陈旧 MSRV 负担。
2. **规范弃用与迁移路径**：准备移除或替换公开 API 时，先在兼容版本中标注：
   `#[deprecated(since = "x.y.z", note = "请改用 `NewApi::method`，详见迁移说明")]`
   给出清晰替代品与行为差异说明，经过约定兼容窗口后再在下一主版本移除；严禁在无过渡期或无变更日志的情况下静默删改公开签名。
3. 严禁为了使用某一个语法糖或单行新标准库便捷函数，在未征得维护者评审同意时顺手抬高公共库的 `rust-version`（参见 `RS-AGT-007`）。

#### 理由

无声提高 MSRV 会导致下游锁版本构建突然大面积中断；而缺少 `#[deprecated]` 过渡期与迁移指引的突然删除，则会让使用者丧失平滑升级路径。

#### 正例

【D类·局部设计片段】为待替代的旧公开构造函数标注标准 `#[deprecated]` 元数据，明确版本与替代入口：

```rust
#[deprecated(since = "0.2.0", note = "请改用 `RetryConfig::parse_retries` 以获得结构化错误")]
pub fn parse_retries_legacy(raw: &str) -> Result<u8, String> {
    raw.trim().parse::<u8>().map_err(|e| e.to_string())
}
```

#### 反例

【E类·概念示意】在公共库 `Cargo.toml` 声明 `rust-version = "1.85"`，却从未在 CI 跑过 `1.85.0`，并在一次补丁发布中直接引入了 Rust `1.91.0` 才稳定的方法，导致旧工具链用户构建全线失败。

#### 例外与边界

- **高危安全漏洞修复**：当底层依赖因安全公告必须升级且新依赖要求更高 MSRV 时，可优先保障安全性并按政策发布说明与版本升级公告。

#### 参考资料

- [The Cargo Book - The `rust-version` field](https://doc.rust-lang.org/cargo/reference/manifest.html#the-rust-version-field)（`OFFICIAL` / `TOOL`）
- [The Rust Reference - Diagnostics Attributes (`#[deprecated]`)](https://doc.rust-lang.org/reference/attributes/diagnostics.html#the-deprecated-attribute)（`LANG` / `OFFICIAL`）
- [本仓库版本与工具链策略](./docs/version-policy.md)（`LINGXIAO`）

---

### 第17章 Cargo、Workspace、Features 与依赖治理

### RS-CARGO-001：厘清 package/crate/workspace/target 职责，统一锁定 Edition、MSRV、工具链、Resolver 3 与 `Cargo.lock` 角色

- **规则 ID**：`RS-CARGO-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`静态检查`、`运行期测试`、`人工评审`
- **验证入口**：`Cargo.toml`、`Cargo.lock`、`rust-toolchain.toml`、`cargo +1.100.1 metadata --locked --no-deps --format-version 1`、`python -B scripts/verify.py --msrv`
- **自动化覆盖**：根虚拟 Workspace、Edition 2024、Resolver 3、MSRV `1.85.0` 双链兼容与 `Cargo.lock --locked` 依赖解析图一致
- **自动化边界**：`cargo metadata --locked` 与 `--rules` / `--msrv` 验证了本仓库的根虚拟 Workspace 配置、Edition 2024、Resolver 3、MSRV `1.85.0`、`Cargo.lock` 同步及成员继承一致性；但外部独立纯库项目是否提交 `Cargo.lock` 以及多目标拆分架构的业务合理性仍须按项目角色人工确认。

#### 要求

1. **准确区分 Cargo 四个核心概念（The Cargo Book，`OFFICIAL`）**：
   - **Package**：包含 `Cargo.toml` 的打包单元，可含至多 1 个 library crate、任意个 binary crates 及测试/示例 targets；
   - **Crate**：`rustc` 的最小编译单元（lib 或 bin 树）；
   - **Workspace**：共享同一 `Cargo.lock`、输出 `target/` 与 `[workspace.package]`/`[workspace.lints]` 配置的多个 packages 集合；
   - **Target**：package 内可独立编译的制品入口（`lib`、`bin`、`test`、`bench`、`example`）。
2. **多包仓库采用根 Workspace 集中治理基线**：在根 `Cargo.toml` 统一配置 `resolver = "3"`（Rust 2024 默认 MSRV 感知解析器，自 Rust `1.84.0` 稳定）、`[workspace.package]`（`edition`、`rust-version`、`license`）及 `[workspace.lints]`，并通过 `rust-toolchain.toml` 锁定团队开发与 CI 固定工具链，避免成员各吹各调。
3. **区分 `Cargo.lock` 在不同项目中的职责，且不把锁文件等同于跨机器字节级可复现构建**：
   - **应用程序（`APP`）、带可执行入口的工程及本规范仓库**：**必须提交 `Cargo.lock`** 并在 CI 使用 `--locked`，锁定精确的依赖解析图与 crate 版本（注意：`Cargo.lock` 与 `--locked` 锁定的是**依赖解析版本图**，本身**并不自动保证**不同机器、操作系统、路径、编译器或构建环境产出字节级完全一致的二进制产物）；
   - **纯公共库（`LIB`）**：现代 Cargo 官方建议也可提交 `Cargo.lock` 以稳定库自身 CI（需留意下游消费方不会使用库的 `Cargo.lock`），并在发布前核对最小/最新解析依赖兼容性。
4. 准确归类 `[dependencies]`、`[dev-dependencies]` 与 `[build-dependencies]`，严禁把仅测试需要的辅助依赖放进正式 `[dependencies]` 污染下游构建图。

#### 理由

混用 package 与 crate、缺失 `resolver = "3"` 或让各子包漂移不同 Edition/MSRV，会引发依赖解析与编译行为不一致；把测试依赖误放进正式依赖则会无故拖慢下游编译并引入冗余安全暴露面。

#### 正例

【工程实证】本仓库根 [`Cargo.toml`](./Cargo.toml) 采用虚拟 Workspace（`resolver = "3"`）统一声明 `edition = "2024"`、`rust-version = "1.85"`、`license = "Apache-2.0"` 与 `[workspace.lints.clippy]`，所有四个样板成员（`retry-config`、`label-catalog`、`quota-ledger`、`state-gate`）通过 `.workspace = true` 显式继承，并在 [`rust-toolchain.toml`](./rust-toolchain.toml) 锁定 `1.100.1`。

#### 反例

【E类·概念示意】Workspace 根未显式声明 `resolver`，且各子 crate 分别写死不同的 `edition` 与重复的 lint 列表，或将仅单测使用的 mock 依赖错误写入 `[dependencies]`。

#### 例外与边界

- **故意隔离的诊断夹具（`fixtures/`）**：专门用于验证编译失败与 Clippy 拒绝的独立夹具不纳入普通 Workspace `members` 列表，而是保留 `exclude` 或目录外隔离并在受控临时副本中继承根 `[workspace.lints]` 验证。

#### 参考资料

- [The Cargo Book - Workspaces & Dependency Resolver (`resolver = "3"`)](https://doc.rust-lang.org/cargo/reference/workspaces.html)（`OFFICIAL` / `TOOL`）
- [The Cargo Book - `Cargo.toml` vs `Cargo.lock`](https://doc.rust-lang.org/cargo/guide/cargo-toml-vs-cargo-lock.html)（`OFFICIAL` / `TOOL`）

---

### RS-CARGO-002：通过 `[workspace.lints]` 与成员继承统一静态检查基线，按场景务实选择 Clippy 分组与有据局部例外

- **规则 ID**：`RS-CARGO-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`静态检查`、`人工评审`
- **验证入口**：`Cargo.toml`、`cargo +1.100.1 clippy --workspace --all-targets --locked -- -D warnings`、`python -B scripts/verify.py --rules`
- **自动化覆盖**：根 `[workspace.lints]` 集中配置、成员 `[lints] workspace = true` 真实继承与 `-D warnings` 门禁
- **自动化边界**：`repo_checks.py` 与 `diagnostics.py` 强制核对所有样板及 Clippy 夹具真实配置了 `[lints] workspace = true`，并由 Clippy 在无额外硬塞 `-D` 参数下真实拦截 `unwrap_used`/`expect_used`；但团队是否增删某条 pedantic/restriction lint 及局部 `#[allow(...)]` 理由是否充分，须由人工评审判断。

#### 要求

1. **集中声明、显式继承**：Workspace 成员必须在各自 `Cargo.toml` 中配置 `[lints] workspace = true`，确保根 `[workspace.lints]` 策略真实生效；严禁在 CI 命令里偷偷拼装大量命令行 `-D` 标志来掩盖缺失的 `Cargo.toml` 配置，更禁止添加全仓 `#[allow(warnings)]` 或 `#[allow(clippy::all)]`。
2. **严禁盲目全量开启 `clippy::restriction` 或 `clippy::pedantic`（Clippy 官方明确警告，`TOOL`）**：
   - `clippy::correctness`（默认 `deny`）、`suspicious`、`complexity`、`perf`、`style` 是常规默认启用的高信噪比分组；
   - `clippy::restriction` 包含大量**彼此矛盾**或面向极特殊场景的苛刻检查（例如同时限制隐式返回与显式返回、禁止一切整数算术），**绝不能整组开启**，只能按工程风险**逐条精选**（如本项目显式精选 `unwrap_used = "deny"` 与 `expect_used = "deny"`）；
   - `clippy::pedantic` 存在可观的误报率与风格偏好分歧，仅宜按需逐条挑选或谨慎评估后局部豁免。
3. **区分应用、库与底层工程的 lint 侧重点**：公共库宜重点关注文档完整性、公开 API 命名与错误契约；应用侧重点关注生产 panic 路径与资源泄漏；底层/FFI 模块需针对 `unsafe_op_in_unsafe_fn`、指针转换等单独审慎治理。
4. 确需局部豁免某条 lint 时，优先使用 Rust `1.81.0+` 稳定的 `#[expect(clippy::..., reason = "...")]`（或在 MSRV/局部需要时用带 `reason` 说明的最小范围 `#[allow(...)]`），作用在最小语句或函数粒度，杜绝模块级大面积放行。

#### 理由

全量开启 `restriction` 会产生大量无意义告警噪音甚至相互打架的 lint，反而诱导开发者养成随手加 `#[allow(clippy::all)]` 的恶习；按风险精选并继承统一配置，才能让静态门禁真正高信噪比、可持续运转。

#### 正例

【工程实证】本仓库根 [`Cargo.toml`](./Cargo.toml) 精准配置：

```toml
[workspace.lints.clippy]
unwrap_used = "deny"
expect_used = "deny"
```

四个样板成员及错误夹具全部通过 `[lints] workspace = true` 继承，并在 `tests/` 必要局部位置按最小粒度审慎处理测试代码豁免。

#### 反例

【E类·概念示意】在 `Cargo.toml` 中写入 `restriction = "deny"` 导致连基本算术和模式匹配都大面积报错，随后开发者为了绕过而在文件顶部写 `#![allow(clippy::all)]`。

#### 例外与边界

- **自动生成绑定代码（如 `bindgen` 产出文件）**：允许仅对生成的私有绑定模块局部抑制命名或风格类 lint，但不得覆盖手写业务与安全包装模块。

#### 参考资料

- [Clippy Documentation - Lint Groups (`correctness`, `pedantic`, `restriction`)](https://doc.rust-lang.org/clippy/lints.html)（`TOOL` / `OFFICIAL`）
- [The Cargo Book - The `[lints]` Table & Workspace Inheritance](https://doc.rust-lang.org/cargo/reference/manifest.html#the-lints-section)（`TOOL` / `OFFICIAL`）

---

### RS-CARGO-003：保持 Cargo Features 的纯叠加可组合性，警惕特性统一与 `--all-features` 的验证局限

- **规则 ID**：`RS-CARGO-003`
- **约束等级**：【强制】
- **适用场景**：`LIB`、`INFRA`、`APP`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有 `Cargo.toml` 的 `[features]` 定义、源码中 `#[cfg(feature = "...")]` 条件编译分支及 CI 特性测试矩阵；判定条件：每个 Feature 均为纯叠加（additive）能力，不存在互斥特性或“启用后关闭某能力”的反向特性，不把改变公开方法签名/语义破坏兼容性的开关做成 Feature，且验证矩阵覆盖 `--no-default-features`、默认特性、关键独立特性与 `--all-features`（不误称 `--all-features` 已验证所有组合）；提交证据：特性说明表与各特性组合验证记录。
- **自动化边界**：本仓库当前四套纯标准库样板均无自定义可选 Feature；本条为纯人工评审规则。需特别注意，`cargo test --all-features` 永远无法暴露仅在 `--no-default-features` 或单个特性独立开启时才出现的编译缺失导入错误。

#### 要求

1. **默认坚持 Features 纯叠加（additive）设计，并了解 Cargo 官方文档指出的极少数互斥场景替代方案（The Cargo Book - Feature Unification，`TOOL` / `OFFICIAL`）**：
   - Cargo 通常会在同一构建上下文内合并同一个包的特性。Resolver 3 继承 Resolver 2 的隔离规则。当前不构建的目标依赖不会因此启用特性，构建依赖与过程宏的特性和普通依赖分开解析，开发依赖只在构建需要它的目标时参与特性统一。还要核实所选包、版本、来源与目标平台。
   - 因此**默认应当把全部公共库 Features 设计为纯叠加能力**，避免设计互斥特性、“负向/关闭型”特性（如用 `no-std` 取代标准惯例 `default = ["std"]`）或开启后会破坏已有公开 API 语义的特性；
   - 需要指出的是，Cargo 编译器本身并未硬性禁止互斥特性，Cargo 官方文档亦承认存在极少数天然无法共存的底层后端选择场景；遇到此类需求时，优先按官方文档评估**拆分为独立 crate**、**允许同时编译并通过类型/配置选择后端**等替代架构，而非随意用 `compile_error!` 制造下游无法解决的依赖冲突。
2. **慎选默认特性（`default`）**：默认特性应覆盖最常见安全使用路径，但对无标准库或精简体积诉求的公共库，应允许下游通过 `default-features = false` 干净裁剪，并在文档中清晰列出全部 Feature 及其引入的额外依赖。 同一构建中其他依赖路径仍可能重新启用默认特性。
3. **诚实维护 Feature 验证矩阵，绝不以 `--all-features` 替代组合验证**：凡定义可选 Features 的包，至少在 CI 验证：
   - `--no-default-features`（最小功能集）；
   - 默认特性集合；
   - 每个关键可选特性的单独开启；
   - `--all-features`（全叠加无冲突检查）。
   必要时在专用矩阵工具中测试关键特征组合（如 `cargo-hack`，注意仅在实际接入后方可声明）。

#### 理由

非叠加或互斥 Feature 在单包测试时看似正常，一旦进入真实中大型依赖图被 Cargo 自动统一就会引发下游完全无法修复的编译冲突；而只测 `--all-features` 则会漏掉大量在裁剪配置下缺少 `use` 导入或条件编译分支的构建失败。

#### 正例

【D类·局部设计片段】采用标准叠加模式（默认开启 `std`，可选叠加 `serde` 支持），无论单独开启还是同时开启均可无冲突编译：

```toml
[features]
default = ["std"]
std = []
serde = ["dep:serde"]
```

#### 反例

【E类·概念示意】定义两个互斥特性 `tls-native` 与 `tls-rustls`，在源码中写 `#[cfg(all(feature = "tls-native", feature = "tls-rustls"))] compile_error!("mutually exclusive");`——只要下游应用同时引入了分别依赖这两个特性的两个库，整个构建便彻底无法通过。

#### 例外与边界

- **最终二进制应用（`APP`）的顶层构建开关**：不会作为库被外部多方依赖统一，但在 Workspace 内仍建议避免互斥 Feature 以免污染 `--workspace --all-features` 检查；确有二进制专属排他模式时应在应用根 crate 显式隔离并文档说明。

#### 参考资料

- [The Cargo Book - Features & Feature Unification](https://doc.rust-lang.org/cargo/reference/features.html#feature-unification)（`OFFICIAL` / `TOOL`）

---

### RS-CARGO-004：基于必要性、来源、许可证、MSRV 与维护成本审慎引入与升级第三方依赖

- **规则 ID**：`RS-CARGO-004`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：`Cargo.toml` 与 `Cargo.lock` 中新增、替换或跨版本升级的依赖项；判定条件：新增依赖具有标准库无法简洁满足的真实工程必要性，来源明确可信，开源许可证与本项目（Apache-2.0）兼容，其声明的 MSRV 与本工程基线兼容，默认关闭无关特性以精简传递依赖树，且升级评审已核对变更日志与破坏性影响；提交证据：依赖评估说明（用途、来源、许可、MSRV、传递依赖影响）。
- **自动化边界**：本仓库当前四套纯标准库样板零第三方运行时依赖，未接入 `cargo-deny` / `cargo-audit` 供应链自动扫描；不得将未接入的依赖审计工具写成已通过门禁或宣称“零漏洞”。

#### 要求

1. **评估引入门槛，不为几行标准库代码引入重型依赖**：引入任何第三方 crate 前，必须逐项核对五项要素：
   - **必要性**：标准库或现有依赖能否简洁、安全、正确地完成？（如纯字符串前缀截取、基础重试配置解析无需引入外部 crate）；
   - **来源与活跃度**：是否为维护活跃、社区公认且可追溯源码仓库的 crate，避免依赖个人长期无人维护的冷门实验包；
   - **许可证兼容性**：核对目标 crate 及其传递依赖的 SPDX 许可（常见如 `MIT OR Apache-2.0`），避免无意引入与项目许可冲突的强传染性或专有条款；
   - **MSRV 与平台兼容**：确认依赖树在项目声明的 `MSRV` 与目标平台下可解析编译（借助 Cargo `resolver = "3"` 与实际 MSRV 构建验证）；
   - **维护与编译成本**：按需配置 `default-features = false` 仅开启所需特性，警惕传递引入重型过程宏、C 编译工具链或 OpenSSL 系统依赖。
2. **受控升级与变更核验**：依赖升级（特别是跨次版本/主版本或涉及加密/网络/序列化核心库）须查阅上游 Release Notes / Changelog、检查 `Cargo.lock` 实际解析差异并重新运行完整测试矩阵；在缺少完整依赖树与安全公告数据库扫描证据时，**绝不宣称“零漏洞”或“全部依赖绝对安全”**。

#### 理由

Rust 生态允许细粒度拆分 crate，但也容易在无节制叠加下迅速膨胀出数百个传递依赖，拉长编译时间、引入 MSRV 漂移与供应链安全风险。

#### 正例

【A类·合规样板】本仓库 `examples/` 下全部四套基础工程样板坚持纯标准库实现（零外部依赖），在 `1.85.0` 与 `1.100.1` 上均支持完全离线可复现构建。

#### 反例

【E类·概念示意】仅仅为了把一个 ASCII 字符串转为小写或生成一个简单错误枚举，就未经评审引入包含 40 个传递依赖且要求更高 MSRV 的第三方宏套件。

#### 例外与边界

- **密码学、TLS、标准协议解析与复杂日期时间处理**：此类安全与复杂度极高的专业领域，**应当**优先选用经过社区长期安全审计的成熟生态 crate（如 RustCrypto、rustls、serde、time/jiff 等），绝不手搓自制加密算法。

#### 参考资料

- [The Cargo Book - Specifying Dependencies](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html)（`OFFICIAL` / `TOOL`）
- [本仓库仓库治理与许可基线](./LICENSE)（`LINGXIAO`）

---

## 第七篇 企业工程实践

### 第18章 Web 服务、序列化与数据库工程

### RS-WEB-001：在 Web 服务入口边界严格校验外部输入、限制载荷规模，并返回脱敏的结构化错误响应

- **规则 ID**：`RS-WEB-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env WebService`
- **规则依据**：`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：HTTP/RPC 路由处理器、请求提取器（Extractor）、中间件载荷限制及统一错误到响应映射层；判定条件：路由层把不可信外部输入转换为已验证的领域新类型后再交由核心业务逻辑，显式配置请求体大小上限/头部限制/超时保护，区分 4xx 客户端错误与 5xx 内部错误且 5xx 响应不向外部泄露内部堆栈、SQL 原文或文件路径，同时与面向开发者的公共 SDK 区分错误详情暴露策略；提交证据：接口契约评审记录及越界/大载荷/非法输入测试用例计划。
- **自动化边界**：本仓库当前未引入 Web 框架（如 Axum / Actix-web）与 HTTP 服务运行测试，仅在纯标准库样板中验证了“入口解析校验 -> 领域类型 -> 错误分类”的通用核心模式；Web 框架中间件配置与响应安全脱敏须由人工评审与业务集成测试把关。

#### 要求

1. **守住边界转化，拒绝裸原始数据流入核心域**：HTTP 路径参数、Query、Header、JSON Body 均属于**不可信外部输入**；必须在入口解析层立即完成格式校验、范围校验与鉴权，将其转换为满足不变量的领域类型（如 `RetryConfig`、`ByteCount`、`TenantId`）后再传入业务层（参见 `RS-TYPE-001`、`RS-NUM-001`）。
2. **显式配置资源保护上限**：所有 Web 入口必须配置有界的请求体大小限制（Body Limit）、请求头规模限制、并发连接/速率限制与读写超时，防止单个超大恶意 JSON 或慢速连接（Slowloris）耗尽服务内存或文件描述符。
3. **区分网络服务（`APP`）与公共 SDK（`LIB`）的错误暴露责任**：
   - **面向外部客户端的 Web 服务**：严格区分 `4xx`（可告知调用方修正的参数/鉴权/冲突错误）与 `5xx`（内部故障），统一返回带稳定错误码与 `request_id` 的结构化响应；**绝不将数据库报错原文、SQL 语句、内部主机名、文件系统路径或内部 panic 信息直接拼进 HTTP 响应体**（详细诊断写入关联 `request_id` 的服务端结构化日志，参见 `RS-OBS-002`）；
   - **公共客户端 SDK**：调用方是同侧研发工程师，应保留结构化错误类型、HTTP 状态码与原因链以便程序化重试或排障。
4. 不把某一特定 Web 框架（如 Axum、Actix-web、Hyper）的默认 Extractor 行为或默认 Body 上限当作 Rust 语言保证，升级框架版本时必须复核其默认限制。

#### 理由

缺少入口载荷上限会让恶意请求直接打爆内存，而把内部数据库错误原文直接透传给外部 HTTP 响应既会暴露表结构与安全弱点，又会让客户端被迫脆弱地解析内部文案。

#### 正例

【E类·概念示意】在 HTTP 处理器入口将原始 DTO 验证转为领域类型，并将内部领域错误映射为对外脱敏的结构化错误响应（服务端留存完整错误日志与 `request_id`）：

```rust
// 概念示意（不绑定特定 Web 框架）：入口校验与对外错误脱敏分离
struct CreateQuotaRequestDto {
    tenant_id: String,
    limit_bytes: u64,
}

enum ApiError {
    BadRequest { code: &'static str, message: &'static str },
    Internal { request_id: String }, // 对外仅返回通用提示与追踪号，不泄露底层细节
}

fn validate_request(dto: CreateQuotaRequestDto) -> Result<ValidatedQuotaCommand, ApiError> {
    if dto.tenant_id.trim().is_empty() || dto.limit_bytes == 0 {
        return Err(ApiError::BadRequest {
            code: "INVALID_QUOTA_INPUT",
            message: "tenant_id must be non-empty and limit_bytes must be positive",
        });
    }
    Ok(ValidatedQuotaCommand::from_parts(dto.tenant_id, dto.limit_bytes))
}
```

#### 反例

【E类·概念示意】直接把数据库驱动报错 `err.to_string()` 塞进 `500 Internal Server Error` 响应体返回给公网前端，或未配置请求体大小上限直接将任意大小 Body 全量读入 `Vec<u8>`。

#### 例外与边界

- **本地开发调试模式**：即使在本地开发开启较详细错误输出，也必须通过显式环境隔离确保生产构建默认关闭敏感详情回显。

#### 参考资料

- [OWASP API Security & Input Validation Best Practices](https://cheatsheetseries.owasp.org/)（`INDUSTRY`）
- [Axum / Tower Middleware & Body Limit Documentation](https://docs.rs/axum/latest/axum/extract/struct.DefaultBodyLimit.html)（`ECOSYSTEM`，仅作具体框架参考）

---

### RS-SER-001：明确 Serde 序列化与反序列化对缺失字段、null、默认值、未知字段及协议演进的语义边界

- **规则 ID**：`RS-SER-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env Serde`
- **规则依据**：`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`ecosystem/serde-contract/src/lib.rs`、`ecosystem/serde-contract/tests/serde-contract.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p serde-contract --test serde-contract`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p serde-contract --doc`
- **自动化覆盖**：`ecosystem/serde-contract`（`serde 1.0.230` / `serde_json 1.0.157`）通过运行期与文档测试验证 `deny_unknown_fields`、`#[serde(try_from)]` 领域校验、兼容 DTO 忽略未知字段及三态 `PatchField<T>`（缺失/`null`/显式值）失败保原值契约
- **自动化边界**：`ecosystem/serde-contract` 在 JSON（自描述格式）下验证了配置严格模式、API 前向兼容模式、`#[serde(try_from)]` 领域校验及三态 `PatchField<T>` 局部更新；但非自描述二进制格式（如 `bincode`/`postcard`）的格式限制、生产跨版本协议兼容矩阵与大整数跨语言精度约定仍须人工评审与对应格式专项测试把关。

#### 要求

1. **分离外部传输 DTO 与带不变量的领域类型**：直接给带跨字段不变量的领域结构体派生 `Deserialize` 会绕过构造函数校验；应先反序列化为显式 DTO（或使用 `#[serde(try_from = "RawDto")]` 经受控校验转换，如 `ecosystem/serde-contract` 将配置反序列化接入 `retry_config::RetryCount`），拒绝非法组合进入系统。
2. **明确五类高频 Serde 语义陷阱（Serde 官方文档，`ECOSYSTEM`）**：
   - **未知字段**：Serde 默认静默忽略未知字段——面向**前向兼容的网络 API/消息消费端**通常应保留默认忽略（避免上游加新字段导致旧服务崩溃）；面向**本地配置文件或严格命令参数**则应显式标注 `#[serde(deny_unknown_fields)]`，防止把拼错的配置项名（如 `max_retires`）悄悄忽略掉（注：Serde 文档明确指出 `deny_unknown_fields` 与 `#[serde(flatten)]` 同时存在已知不兼容限制）；
   - **缺失字段 vs 显式 `null`**：在 JSON `PATCH`（局部更新）接口中，`Option<T>` 无法区分“字段未传递（保持原值）”与“字段显式传 `null`（清空原值）”；必须用带定制反序列化器的三态类型（如 `PatchField<T> { Absent, Null, Value(T) }` + `#[serde(default, deserialize_with = "deserialize_patch_field")]`）显式表达；
   - **`#[serde(default)]` 的误用风险**：严禁给安全关键或必填业务字段顺手加 `#[serde(default)]` 来“让反序列化更容易通过”，防止缺失字段被静默填成 `0`/`false`/空字符串（参见 `RS-ERR-001`、`RS-AGT-001`）；
   - **自描述格式 vs 非自描述格式边界**：JSON/TOML/YAML 属于自描述格式（数据流自带字段名与类型标签），而 `bincode`/`postcard` 等紧凑二进制格式属于非自描述格式；`#[serde(flatten)]`、`#[serde(untagged)]`、部分动态枚举标签与依赖 `deserialize_any` 的属性在非自描述格式上会报错或行为不一致，跨格式复用模型时必须逐一验证；
   - **枚举表示与演进**：显式选择标签形态（`#[serde(tag = "type")]` / `rename_all` 等）并在协议变更时保持向后兼容，评估未知变体处理（如 `#[serde(other)]` 仅适用于 unit 变体）。
3. **固定数值与精度协议约定**：跨语言 JSON 交互中注意 IEEE 754 `Number` 对超过 $2^{53}-1$ 整数（如 64 位雪花 ID）的精度截断风险，必要时按协议约定采用字符串编码并在边界显式解析校验。

#### 理由
仅依靠派生的 `Deserialize` 无法表达全部领域约束。混淆缺失与显式 null 可能使 PATCH 意外清空原值，忽略未知字段也可能让拼错的配置静默失效。
绝大多数线上接口“悄悄生效了错误配置”或“PATCH 更新意外清空了用户资料”，都源于直接把默认 `#[derive(Deserialize)]` 当成协议规范而未区分缺失、null、未知字段、格式自描述边界与领域校验。

#### 正例

【A类·合规样板】（Serde `1.0.230` / `serde_json 1.0.157` `ECOSYSTEM`）[`ecosystem/serde-contract/src/lib.rs`](./ecosystem/serde-contract/src/lib.rs) 同时演示了严格配置文件（`#[serde(deny_unknown_fields)]` + `#[serde(try_from = "RawStrictRetryFileConfig")]` 复用 `retry_config::RetryCount`）、兼容 API DTO 与三态 `PatchField<T>`。以下摘录字段与反序列化实现。`TryFrom` 校验配置和 API 输入，PATCH 先校验再应用，失败时保留原状态。

```rust
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum PatchField<T> {
    #[default]
    Absent,
    Null,
    Value(T),
}

/// Custom Serde deserializer turning present `null` into [`PatchField::Null`] and present values
/// into [`PatchField::Value`]. Must be paired with `#[serde(default)]` on the struct field so
/// absent fields yield [`PatchField::Absent`].
pub fn deserialize_patch_field<'de, D, T>(deserializer: D) -> Result<PatchField<T>, D::Error>
where
    D: Deserializer<'de>,
    T: Deserialize<'de>,
{
    match Option::<T>::deserialize(deserializer)? {
        Some(value) => Ok(PatchField::Value(value)),
        None => Ok(PatchField::Null),
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RetryPolicyPatch {
    #[serde(default, deserialize_with = "deserialize_patch_field")]
    pub max_retries: PatchField<u8>,
    #[serde(default, deserialize_with = "deserialize_patch_field")]
    pub label: PatchField<String>,
}
```

#### 反例

【E类·概念示意】对安全策略配置文件省略 `deny_unknown_fields` 且全字段加 `#[serde(default)]`——运维把 `require_tls` 拼错成 `requrie_tls: true` 后，程序静默加载成 `require_tls = false` 并正常启动！

#### 例外与边界

- **纯内部受控测试夹具或临时脚本**：无跨版本持久化或外部兼容契约时，可简化 DTO 层次，但仍不得用默认值静默遮蔽测试断言意图。

#### 参考资料

- [Serde Official Documentation - Container & Field Attributes (`deny_unknown_fields`, `default`, `try_from`, `other`)](https://serde.rs/attributes.html)（`ECOSYSTEM`）
- [Serde Official Documentation - Data Model & Self-Describing Formats](https://serde.rs/data-model.html)（`ECOSYSTEM`）

---

### RS-DB-001：合理配置数据库连接池与超时，严禁在数据库事务内执行不可回滚的外部网络副作用

- **规则 ID**：`RS-DB-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env Database`
- **规则依据**：`ECOSYSTEM`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：数据库连接池初始化配置、事务开启/提交/回滚作用域及事务内调用链；判定条件：连接池显式配置最大连接数、获取连接超时、语句/查询超时与空闲回收参数，事务作用域尽可能短小紧凑且**严禁在事务持有行锁期间发起远程 HTTP/RPC/消息发送等不可回滚的外部网络调用**（改用事务外调用或 Transactional Outbox 模式），并确保未显式 `commit()` 的事务对象在错误返回或异步取消 `Drop` 时安全回滚；提交证据：数据库事务边界评审与连接池参数配置说明。
- **自动化边界**：本仓库当前未集成真实数据库服务与驱动（如 SQLx / Diesel / SeaORM），本条为纯人工评审规则；不得把某 ORM 框架的默认连接池大小或事务回滚实现写成 Rust 语言保证。

#### 要求

1. **显式治理连接池与多级超时**：
   - 连接池大小必须根据数据库实例承受上限与并发工作负载审慎设定，**绝不盲目调大或留空无上限**；
   - 必须分别设置**获取连接超时（acquire timeout）**与**单条 SQL 执行超时（statement timeout）**，防止慢查询或连接池耗尽拖垮整个服务请求队列。
2. **严禁在数据库事务中夹带远程网络调用或重 CPU 阻塞**：
   - 在 `BEGIN ... COMMIT` 期间发起第三方支付/HTTP/RPC 请求，会长时间霸占数据库连接池槽位与数据库行锁，极易造成全库锁等待雪崩；
   - 更致命的是，若外部请求已成功但随后数据库 `COMMIT` 失败或连接断开，外部副作用**无法随数据库回滚**，必然产生跨系统数据永久不一致；应将外部通知拆至事务提交后（配合本地消息表 / Transactional Outbox 保证最终一致）。
3. **理解异步事务句柄 `Drop` 回滚的工程边界**：在异步驱动（如 SQLx）中，未提交的事务对象被 `drop` 时往往只能将连接标记并交由后台任务异步发送 `ROLLBACK`（无法在同步 `Drop` 中 `.await` 回滚完成）；对关键错误路径应优先显式 `tx.rollback().await` 并在日志中记录回滚失败，防止释放延迟与错误吞没（参见 `RS-RES-002`）。

#### 理由

数据库并发能力的核心瓶颈往往不是 Rust 应用 CPU，而是有限的连接槽位与行锁持有时长；事务内嵌远程调用是高并发服务连接池打满与分布式脏数据的头号隐患。

#### 正例

【E类·概念示意】事务内只做纯本地数据库读写并写本地 Outbox 事件记录，提交后再由独立异步投递器向外部发送通知：

```rust
// 概念示意（不绑定特定数据库驱动）：事务内零远程网络调用
async fn commit_order_with_outbox(pool: &DbPool, cmd: ValidatedOrder) -> Result<OrderId, DbError> {
    let mut tx = pool.begin_with_timeout().await?;
    let order_id = insert_order(&mut tx, &cmd).await?;
    insert_outbox_event(&mut tx, order_id, "order.created").await?;
    tx.commit().await?;
    Ok(order_id) // 外部通知由后台消费者异步读取 outbox 幂等投递
}
```

#### 反例

【E类·概念示意】在打开数据库事务锁定用户账户行后，同步 `await` 耗时数秒的外部银行网关 HTTP 接口，最后再执行 `tx.commit().await`——网关抖动瞬间锁死全表，且网关成功但提交超时后钱已扣而本地回滚。

#### 例外与边界

- **纯只读快照导出或明确隔离的离线批处理库**：在专用只读副本上执行受控长事务报表时，须使用独立连接池隔离，避免挤占在线交易池。

#### 参考资料

- [SQLx Documentation - Transactions & PoolOptions](https://docs.rs/sqlx/latest/sqlx/struct.Transaction.html)（`ECOSYSTEM`，具体驱动实现参考）
- [Microservices Pattern - Transactional Outbox](https://microservices.io/patterns/data/transactional-outbox.html)（`INDUSTRY`）

---

### RS-DB-002：以幂等键、数据库唯一约束/原子条件更新与有界分页保障持久化一致性，并验证失败后的最终状态

- **规则 ID**：`RS-DB-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env Database`
- **规则依据**：`OFFICIAL`、`ECOSYSTEM`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：写操作去重逻辑、余额/配额/状态机更新 SQL、批量查询与分页接口、集成测试断言；判定条件：持久数据唯一性与防并发覆盖依赖数据库唯一约束、`ON CONFLICT` 或带版本/余额条件的原子 `UPDATE ... WHERE`（不依赖“先查后写”应用层竞态），查询与批量写入均受有界分页/批大小限制（杜绝无 `LIMIT` 全表加载入 `Vec`），集成测试在失败/并发冲突后**回查数据库最终持久化状态**确认无脏写；提交证据：SQL 原子性审查记录、索引/唯一约束设计与最终状态验收用例。
- **自动化边界**：本仓库在纯内存样板 `quota-ledger` / `retry-config` 中已通过运行期测试落实“失败后状态不变”理念，但真实关系型数据库唯一约束、事务隔离级别与并发 SQL 竞争须由业务项目的真实数据库集成测试与人工评审把关。

#### 要求

1. **用数据库原子机制取代“先查后写”竞态**：
   - 严禁在应用层先 `SELECT` 检查是否存在或余额是否充足、再在独立语句中 `INSERT`/`UPDATE`——并发请求会同时通过检查造成重复记账或余额扣成负数；
   - 创建类写操作使用**业务幂等键 + 数据库唯一约束（`UNIQUE`）**或幂等 `UPSERT`；状态流转与配额扣减使用**带前置条件或乐观锁版本号的原子更新**（如 `UPDATE accounts SET used = used + $1, version = version + 1 WHERE id = $2 AND version = $3 AND used + $1 <= limit`），并严格检查 `rows_affected == 1`。
2. **禁止无界查询与逐条查库（N+1）**：
   - 面向外部的列表查询必须强制有界分页（优先基于稳定排序键的游标/Keyset 分页，慎用超大 `OFFSET`），并设定服务端硬上限；
   - 禁止在循环里对每条记录逐条发起 SQL 查询（N+1 问题），应在数据所在处通过批量条件查询或批量写入在合理批次大小内完成（节约数据库往返与连接资源）。
3. **验证失败后的最终持久化状态**：针对并发冲突、越界扣减、唯一键冲突与中途失败场景，测试不能只断言返回了 `Err(...)`，必须重新查询数据库确认既有数据与关联表保持预期一致状态，无半写入残留。

#### 理由

内存单测无法暴露跨请求、跨实例的并发数据库竞争；只有把唯一性与状态不变量下沉到数据库原子写入与约束层，并在集成测试中核验持久化终态，才能守住资金、配额与核心业务数据底线。

#### 正例

【E类·概念示意】通过带限额与版本号条件的单条原子 SQL 更新并检查受影响行数，从根源消除先查后写并发超扣：

```sql
-- 概念示意：将业务不变量与乐观锁下沉为单条原子更新条件
UPDATE quota_accounts
   SET used_bytes = used_bytes + $1,
       version    = version + 1
 WHERE tenant_id  = $2
   AND version    = $3
   AND used_bytes + $1 <= limit_bytes;
-- 应用层检查 rows_affected == 1；为 0 时区分版本冲突与超限失败，绝不假装成功
```

#### 反例

【E类·概念示意】应用层先 `SELECT used_bytes, limit_bytes`，在内存判断 `used + delta <= limit` 后再执行无条件 `UPDATE quota_accounts SET used_bytes = $1 WHERE tenant_id = $2`；两个并发请求同时通过内存检查并互相覆盖结果；或查询列表不加 `LIMIT` 直接将整张百万行订单表加载进 `Vec<Order>`。

#### 例外与边界

- **明确静态有界的极小字典表**（如十余条固定配置项）：允许单次加载并配合缓存，但仍建议在查询层保留显式安全上限防止表意外膨胀。

#### 参考资料

- [PostgreSQL Documentation - Concurrency Control & Constraints](https://www.postgresql.org/docs/current/mvcc.html)（`INDUSTRY` / 数据库通用原子性参考）

---

### 第19章 日志、可观测性与故障处理

### RS-OBS-001：采用结构化日志、Span 请求关联与稳定错误链，控制日志级别并严防高基数监控标签

- **规则 ID**：`RS-OBS-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`INFRA`、`LIB`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env Observability`
- **规则依据**：`ECOSYSTEM`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：服务日志埋点、`tracing` span 定义、错误传播与指标标签（labels/attributes）定义；判定条件：关键路径使用带结构化键值字段的事件（而非纯拼接字符串）并绑定请求关联 ID / span，错误遵循“仅在最终处理边界记录一次完整原因链，不在每层 `?` 传播途中重复 `error!` 刷屏”，且 Prometheus/OpenTelemetry 指标标签严格限制低基数枚举维度（严禁把 `user_id`/`request_id`/完整 URL/原始错误串放入指标标签）；提交证据：可观测性字段与指标标签维度评审表。
- **自动化边界**：本仓库当前未接入 `tracing` / Metrics 运行时依赖；日志级别恰当性、重复记录及指标标签基数爆炸风险属于设计审查范畴，须由人工评审把关。

#### 要求

1. **优先结构化日志与 Span 上下文关联**（参考 Microsoft `M-LOG-STRUCTURED`，`INDUSTRY`；Rust `tracing` 生态，`ECOSYSTEM`）：
   - 使用结构化字段（如 `request_id = %req_id, tenant = %tenant, status = status_code`）记录关键上下文，便于日志平台检索与聚合，避免靠正则解析自由拼接文本；
   - 在异步任务中正确传递 span（如 `tracing::Instrument::instrument`），注意不要用同步 `span.enter()` 守卫跨越 `.await`（与 `RS-ASYNC-003` 同理，会造成跨任务 span 错乱）。
2. **避免“每一层都打一条 `error!`”的日志风暴**：
   - 库层与内部领域函数通过 `Result` 携带清晰上下文与 `source()` 错误链向上传播（参见 `RS-ERR-004`），一般**不自行打印 `error!` 日志**；
   - 统一在最外层处理边界（HTTP 处理器、任务监督者、CLI 入口）按最终故障语义记录一次包含完整错误链的结构化日志，合理区分 `error`（需人工介入或服务故障）、`warn`（降级/可恢复异常/重试）、`info`（关键业务/生命周期里程碑）、`debug`/`trace`（排障细节）。
3. **严防指标高基数（High Cardinality）爆炸**：Metrics 标签（labels）只允许使用有限、可枚举的维度（如 `endpoint_template`、`status_class`、`error_kind`）；**严禁将无界高基数值**（`user_id`、`order_id`、`trace_id`、原始 query URL、客户端 IP、完整报错文本）写入 Metrics 标签，以免瞬间打爆时序数据库内存。高基数排障信息属于日志与分布式 Trace，而非 Metrics 标签。

#### 理由

跨层重复打印同一错误会在高并发故障时把磁盘与日志管道打满并掩盖真正根因；而哪怕只有一个高基数指标标签，也足以让监控系统因时间序列暴增而宕机。

#### 正例

【E类·概念示意】（`tracing` 生态参考）在边界处理层记录单次结构化错误，并仅为 Metrics 绑定低基数错误分类标签：

```rust
// 概念示意：高基数 request_id 记入结构化日志，低基数 error_kind 记入指标
tracing::error!(
    request_id = %ctx.request_id,
    error_kind = err.kind_label(),
    error = %err,
    "quota update failed at request boundary"
);
metrics::increment_counter!("quota_update_failures_total", "kind" => err.kind_label());
```

#### 反例

【E类·概念示意】底层函数先 `error!("db failed: {err}")` 再返回 `Err(err)`，中层和路由层各自再打一遍 `error!`，同时把 `user_id` 与完整错误消息作为 Prometheus label 上报。

#### 例外与边界

- **纯命令行本地工具（CLI）**：短生命周期单机工具可直接向 `stderr` 输出清晰人类可读诊断文本，按需提供 `--verbose` 或结构化 JSON 输出模式，不必强行引入整套分布式 Tracing 基础设施。

#### 参考资料

- [Tokio Tracing Documentation - Spans, Events & `Instrument`](https://docs.rs/tracing/latest/tracing/)（`ECOSYSTEM`）
- [Microsoft Pragmatic Rust Guidelines - Universal (`M-LOG-STRUCTURED`)](https://microsoft.github.io/rust-guidelines/guidelines/universal/#M-LOG-STRUCTURED)（`INDUSTRY`）

---

### RS-OBS-002：严禁在日志、`Display` 与 `Debug` 输出中泄露凭据、令牌、隐私数据或敏感连接信息

- **规则 ID**：`RS-OBS-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：承载密码、API Key、Bearer Token、Cookie、私钥、数据库连接串或个人敏感信息（PII）的全部结构体 `#[derive(Debug)]`、手工 `Debug`/`Display` 实现及日志打印点；判定条件：含敏感字段的类型**禁止自动 `#[derive(Debug)]`**，须手工实现脱敏 `Debug`（隐藏真实值，仅输出 `<redacted>` 或字段存在性）或使用专门的保密包装类型，日志与错误信息中不打印真实秘密及其可复原片段；提交证据：敏感数据结构脱敏 `Debug` 审查记录与防泄露单测。
- **自动化边界**：本条为纯人工评审规则；`#[derive(Debug)]` 在编译期合法且极易在报错 `{:?}` 或 `tracing::debug!(?config)` 时将整份含密码结构体倾倒进日志。

#### 要求

1. **禁止对包含敏感凭据的结构体直接使用 `#[derive(Debug)]`**：
   - 包含密码、API Key、访问令牌、Cookie、签名私钥或带鉴权的数据库连接 URI 的配置/会话结构体，**必须手工实现 `fmt::Debug`** 将敏感字段掩码为 `"<redacted>"`（或封装为自脱敏新类型 `SecretString`），防止任意一处 `{:?}` 格式化把真实秘密打入控制台、日志或报错消息；
   - 切勿在错误消息与日志中拼接完整的原始 HTTP `Authorization` 头、原始数据库连接串或包含凭据的环境变量值。
2. **明确 `Display` 与 `Debug` 的安全边界**：
   - `Display` 面向最终用户或运维排障，仅输出安全脱敏后的字段名、来源或状态摘要（例如“环境变量 `APP_API_TOKEN` 未配置”而非打印其值）；
   - `Debug` 用于开发者诊断，虽可比 `Display` 更详细，但**绝不豁免保密与隐私红线**。
3. **测试与文档同样遵守零真实秘密**：测试夹具与示例统一使用显式占位符（如 `<REDACTED_TOKEN>`、`example-invalid-placeholder`），不将真实生产/测试账号密码写入日志、快照或仓库文件。

#### 理由

一次随手的 `dbg!(&config)` 或 `tracing::error!(?cfg, "startup failed")` 就足以把生产数据库密码和第三方密钥永久写入集中日志系统、崩溃转储甚至工单截图，造成严重安全事故。

#### 正例

【D类·局部设计片段】为持有敏感令牌的结构体手工实现脱敏 `fmt::Debug`，同时保持其他非敏感诊断字段可读：

```rust
use std::fmt;

pub struct AuthConfig {
    pub endpoint: String,
    api_token: String,
}

impl fmt::Debug for AuthConfig {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("AuthConfig")
            .field("endpoint", &self.endpoint)
            .field("api_token", &"<redacted>")
            .finish()
    }
}
```

#### 反例

【D类·局部设计片段】给含明文 `pub db_password: String` 与 `pub jwt_secret: String` 的结构体直接写 `#[derive(Debug)]`，随后在启动失败时执行 `eprintln!("invalid config: {config:?}")`。

#### 例外与边界

- 无例外：凭据、令牌、私钥与敏感连接信息不得以明文或可复原片段输出至日志或默认 `Debug`。

#### 参考资料

- [Rust Standard Library - `std::fmt::Debug` & `DebugStruct`](https://doc.rust-lang.org/std/fmt/struct.DebugStruct.html)（`STD`）
- [OWASP Logging Cheat Sheet - Data to Exclude](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)（`INDUSTRY`）

---

### RS-OBS-003：确保启动与配置失败快速明确退出、后台任务异常可观测，并区分故障恢复与不可恢复中止

- **规则 ID**：`RS-OBS-003`
- **约束等级**：【强制】
- **适用场景**：`APP`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：`main` 启动初始化流程、配置加载失败处理、后台工作线程/异步任务最外层错误与 panic 捕获及进程退出码策略；判定条件：关键配置缺失或非法时在服务进入流量接收前**快速失败（fail-fast）**并返回非零退出码（不静默降级为危险默认配置继续运行），后台任务失败或 panic 必须被监督者观测、记录并按策略触发告警/重启或受控停机，绝不静默消失；提交证据：启动失败退出行为检查与后台任务异常监督说明。
- **自动化边界**：本仓库 `retry-config` CLI 测试已验证单机命令行非法参数返回非零退出码与清晰 `stderr` 诊断；长运行服务的后台监督策略、健康检查探针降级与优雅停机编排须由人工评审与服务集成测试验证。

#### 要求

1. **启动期配置与关键依赖校验坚持 Fail-Fast**：
   - 进程启动阶段解析配置、绑定端口、校验关键凭据存在性失败时，必须输出清晰脱敏诊断到 `stderr` / 启动日志并以明确非零退出码终止进程；
   - **严禁**在生产配置缺失或非法时悄悄回退到硬编码默认密码、不安全监听地址或未经批准的默认业务参数继续对外提供服务（参见 `RS-ERR-001`）。
2. **杜绝后台任务“无声死亡”**：
   - 任何后台线程或异步守护任务若因业务错误退出或发生 panic，必须在最外层被监督逻辑显式感知（通过 `JoinHandle` / 通道关闭 / panic hook 上报），记录清晰原因并依据任务关键性决定：**限速退避重启**（可恢复辅助任务）还是**触发整进程受控下线**（核心消费/写回任务不可用，继续假装“健康”只会放大积压）。
3. **区分局部可恢复故障与不可恢复进程中止**：单次外部请求失败或下游短暂抖动应通过错误返回、熔断、限流与就绪探针（readiness）降级消化，绝不因单条脏请求触发进程 `panic`；反之，当进程自身关键不变量彻底损坏（如核心状态锁中毒且无法安全重建）时，应拒绝继续服务并交由编排平台拉起健康实例。

#### 理由

把非法启动配置悄悄吞掉会让带病实例上线运行；而后台关键任务静默崩溃却仍让进程保持 200 OK 健康检查，则会制造“监控全绿但业务完全停摆”的恶性故障。

#### 正例

【A类·合规样板】[`examples/retry-config/src/main.rs`](./examples/retry-config/src/main.rs) 在入口显式区分三类退出码：成功返回 `0`（`ExitCode::SUCCESS`）、参数数量用法错误返回 `64`（`EXIT_USAGE_ERROR`）、配置格式/范围/非 UTF-8 校验失败返回 `2`（`EXIT_VALIDATION_ERROR`），并向 `stderr` 输出清晰失败诊断，绝不静默放行非法配置。

#### 反例

【E类·概念示意】服务启动读取端口或限额配置失败后只打印一行 `warn!` 就用硬编码默认值启动；或后台 Kafka 消费循环遇到 `Err` 直接 `break` 退出任务，主 HTTP 进程毫无察觉并继续对外宣告健康。

#### 例外与边界

- **明确设计为可选降级的非核心增强模块**（如可选指标推送端）：若架构文档明确规定该辅助组件不可用时主业务可降级继续运行，仍须发出明显告警指标与结构化日志，不可完全静默。

#### 参考资料

- [Rust Standard Library - `std::process::ExitCode`](https://doc.rust-lang.org/std/process/struct.ExitCode.html)（`STD`）

---

### 第20章 性能分析与优化

### RS-PERF-001：优化前先定义可衡量目标与真实基线，先算法复杂度与数据布局再做局部微优化

- **规则 ID**：`RS-PERF-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：以“性能优化”为目的的代码改动与架构提案；判定条件：明确待改善的目标指标（吞吐量、平均延迟、P95/P99 尾延迟或峰值内存占用）、真实工作负载剖析热点（flamegraph / perf / 分配器采样等实测证据），优先消除算法复杂度退化、无意义大对象分配/拷贝与低效数据结构选择，而非盲目对冷路径做破坏可读性的局部微优化；提交证据：性能目标说明、热点剖析证据与优化前后对比口径。
- **自动化边界**：本条为纯人工评审规则；本仓库未接入自动性能剖析与基准回归流水线，性能目标与热点归因须由开发者提供真实测量报告并经评审核验。

#### 要求

1. **先指标与剖析，后动代码**：在没有明确性能目标（吞吐、P99 尾延迟、内存峰值或 CPU 占用）和真实工作负载热点剖析之前，**禁止仅凭直觉对非热路径做复杂微优化**（例如把清晰可读的安全代码改成难懂的位技巧或引入 `unsafe`）。
2. **遵循收益递减优化优先级**：
   1. **系统 I/O 与算法复杂度**：消除 N+1 查询、不必要的同步阻塞、$O(n^2)$ 嵌套扫描与重复排序；
   2. **内存分配与数据布局**：减少热循环内的临时 `String`/`Vec` 堆分配（合理 `with_capacity`、复用缓冲区、切片借用）、收缩高频大枚举体积、改善数组连续局部性（参考第 9 章）；
   3. **锁竞争与并行度**：缩短临界区、用分片或无锁原子统计消除热点锁竞争（参考第 10 章）；
   4. **微架构与底层调优**：仅在前三层已充分优化且剖析证明热点仍集中在极小热循环时，再审慎评估特定指令/SIMD 或局部布局微调。
3. **区分三类性能陈述**：文档与评审中必须明确区分：
   - **理论复杂度与分配分析**（如 $O(\log n)$ vs $O(n)$、避免每轮分配 1 次 `String`）；
   - **特定工具链/平台的实测剖析观察**；
   - **可复现的统计基准数据**。

#### 理由

冷路径微优化对端到端延迟几乎毫无贡献，却会显著拉高维护成本与缺陷风险；而解决一次真正的算法退化或热路径重复分配，往往带来数量级改善且不牺牲内存安全。

#### 正例

【E类·概念示意】先通过真实火焰图与分配剖析确认主要 CPU 与堆分配开销集中在热循环内重复编译同一正则表达式及反复 `String::from` 分配，随后将正则提到循环外初始化并改为切片借用，最后在相同代表性输入样本下复测验证尾延迟与分配次数的真实改善。

#### 反例

【E类·概念示意】未经任何剖析就直接把业务配置解析里的普通索引改成 `unsafe { slice.get_unchecked(i) }`，声称“显著提升系统吞吐”，实则该函数只在进程启动时运行一次。

#### 例外与边界

- **日常显而易见的零成本好习惯**：如已知结果长度时调用 `Vec::with_capacity(n)`、函数参数优先接受 `&str`/`&[T]` 避免无谓 `clone`（参见 `RS-OWN-001`、`RS-MEM-002`），属于默认清晰写法，无需额外提交基准报告。

#### 参考资料

- [The Rust Performance Book - Profiling & Benchmarking](https://nnethercote.github.io/perf-book/)（`INDUSTRY` / Rust 核心团队成员维护指南）
- [Microsoft Pragmatic Rust Guidelines - Performance](https://microsoft.github.io/rust-guidelines/guidelines/performance/index.html)（`INDUSTRY`）

---

### RS-PERF-002：在正确构建模式、黑盒防优化与代表性样本下开展基准测试，明确 Criterion 与未接入基准的边界

- **规则 ID**：`RS-PERF-002`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`TOOL`、`ECOSYSTEM`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：所有宣称包含性能基准的测试代码、对比报告及构建配置；判定条件：基准测试在明确的 `--release`（或受控自定义优化 profile）下运行而非 debug 构建，使用 `std::hint::black_box`（Rust `1.66.0` 稳定）防止编译器死代码消除或常量折叠，测试输入具备真实代表性并记录硬件/OS/rustc 版本/构建配置，若提及 Criterion 或 `cargo bench` 须确认已真实接入运行而非纸面虚报；提交证据：可复现的基准源码、运行命令与环境参数记录。
- **自动化边界**：**本仓库当前未接入 `Criterion` 或任何性能基准门禁**（校验器会直接拒绝任何宣称 `性能基准` 为已接入自动化方式的规则）；本条为纯人工评审规则，供下游或后续接入性能专项时遵循。

#### 要求

1. **绝不在 Debug 构建下得出性能结论**：默认 `dev` profile 关闭大量优化并启用调试检查与溢出检查，debug 耗时与 release 耗时往往存在显著数量级差异；任何性能对比必须在明确记录的 release / 基准 profile（含 `opt-level`、`lto`、`codegen-units`、目标架构如 `target-cpu` 等设置）下执行。
2. **使用 `std::hint::black_box` 尽力阻止编译器消去被测逻辑，并认知其 best-effort 边界**：
   - 在现代 LLVM 优化下，未消费的返回值或编译期常量输入极易被折叠或死代码消除，测出失真的极短耗时；
   - 可通过 `std::hint::black_box`（自 Rust `1.66.0` 稳定，`STD`，兼容 `MSRV 1.85.0`）包裹基准输入与输出；但须牢记标准库文档明确指出 **`black_box` 仅是 best-effort 优化屏障，不提供绝对跨编译器/跨平台的不可优化保证**，关键微基准必要时仍需核对生成汇编或变化输入分布交叉验证。
3. **理解 Criterion 的适用场景与局限（`ECOSYSTEM`）**：
   - 稳定版 Rust 尚未稳定内置 `#[bench]` 宏（属 `UNSTABLE`），社区广泛使用 Criterion（`criterion.rs`）在稳定版上提供统计采样、预热、离群值分析与基线对比；
   - 微基准（microbenchmark）高度依赖缓存热态与单一数据分布，**不能替代真实数据分布、多核竞争与 I/O 场景下的端到端压测**；设计基准样本时必须包含典型大小、空/极小与边界大输入。

#### 理由

在 debug 模式下测速、被编译器死代码消除测出假高速、或只测单个 10 字节热缓存样本来外推生产表现，都会导致完全错误的技术选型。

#### 正例

【D类·局部设计片段】在稳定版基准函数中使用 `std::hint::black_box` 防止输入常量折叠与返回值被死代码消除（注：本片段为 `D类` 设计示意，本仓库未接入 Criterion 运行）：

```rust
use std::hint::black_box;

fn bench_sample_work(input: &[u8]) -> usize {
    let data = black_box(input);
    let count = data.iter().filter(|&&b| b != 0).count();
    black_box(count)
}
```

#### 反例

【E类·概念示意】在 `cargo test`（默认 debug 模式）里用 `Instant::now()` 包裹一行常量输入循环，测完后就把单次 debug 耗时差夸张地写成“性能大幅提升若干倍”。

#### 例外与边界

- **端到端宏观压测**：面向完整 HTTP/RPC 服务的外部负载压测无需在服务代码内部插 `black_box`，但仍须记录 release 构建配置、硬件规格、并发模型、预热时长及 P50/P95/P99 分位延迟。

#### 参考资料

- [Rust Standard Library - `std::hint::black_box`](https://doc.rust-lang.org/std/hint/fn.black_box.html)（`STD`，`1.66.0` 稳定）
- [The Rust Performance Book - Benchmarking](https://nnethercote.github.io/perf-book/benchmarking.html)（`INDUSTRY`）
- [Criterion.rs Documentation](https://bheisler.github.io/criterion.rs/book/)（`ECOSYSTEM`）

---

### RS-PERF-003：严禁虚构性能结论，审慎权衡编译耗时与二进制体积，优化不得破坏正确性、安全性或公开契约

- **规则 ID**：`RS-PERF-003`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`TOOL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：代码注释、PR 描述、文档、优化类提交及 `Cargo.toml` 中 `[profile.release]` 调整；判定条件：文档与提交中不包含任何未经真实复现测量编造的“提速 X% / 延迟降低 Y ms / 内存减少 Z%”数字；优化提交保留原有全部业务正确性、边界校验与内存安全不变量（不借优化名义移除校验或偷加 `unsafe`）；启用 LTO/单 codegen-unit/重度单态化前已权衡编译耗时与二进制体积代价；提交证据：实测数据复现说明或严格限定为理论复杂度分析的表述审查。
- **自动化边界**：本条为纯人工评审规则；静态检查无法判断 PR 描述里声称的提速百分比或延迟降幅究竟来自真实复现基准还是凭空臆造。

#### 要求

1. **零容忍虚构性能数字**：在代码注释、设计文档、手册、README、PR 说明及 AI 交付报告中，**严禁编造任何未经真实环境复现测量的百分比、吞吐量、延迟或内存下降数值**（参见 `RS-AGT-011`）。未实际跑过基准时，只允许诚实陈述理论时间/空间复杂度分析或明确的算法/分配消除事实，并标注“尚未实测基准”。
2. **正确性、安全性与契约永远高于性能**：遵循手册冲突裁决第 1–3 优先级，严禁以性能优化为由删除安全边界检查、改用无检查 `unsafe` 访问、关闭整数溢出保护、牺牲 UTF-8/协议合法性校验或悄悄破坏公开 API 契约。
3. **统筹权衡运行速度、编译时间与二进制体积**：
   - 大量泛型函数与嵌套 `impl Trait` 单态化会成倍增加编译时间与最终二进制体积，对重型公共逻辑可抽离非泛型内核（如 `fn process_inner(&[u8])`）；
   - 开启全程序 LTO（`lto = "fat"`）、`codegen-units = 1` 或 `opt-level = "s"/"z"` 时，应在发布 profile 评估其对 CI 编译时长、符号调试与运行期速度的实际利弊，不盲目套用“万能 Cargo 配置模板”。

#### 理由

虚构性能数据会误导团队接纳复杂甚至危险的代码改动；而为了极微弱的热点收益去破坏内存安全或让日常编译时间翻倍，从全生命周期工程成本来看得不偿失。

#### 正例

【E类·概念示意】PR 说明中如实写道：“将热循环内每次构造 `String` 改为借用 `&str`（理论消除每条记录 1 次堆分配，未在生产硬件运行完整 Criterion 基准），原全部单测与契约测试行为不变且全部通过。”

#### 反例

【E类·概念示意】未运行任何基准测试就在 PR 里编造大幅 QPS 提升与尾延迟下降百分比，同时为了追求速度移除了入口反序列化校验并引入未经验证的 `get_unchecked`。

#### 例外与边界

- 无例外：严禁虚构实测数据，严禁以牺牲 soundness 或业务正确性换取速度。

#### 参考资料

- [The Rust Performance Book - Compile Times & Binary Size](https://nnethercote.github.io/perf-book/compile-times.html)（`INDUSTRY`）
- [The Cargo Book - Profiles (`opt-level`, `lto`, `codegen-units`)](https://doc.rust-lang.org/cargo/reference/profiles.html)（`OFFICIAL` / `TOOL`）

---

### 第21章 测试、文档测试与质量门禁

### RS-TEST-001：按单元测试、集成测试、契约测试与文档测试分层覆盖正常、边界、非法输入及失败后最终状态

- **规则 ID**：`RS-TEST-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`examples/retry-config/tests/contract.rs`、`examples/retry-config/tests/cli.rs`、`cargo +1.100.1 test --workspace --all-targets --locked`、`cargo +1.100.1 test --workspace --doc --locked`、`python -B scripts/verify.py --msrv`
- **自动化覆盖**：根 Workspace 四套纯标准库样板的单元、集成、CLI、并发与 rustdoc 文档测试双链真实执行
- **自动化边界**：`cargo test --workspace --all-targets` 与 `--doc` 真实执行并验证四套样板的单元、集成、CLI、并发与文档测试；但新增业务逻辑是否遗漏关键边界分支、断言是否真正核验了失败后的最终状态，仍须人工评审检查。

#### 要求

1. **清晰划分四类 Rust 测试职责（The Rust Book & Rustdoc Book，`OFFICIAL`）**：
   - **单元测试（`#[cfg(test)] mod tests`）**：与源码同文件/同模块，专注内部算法、私有辅助函数与细粒度不变量验证；
   - **集成测试（`tests/*.rs`）**：以**外部独立 crate 视角**消费公开 API，检验可见性、导出路径、跨边界错误处理与端到端行为（例如 CLI 进程退出码、`stdout`/`stderr`）；
   - **业务契约测试**：把关键不变量提取为共享外部验证逻辑，确保合法实现通过而违反业务语义的反例（哪怕编译和 Clippy 全绿）必然被检出；
   - **文档测试（doctest）**：在公开 API 的 rustdoc 注释中编写可编译运行的示例，由 `cargo test --doc` 自动防漂移，避免“文档里的示例代码早就编不过了”。
2. **四维用例齐全，且必须验证失败后的可观察终态**：核心逻辑测试必须覆盖**正常输入**、**边界极值**（空串、0、最大/最小值、多字节边界）、**非法输入**与**并发/资源耗尽故障**；在错误路径下，不仅要断言返回了精确错误变体，更要断言**原有状态未被半修改污染**。
3. **测试必须确定性且可重复**：严禁依赖 `std::thread::sleep` 赌时序、严禁依赖公网实时响应、严禁依赖 `HashMap` 随机遍历顺序来制造脆弱（flaky）测试。

#### 理由

只测“开心路径（happy path）”或只断言 `is_err()` 而不核对错误类型与最终状态的测试，会放过大量吞错、半更新与边界截断缺陷；不维护 doctest 则会让公开文档迅速腐烂。

#### 正例

【A类·合规样板】本仓库在四个样板中完整实践四层测试：[`examples/retry-config/tests/contract.rs`](./examples/retry-config/tests/contract.rs) 验证公开 API 与非法配置失败终态，[`examples/retry-config/tests/cli.rs`](./examples/retry-config/tests/cli.rs) 验证真实二进制退出码与标准流输出，[`examples/label-catalog/tests/text-and-collections.rs`](./examples/label-catalog/tests/text-and-collections.rs) 验证中文 UTF-8 边界与有序输出，[`examples/state-gate/tests/concurrency.rs`](./examples/state-gate/tests/concurrency.rs) 用 `Barrier`（零 `sleep`）验证多线程容量上限与 unwind 回收，各库 `src/lib.rs` 均附可通过 `cargo test --doc` 的文档测试。

#### 反例

【D类·局部设计片段】假设存在 `update_quota` 接口，集成测试只测 `assert!(update_quota(10).is_ok())` 和 `assert!(update_quota(u64::MAX).is_err())`，既不检查返回的是 `Overflow` 还是 `QuotaExceeded`，也不检查失败后 `ledger.used()` 是否仍等于 `10`。

#### 例外与边界

- **难以稳定模拟的硬件或底层 OS 故障**（如磁盘物理坏道）：可通过受控 Trait 注入或故障模拟测试覆盖处理分支，并在测试文档中如实说明未覆盖的真实硬件条件。

#### 参考资料

- [The Rust Programming Language - Test Organization](https://doc.rust-lang.org/book/ch11-03-test-organization.html)（`OFFICIAL`）
- [The Rustdoc Book - Documentation Tests](https://doc.rust-lang.org/rustdoc/write-documentation/documentation-tests.html)（`OFFICIAL` / `TOOL`）

---

### RS-TEST-002：预期编译失败与静态诊断测试必须校验精确错误码、目标身份与主 Span，严禁把任意编译失败算作通过

- **规则 ID**：`RS-TEST-002`
- **约束等级**：【推荐】
- **适用场景**：`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`编译诊断`、`静态检查`、`人工评审`
- **验证入口**：`scripts/verify_lib/diagnostics.py`、`python -B scripts/verify.py --diagnostics`
- **自动化覆盖**：Cargo JSON 精确校验错误码、目标身份、primary span 行号、正反对照与无意外报错
- **自动化边界**：`diagnostics.py` 通过 Cargo `--message-format=json` 在隔离临时沙箱中精确校验全部正反例的退出码、精确诊断码（`E0382`/`E0502`/`E0515`/`E0597`/`clippy::unwrap_used`/`clippy::expect_used`）、目标包与 `src_path` 身份、primary span 源文件和行号，且拒绝任何意外附加错误；但宏库常用的第三方快照工具（如 `trybuild`）当前未在本仓库引入。

#### 要求

1. **拒绝“只要编译失败就算通过”的脆弱检验**：
   - 验证某个 API 或规范能触发编译拒绝（或 Clippy 拒绝）时，若只断言 `exit_code != 0`，则一处拼写错误、缺依赖或完全无关的语法错误都会让反例“虚假通过”；
   - 必须解析结构化诊断（如 `cargo check/clippy --message-format=json` 产出的 `compiler-message`），同时验证：**非零退出码**、**精确预期诊断码**、**目标包与 target 身份**、**primary span 落在预期源文件与行号**，且**无预期之外的其他编译错误**。
2. **正反例成对隔离验证，不污染合规库**：
   - 预期失败反例与合规对照正例成对存放于隔离夹具目录（如本仓库 `fixtures/`），不得混入正常库的公共 API，也不得通过“临时改坏正式源码再改回来”的方式运行负向测试；
   - 验证 Workspace lint 拒绝（如 `clippy::unwrap_used`）时，必须通过真实的 `[lints] workspace = true` 继承触发，严禁在测试脚本里额外拼接 `-D clippy::unwrap_used` 来制造虚假通过。
3. **准确认知稳定版 rustdoc `compile_fail,E0382` 的真实限制（`TOOL` / `UNSTABLE`）**：
   - Rustdoc Book 明确说明：在 `compile_fail` 后附加错误码（如 `` ```compile_fail,E0382 ``）的精确错误码校验**目前仅在 Nightly 工具链配合 `-Z unstable-options` 时才真正生效**；
   - 在稳定版 Rust（包括本项目实测验证的 `1.85.0` 与 `1.100.1`）下，`rustdoc --test` 遇到 `` ```compile_fail,E0382 `` 时**不会校验错误码是否真的是 `E0382`**——即便示例实际因完全无关的 `E0308` 类型错误或语法错误编译失败，稳定版 `rustdoc` 仍会返回通过（退出码 `0`）；
   - 因此，核心预期编译失败门禁必须采用 Cargo `--message-format=json` 结构化诊断校验，绝不能把稳定版 `compile_fail,EXXXX` 包装成精确错误码验证。

#### 理由

如果反例因语法拼写错误而不是预期所有权错误编译失败，门禁就形同虚设；若靠脚本硬塞 `-D` 标志测 Clippy，则会完全漏掉“成员包忘了写 `[lints] workspace = true`”这一最常见的真实工程事故。

#### 正例

【工程实证】[`scripts/verify_lib/diagnostics.py`](./scripts/verify_lib/diagnostics.py) 在临时隔离工作区复制根 Workspace 配置并运行真实 `cargo +1.100.1 check/clippy --message-format=json`，同时验证预期正例成功、预期反例精确命中目标错误码与 primary span 行号、且无非预期错误。

#### 反例

【E类·概念示意】测试脚本只执行 `cargo check` 并检查 `returncode != 0`，结果夹具里漏写了一个分号触发语法错误，脚本却报告“成功拦截了 `E0382` 移动后使用错误”。

#### 例外与边界

- **依赖未稳定内部诊断文案细节**：精确诊断校验应锁定稳定的错误码、lint 名称与 primary span 位置，而非脆弱地全字匹配跨版本可能微调的编译器提示散文。

#### 参考资料

- [The Cargo Book - External Tools & JSON Messages](https://doc.rust-lang.org/cargo/reference/external-tools.html)（`TOOL` / `OFFICIAL`）
- [The rustc Book - JSON Output Format](https://doc.rust-lang.org/rustc/json.html)（`TOOL` / `OFFICIAL`）

---

### RS-TEST-003：禁止通过删除测试、削弱断言或隐藏忽略关键目标制造通过，必须诚实核验真实执行数量与双模式/MSRV 矩阵

- **规则 ID**：`RS-TEST-003`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`文档测试`、`人工评审`
- **验证入口**：`scripts/verify_lib/runner.py`、`scripts/verify_lib/selftest.py`、`python -B scripts/verify.py --workspace`、`python -B scripts/verify.py --self-tests`、`python -B scripts/verify.py --msrv`
- **自动化覆盖**：必需集成测试目标身份、非零真实执行、双工具链/指定 release 双构建模式及 Python 自测防跳过门禁
- **自动化边界**：本仓库 `runner.py` 与 `selftest.py` 强制校验必需 Rust 集成测试目标的真实存在性、非零有效执行数（拒绝目标消失、零测试、`autotests = false` 或必需目标内跳过用例），按包核验必要单元测试及 doctest、双工具链（`1.100.1` 与 `1.85.0`）及指定数值目标的 debug + release 双构建模式执行，且校验 Python 自测无模块/类级跳过漏网；但业务新增需求是否漏写对应测试用例、单条测试内部断言是否被悄悄改弱，仍须人工审查 Diff。

#### 要求

1. **严禁伪造门禁通过（零容忍红线，参见 `RS-AGT-011`）**：
   - 禁止通过删除失败测试、给失败用例贴 `#[ignore]` / `skipTest`、放宽误差范围、改弱断言或把 `cargo test` 换成 `cargo test --no-run` / `cargo check` 来让流水线变绿；
   - 任何测试套件或必需集成测试目标出现“0 个测试实际执行”（例如误配 `autotests = false`、模块级跳过或条件编译掏空），门禁必须明确失败，而非因进程退出码为 `0` 而静默放行。
2. **诚实对齐声明能力与实际执行矩阵**：
   - 验证入口文档、映射表与机器可读元数据所宣称的能力，必须与执行器**实际调度并执行**的构建模式（debug / release）、工具链（开发链 / MSRV）和目标集合严格一致；
   - 单次 `cargo test --release` 不能冒充默认 debug 测试，反之亦然；`cargo check` 只能证明编译通过，不能证明运行期正确性。
3. **保留失败用例作为永久回归护栏**：每次修复真实缺陷或审核整改后，必须先有可稳定复现问题的失败用例，修复后保留该用例进入长期回归套件。

#### 理由

Rust `cargo test` 在某个集成测试文件被误删除或全被 `#[ignore]` 时仍可能返回退出码 `0`；如果不核验目标身份与非零有效执行数，整个质量门禁可能在无人察觉的情况下悄然空转。

#### 正例

【工程实证】[`scripts/verify_lib/runner.py`](./scripts/verify_lib/runner.py) 结合 `cargo metadata` 核对全部必需集成测试目标的包/target/路径身份，归一化终端环境（`--color never` 与屏蔽 `CARGO_TERM_QUIET`/`VERBOSE` 干扰）并强制断言每个目标实际运行且通过数 `> 0`，同时在 `1.100.1` 与 `1.85.0` 下对 `quota-ledger` 的两个数值目标分别独立执行默认与 `--release` 测试。

#### 反例

【E类·概念示意】测试发现某边界用例失败后，给该用例加上 `#[ignore = "later"]` 或将 `assert_eq!(err, QuotaError::ArithmeticOverflow)` 改为 `assert!(res.is_err())`，再汇报“全部测试通过”。

#### 例外与边界

- **下游可选慢测试/外部环境测试**：本仓库注册的必需目标不接受跳过。下游可另设非必需用例，允许在集成测试文件中将个别需要特殊外部环境的用例标为 `#[ignore = "原因"]`，前提是该目标中仍有非零核心测试在默认门禁实际执行且通过，并在报告中诚实记录被忽略项（全员忽略必须被拒绝）。

#### 参考资料

- [The Cargo Book - `cargo test` & Target Auto-Discovery](https://doc.rust-lang.org/cargo/commands/cargo-test.html)（`TOOL` / `OFFICIAL`）
- [The rustc Book - Tests (`libtest`)](https://doc.rust-lang.org/rustc/tests/index.html)（`TOOL` / `OFFICIAL`）

---

### RS-TEST-004：厘清 `cargo test`、`rustdoc`、`cargo-nextest`、Miri 与性能基准的分工及未接入工具的诚实声明边界

- **规则 ID**：`RS-TEST-004`
- **约束等级**：【参考】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`ECOSYSTEM`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：项目 CI 配置、测试文档及质量报告中提及的各类验证工具；判定条件：准确区分 `cargo test`（标准单元/集成测试与文档测试）、`cargo-nextest`（第三方并行隔离运行器，不支持 doctest）、Miri（Nightly 解释器检查纯 Rust `unsafe`）、Criterion（统计基准测试）与人工评审的职责边界，且**严禁把项目尚未安装或未实际执行的工具写入已接入自动化门禁或验收通过结论**；提交证据：CI 工具清单与测试报告范围声明核对。
- **自动化边界**：本仓库当前校验器显式拒绝在规则验证入口中声明未接入的 `miri`、`nextest`、`criterion`、`bench`、`+nightly` 命令；下游项目选型与报告诚实度仍需评审把关。

#### 要求

1. **按工具真实能力组合验证体系，不互相冒充**：
   - **`cargo test`（官方内置）**：标准库单元/集成测试与 `rustdoc` 文档测试（`--doc`）的通用基线；同一测试二进制内多个测试默认共享进程并行跑在多线程中（因此进程全局状态如环境变量、当前工作目录不可并发污染）；
   - **`cargo-nextest`（`ECOSYSTEM` 第三方工具）**：为每个测试分配独立 OS 进程、提供更清晰的超时/重试/JUnit 报告与大型仓库加速，但**不执行 rustdoc 文档测试**（仍须配合 `cargo test --doc`），且属额外依赖工具；
   - **Miri（`TOOL`/`UNSTABLE`）**：专查纯 Rust `unsafe` 的部分 UB 路径（见 `RS-UNSAFE-004`），无法覆盖外部 C FFI 与全量并发交错；
   - **Criterion（`ECOSYSTEM`）**：专做统计性能基准（见 `RS-PERF-002`），不替代功能正确性回归测试；
   - **人工评审**：承担架构合理性、需求语义一致、安全威胁模型与未覆盖边界的最终把关。
2. **诚实报告验证边界**：任何未在当次任务中实际执行的工具、目标平台（如 Linux / 32 位）、外部服务或线上 CI，必须在文档与交付报告中显式列为“未验证”，绝不可借助“结构检查通过”或“计划未来接入”混淆视听。

#### 理由

不同质量工具覆盖的是彼此正交的风险维度；错误期待单一工具包打天下，或者把规划中的工具写成已生效门禁，都会在团队与审计中制造致命盲区。

#### 正例

【工程实证】本仓库明确声明已接入 `cargo fmt`、`cargo check`、`cargo clippy`、`cargo test`（含 `--doc` 与指定 `--release`）、`cargo doc`、`1.85.0` MSRV 验证、Cargo JSON 精确诊断、隔离生态专题验证（`ecosystem/`）与 Python 自测；同时在凡例、附录与校验器中如实标注 `Miri`、`Criterion`、`cargo-nextest`、Web 框架、关系型数据库与原生 C FFI 链接测试均**尚未接入**，不虚报为自动化覆盖。

#### 反例

【E类·概念示意】仓库 CI 仅跑了 `cargo nextest run`，却在报告中宣称“全部文档测试与内存安全验证已通过”，实际既没跑 `cargo test --doc`，也没跑 Miri。

#### 例外与边界

- **大型多 crate 业务仓库引入 `cargo-nextest`**：只要显式记录安装来源、版本固定策略并额外保留 `cargo test --doc`，即可作为 `cargo test` 的高效补充运行器。

#### 参考资料

- [The Cargo Book - `cargo test`](https://doc.rust-lang.org/cargo/commands/cargo-test.html)（`TOOL` / `OFFICIAL`）
- [cargo-nextest Documentation](https://nexte.st/)（`ECOSYSTEM`）

---


## 第八篇 AI 智能体协同编码

### 第22章 AI 智能体协同编码专项规约

本章面向在 Rust 仓库中执行分析、改码、测试与评审的 AI 编程助手（Agent / LLM）以及审阅 AI 产出的工程师。与前七篇通用的 Rust 工程条款不同，本章聚焦 **AI 在 Rust 编码中反复出现的捷径与语义漂移模式**，每条规则均明确指出**AI 常见失误、快速识别信号、拒绝条件、正确替代方式与交付前必须提供的证据**。

---

### RS-AGT-001：严禁 AI 为通过编译、Clippy 或省去错误传播而静默篡改业务语义与错误处理契约

- **规则 ID**：`RS-AGT-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`fixtures/semantic/bad_default_fallback`、`scripts/verify_lib/diagnostics.py`、`python -B scripts/verify.py --diagnostics`、`python -B scripts/verify.py --self-tests`
- **自动化覆盖**：语义静默回退反例（`unwrap_or_default()` 覆盖为 `0`）被共享业务契约捕获及验证器自测防退化
- **自动化边界**：本仓库通过 `fixtures/semantic/bad_default_fallback`（静态检查全绿、却因调用 `unwrap_or_default()` 将非法输入静默转为 `Ok(0)` 并覆盖状态为 `0` 而被共享业务契约测试证伪）与 `scripts/tests/` 回归自测演示该类语义篡改的真实拦截；但真实业务项目中任意需求语义、权限校验与状态流转是否被 AI 悄悄改写，仍须结合契约测试与人工 Diff 评审把关。

#### 要求

1. **AI 常见失误模式**：当项目启用 `clippy::unwrap_used = "deny"` / `expect_used = "deny"` 或函数签名返回 `T` 而非 `Result<T, E>` 时，AI 往往不愿沿调用链正确传播错误，而是机械把 `.unwrap()` 改写成 `.unwrap_or_default()`、`.unwrap_or(3)`、`.ok()` 或 `let _ = ...`，把原本必须失败的业务输入悄悄变成“带默认值的成功结果”。
2. **识别信号**：Diff 中出现新引入的 `unwrap_or` / `unwrap_or_default` / `unwrap_or_else(|_| 常量)`、`if let Ok(...)` 吞掉 `Err` 分支、把业务校验错误折算成 `0`/`false`/空集合，或把失败退出码改为 `0`。
3. **拒绝条件**：凡未经需求或契约明确约定、擅自将非法输入/故障路径改写为静默默认值或放宽错误分类的改动，**一律拒绝合并**——即便编译与 Clippy 全绿。
4. **正确替代方式**：沿受影响调用链正确升级为 `Result<T, DomainError>` 并用 `?` 传播（参见 `RS-ERR-001`、`RS-ERR-002`），保持非法输入明确失败且不污染既有状态；确需更改公开返回签名时同步更新全部调用方、测试与文档。
5. **交付前必须提供的证据**：提供覆盖正常、边界与非法输入的实测结果，证明非法输入仍返回预期精确错误且失败后原状态保持不变。

#### 理由

AI 为求“立刻通过编译与 lint”而替换出的静默回退代码，往往在静态分析上完美无瑕，却会彻底破坏线上业务契约（如把非法重试次数经 `unwrap_or_default()` 静默覆盖成 `0` 禁用重试、或把越界配额静默清零）。

#### 正例

【A类·合规样板】[`examples/retry-config/src/lib.rs`](./examples/retry-config/src/lib.rs) 通过显式 `RetryConfigError`（`Empty`、`InvalidFormat`、`OutOfRange`）与 `?` 传播全部非法输入并在失败时保留上次已提交状态；【工程实证】[`scripts/verify_lib/diagnostics.py`](./scripts/verify_lib/diagnostics.py) 证明合法样板通过共享契约测试，而反例被精准检出。

#### 反例

【C类·可编译语义反例】[`fixtures/semantic/bad_default_fallback/src/lib.rs`](./fixtures/semantic/bad_default_fallback/src/lib.rs)（初始值为 `DEFAULT_RETRIES = 3`）为了绕过 `clippy::unwrap_used`，在 `update_from_str` 中使用 `parse_retry_count(raw).map(RetryCount::get).unwrap_or_default()` 将非法输入静默转为 `Ok(0)` 并把内部状态覆盖为 `0`——它通过了 `cargo clippy -- -D warnings`，但被外部共享契约测试当场抓获。

#### 例外与边界

- **需求或外部接口文档显式规定的合法缺省值**：当字段明确定义为“缺失时取约定默认值，但传了非法格式仍须报错”时，必须在代码中显式区分 `Missing`（合法缺省）与 `Invalid`（必须报错），并附上两类独立断言测试。

#### 参考资料

- [The Rust Programming Language - Recoverable Errors with `Result`](https://doc.rust-lang.org/book/ch09-02-recoverable-errors-with-result.html)（`OFFICIAL`）
- [Microsoft Pragmatic Rust Guidelines - Agents & LLMs](https://microsoft.github.io/rust-guidelines/agents/)（`INDUSTRY`）

---

### RS-AGT-002：修改代码前必须探测真实工具链、Edition、MSRV、Features 与目标平台，禁止凭记忆或 `stable` 别名臆测

- **规则 ID**：`RS-AGT-002`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 执行记录中的前置只读检查与最终交付报告中的环境信息；判定条件：AI 在修改文件前已读取根与目标 `Cargo.toml`、`rust-toolchain.toml`、`Cargo.lock` 及仓库维护规则，并实测 `rustc`/`cargo`/`clippy`/`rustfmt` 真实版本号与目标平台，未把 `stable` 别名、开发工具链版本与 MSRV 混为一谈，未在低 MSRV 工程中盲目引入更高版本才稳定的语法或标准库 API；提交证据：交付报告中记录实际探测到的确切工具链版本、MSRV 与平台信息。
- **自动化边界**：本仓库 `--msrv` 会在 `1.85.0` 下捕获超出 MSRV 的编译错误，但 AI 是否在改码前完整核对 Features、目标平台、已有未提交差异以及是否在说明中把 `stable` 当作固定版本号，仍须人工审查。

#### 要求

1. **AI 常见失误模式**：跳过仓库探查直接写代码，凭训练语料记忆默认把项目当成 Edition 2021 或某“最新 stable”，在 `MSRV 1.85.0` 项目里直接调用 `1.88.0` 的 `let chains`、`1.90.0` 的 `checked_sub_signed` 或 `1.91.0` 的 `floor_char_boundary`；或者看到 `rustc +stable` 就把 `stable` 写成固定版本保证。
2. **识别信号**：AI 声称“在 stable Rust 下已兼容”却未给出精确版本号；未读 `Cargo.toml` 就修改源码导致 MSRV 失败；或在文档中混淆“当前开发工具链”与“永久最新版本”。
3. **拒绝条件**：未核对工程真实配置与现有工作区差异即覆盖修改、或将开发工具链特有特性无标注写入 MSRV 路径的提交，**直接拒绝**。
4. **正确替代方式**：严格执行本手册[第四节“AI 前置执行协议”](#四ai-前置执行协议)，改码前只读检查 `Cargo.toml`、`rust-toolchain.toml`、`git status` 与实际工具版本，遇到版本边界以官方固定版本文档与实际工具链验证为准。
5. **交付前必须提供的证据**：在交付说明中列出实测的 `rustc`/`cargo`/`clippy`/`rustfmt` 精确版本号、目标三元组（host/target）及核对过的基线文件。

#### 理由

Rust 每六周发布一个新版本，不同 Edition 与 MSRV 之间的语法和标准库可用集合存在精确边界；不探测实情就写代码，极易引入在本地新工具链通过但在 MSRV 流水线崩盘的隐藏缺陷。

#### 正例

【A类·合规样板】在编写 [`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 的 `safe_utf8_prefix` 前，先核实 `str::floor_char_boundary` 直到 Rust `1.91.0` 才稳定，因此在 `MSRV 1.85.0` 样板中改用自 `1.9.0` 稳定的 `is_char_boundary` + `1.20.0` 稳定的 `str::get`，并在 `1.100.1` 与 `1.85.0` 上双链验证通过。

#### 反例

【E类·概念示意】AI 未检查 `rust-version = "1.85"`，直接写出 `s.floor_char_boundary(max)`，仅用本机 `1.100.1` 跑通后就汇报“全基线兼容”。

#### 例外与边界

- **纯离线文档文本校对（不涉及任何代码、API 版本或命令）**：若仅修正错别字且不触及技术版本声明，可免跑全量工具链编译，但仍须如实标注未运行构建。

#### 参考资料

- [本仓库版本与工具链策略](./docs/version-policy.md)（`LINGXIAO`）
- [Rustup Overrides & Toolchains](https://rust-lang.github.io/rustup/overrides.html)（`OFFICIAL` / `TOOL`）

---

### RS-AGT-003：禁止 AI 为消除借用检查报错而无依据叠加 `.clone()` 或 `.to_owned()`

- **规则 ID**：`RS-AGT-003`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 生成或修改的 Diff 中所有新增 `.clone()`、`.to_owned()`、`.to_string()`、`String::from(...)` 与集合整体克隆点；判定条件：每一处新增克隆均能解释为何需要独立所有权或共享句柄语义（例如跨所有权边界返回、历史快照隔离或共享句柄引用计数），不存在仅因函数签名过度索取所有权或循环内借用顺序混乱而机械塞入的盲目克隆；提交证据：对热路径或大型结构新增 `.clone()` 的简短语义说明。
- **自动化边界**：本条为纯人工评审规则；Clippy `redundant_clone` 仅能识别局部明显冗余克隆，无法识别“本来该改为 `&str`/`&[T]` 借用参数却被 AI 改成传值 + 调用方 `.clone()`”的架构退化。

#### 要求

1. **AI 常见失误模式**：遇到 `E0382`（move 后使用）或 `E0502`（可变与不可变借用冲突）时，AI 最常见的膝跳反射是在报错变量后面直接补上 `.clone()`，甚至在循环内部克隆整个 `Vec`、`HashMap` 或配置对象，而且没有分清 `Clone` 到底产生独立副本还是仅递增 `Rc`/`Arc` 引用计数（参见 `RS-OWN-005`）。
2. **识别信号**：修改后函数签名未变、借用作用域未整理，却在调用点或循环内凭空多出多处 `.clone()` / `.to_string()`，或只为了读一个字段长度就克隆整个字符串/结构体。
3. **拒绝条件**：仅以“借用检查器报错”为由机械添加 `.clone()`、却本可通过缩小借用作用域、改为只读借用参数（`&str`/`&[T]`）或拆解字段借用解决的改动，**拒绝合并**。
4. **正确替代方式**：先分析数据流与所有权边界（参见 `RS-OWN-001`、`RS-OWN-002`、`RS-OWN-004`）：
   - 只读访问改为 `&T`/`&str`/`&[T]`；
   - 读写冲突先提取轻量值结束共享借用再修改；
   - 确需跨生命周期独立持有时才显式克隆，对共享句柄统一使用 `Rc::clone(&x)` / `Arc::clone(&x)` 标明语义。
5. **交付前必须提供的证据**：若改动确需新增非平凡对象克隆，在变更说明中明确指出其所有权归属理由及克隆语义（独立副本 vs 共享句柄）。

#### 理由

无依据叠加 `.clone()` 不仅在热路径制造隐蔽堆分配与内存膨胀，更会掩盖错误的所有权边界设计，甚至在含 `Arc`/`Rc` 字段的结构上制造“误以为深拷贝了独立快照”的严重共享状态缺陷。

#### 正例

【A类·合规样板】在 [`examples/label-catalog/tests/ownership.rs`](./examples/label-catalog/tests/ownership.rs) 中，通过先读取 `previous_len = catalog.lookup("release").map_or(0, str::len)` 结束共享借用，再执行 `catalog.insert(...)` 更新，零克隆解决借用冲突。

#### 反例

【D类·局部设计片段】遇到 `E0502` 后直接写出 `let cloned_map = catalog.clone();` 以便一边遍历 `cloned_map` 一边修改 `catalog`，引入整表堆克隆。

#### 例外与边界

- **极低频配置初始化或测试夹具准备代码**：清晰度优先于极微小的单次分配，但仍须确保不会混淆共享句柄 `Clone` 与独立快照语义。

#### 参考资料

- [The Rust Programming Language - References and Borrowing](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html)（`OFFICIAL`）
- [本手册第 3 章 `RS-OWN-001`–`RS-OWN-005`](./现代 Rust 开发手册（凌霄版）.md#第3章-所有权移动借用与生命周期)（`LINGXIAO`）

---

### RS-AGT-004：禁止 AI 为消除生命周期或跨线程报错而无依据引入 `Arc`、`Mutex`、`RefCell` 或 `'static` / `Box::leak`

- **规则 ID**：`RS-AGT-004`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`STD`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 新增的 `Arc<Mutex<T>>`、`Rc<RefCell<T>>`、冗余 `'static` 约束及 `Box::leak` / `once_cell` / 全局可变状态；判定条件：每处共享所有权与内部可变性均源于真实的并发或共享拓扑需求（而非逃避正常借用或结构体字段拆分），无单线程场景滥用 `Arc<Mutex<T>>`，无为满足 `'static` 而在请求路径调用 `Box::leak` 制造永久内存泄漏；提交证据：引入共享指针或内部可变性的并发/拓扑必要性说明。
- **自动化边界**：本条为纯人工评审规则；`Arc<Mutex<T>>`、`Rc<RefCell<T>>` 与 `Box::leak` 均为完全合法的安全 Rust，编译器不会拦截滥用，必须由人工代码评审识别架构退化。

#### 要求

1. **AI 常见失误模式**：当遇到结构体字段借用冲突、跨闭包借用或 `spawn` 要求的 `'static` 生命周期报错时，AI 经常直接把普通结构体字段包成 `Arc<Mutex<T>>` 或 `Rc<RefCell<T>>`，把正常的编译期借用检查推迟成运行期 `RefCell` panic 或死锁风险；更甚者调用 `Box::leak(Box::new(...))` 把局部值硬转成 `&'static` 来敷衍编译器。
2. **识别信号**：单线程代码出现 `Arc<Mutex<...>>`；本来清晰的有向所有权树突然出现 `Rc<RefCell<...>>`；请求处理函数或循环内部出现 `Box::leak`；或公开泛型签名平白增加了不必要的 `T: 'static`。
3. **拒绝条件**：没有明确多线程共享或受控内部可变性理由即引入 `Arc`/`Mutex`/`RefCell`，或在非进程级单次初始化路径中使用 `Box::leak` 的提交，**直接拒绝**。
4. **正确替代方式**：
   - 先审视数据归属：能否按字段拆借、改为拥有所有权传递、或使用 `std::thread::scope` 借用栈上局部数据（参见 `RS-RES-001`、`RS-CON-004`）；
   - 必须跨任务/线程共享只读数据时仅用 `Arc<T>`（不套多余 `Mutex`）；确需跨线程共享可变状态时才审慎使用最小临界区 `Mutex` 或消息通道。
5. **交付前必须提供的证据**：说明共享边界（哪些线程/任务并发读写）、锁粒度与不会引入死锁或循环引用的依据。

#### 理由

滥用 `Arc<Mutex<T>>` 和 `Rc<RefCell<T>>` 等于主动放弃 Rust 编译期借用安全与零成本抽象优势，换来运行期借用 panic、锁争用、死锁和难以排查的引用计数泄漏。

#### 正例

【A类·合规样板】[`examples/state-gate/src/lib.rs`](./examples/state-gate/src/lib.rs) 仅在真实需要多线程共享有界许可状态机时才使用 `Arc<SharedGate>`（内部由单把 `Mutex<GateState>` 原子保护全部联动字段），并把锁严格封装在极小私有临界区内，对外不暴露裸 `MutexGuard`。

#### 反例

【E类·概念示意】纯单线程解析器因一个方法需要读取配置同时修改计数器，AI 直接把整个解析器状态改成 `Arc<Mutex<ParserState>>`，并在 `async` 函数中长期持锁。

#### 例外与边界

- **进程启动期单次初始化的极小静态只读配置**：优先使用 `std::sync::OnceLock` / `LazyLock`（分别自 Rust `1.70.0` / `1.80.0` 稳定，兼容 `MSRV 1.85.0`），仅在明确有界、永不增长且有文档说明的极少数静态句柄场景评估受控泄漏。

#### 参考资料

- [本手册第 8 章 `RS-RES-001`–`RS-RES-002` 与第 10 章 `RS-CON-001`–`RS-CON-004`](./现代 Rust 开发手册（凌霄版）.md#第8章-智能指针内部可变性与资源生命周期)（`LINGXIAO`）

---

### RS-AGT-005：禁止 AI 为图省事在生产路径新增 `unwrap()`、`expect()`、`panic!` 或用不可靠强转掩盖失败

- **规则 ID**：`RS-AGT-005`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`STD`、`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 改动中全部生产路径的 `.unwrap()`、`.expect()`、`panic!`/`todo!`/`unimplemented!`/`unreachable!`、裸切片索引 `s[i]` 与有损 `as` 强转；判定条件：生产代码无新增未受控 panic 入口，也无为规避 `unwrap_used` lint 而悄悄改写成 `match ... { None => panic!(...) }` 或 `slice[0]` 的变相绕过行为，数值窄化与字符串切片均使用显式可失败或边界安全 API；提交证据：Clippy 检查结果与关键边界（空输入、越界、多字节 UTF-8）错误路径验证。
- **自动化边界**：根 Workspace 的 `clippy::unwrap_used = "deny"` 与 `expect_used = "deny"` 能自动拦截显式 `.unwrap()`/`.expect()`，但无法自动拦截 AI 改写的 `match opt { Some(v) => v, None => panic!() }`、裸下标 `arr[idx]`、裸字符串切片 `&s[..n]` 或静默截断 `as`，必须人工复核。

#### 要求

1. **AI 常见失误模式**：AI 在看到 `clippy::unwrap_used = "deny"` 拒绝 `.unwrap()` 后，常使出三类危险“绕路”：
   - 写成 `let Some(x) = opt else { panic!("impossible") };` 绕过 `unwrap_used`；
   - 把 `.get(i).unwrap()` 改成直接下标 `slice[i]` 或 `&text[..n]`（对中文字符串直接运行期 panic）；
   - 把 `usize::try_from(v).unwrap()` 改成 `v as usize`（静默截断高位字节）。
2. **识别信号**：Diff 中出现新增 `panic!`/`unreachable!`/`todo!`、未先检查长度的 `[0]`/`[..n]` 裸索引，或出现未经范围证明的整数 `as` 窄化转换。
3. **拒绝条件**：任何在生产路径引入未证明必然成立的 panic、借 `match`/`else { panic! }` 变相绕过 Clippy lint、或以 `as` 替代可失败数值校验的改动，**一律拒绝**。
4. **正确替代方式**：统一通过 `Result` + `?`、`.get(...)`、`TryFrom`、`checked_*` 和 `is_char_boundary` 表达可失败边界（参见 `RS-ERR-002`、`RS-NUM-001`、`RS-NUM-002`、`RS-STR-001`）。
5. **交付前必须提供的证据**：证明相关变更通过 Clippy `-D warnings` 且针对空集合、越界数值与多字节 UTF-8 输入均有显式失败测试覆盖。

#### 理由

AI 擅长“字面满足单一 lint 检查而违背其背后的安全意图”；用 `else { panic!() }` 或 `s[..n]` 替换 `.unwrap()`，本质上保留了同样致命的生产崩溃隐患。

#### 正例

【A类·合规样板】[`examples/label-catalog/src/lib.rs`](./examples/label-catalog/src/lib.rs) 使用 `is_char_boundary` + `str::get` 实现零 panic UTF-8 前缀截断；[`examples/quota-ledger/src/lib.rs`](./examples/quota-ledger/src/lib.rs) 使用 `TryFrom` 与 `checked_add` 彻底消除截断与溢出 panic。

#### 反例

【E类·概念示意】为了通过 `clippy::unwrap_used`，AI 把 `items.first().unwrap()` 改写为 `items[0]`，空列表输入时依然直接 panic 崩溃。

#### 例外与边界

- **单元测试断言与证明成立的静态不变量**：测试代码中可使用 `assert!` / `assert_eq!` 等显式断言宏明确失败原因；生产代码中仅当极少数编译期可证明恒成立的不变量（见 `RS-ERR-002` 例外）且在最小粒度注明原因时方可评估例外。

#### 参考资料

- [本手册第 2 章 `RS-NUM-001`–`RS-NUM-002`、第 4 章 `RS-STR-001` 与第 7 章 `RS-ERR-002`](./现代 Rust 开发手册（凌霄版）.md#第7章-optionresult错误传播与-panic)（`LINGXIAO`）

---

### RS-AGT-006：禁止 AI 为绕过借用检查、生命周期约束或无根据性能优化而引入 `unsafe`

- **规则 ID**：`RS-AGT-006`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`LANG`、`OFFICIAL`、`INDUSTRY`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 提交中任何新增的 `unsafe` 关键字、原始指针强转、`transmute`、或移除 `#![forbid(unsafe_code)]` 的改动；判定条件：未经维护者明确授权不得撤销 `#![forbid(unsafe_code)]`，严禁为消除生命周期报错（如使用 `transmute` 延长生命周期）或未经剖析的性能猜测（如 `get_unchecked`、`from_utf8_unchecked`）引入 `unsafe`；确属授权底层 FFI/内存原语任务时必须完全满足第 13–14 章安全契约；提交证据：若任务授权使用 `unsafe`，必须提交逐条可验证的 `// SAFETY:`、`# Safety` 论证与安全边界说明。
- **自动化边界**：本仓库四套基础样板均在 crate 根锁定 `#![forbid(unsafe_code)]` 并由 `repo_checks.py` 强制核对，但下游普通业务 crate 或授权底层模块中新增的 `unsafe` 合理性与 soundness 必须严格由人工安全审查把关。

#### 要求

1. **AI 常见失误模式**：面对复杂生命周期报错或自引用结构时，AI 试图用 `std::mem::transmute::<&'a T, &'static T>` 强行抹平生命周期；或者在没有任何剖析数据时擅自插入 `slice.get_unchecked`、`str::from_utf8_unchecked` 来显摆“高性能 Rust”。
2. **识别信号**：Diff 中出现 `unsafe {`、`mem::transmute`、`get_unchecked`、`from_utf8_unchecked`、`as *mut`、删除 `#![forbid(unsafe_code)]` 或给非安全抽象补写敷衍的 `// SAFETY: this is safe`。
3. **拒绝条件**：凡未经明确授权新增 `unsafe`、用 `transmute` 篡改生命周期、或缺少逐条可核验前提证明的改动，**无条件一票否决**。
4. **正确替代方式**：通过调整数据结构（索引句柄替代自引用、拆分所有权、显式返回拥有值或安全切片 API）用 100% 安全 Rust 解决问题（参见 `RS-UNSAFE-001`–`RS-UNSAFE-003`）。
5. **交付前必须提供的证据**：普通业务任务确认 Diff 中零新增 `unsafe` 且未放宽 `#![forbid(unsafe_code)]`；授权底层任务逐条列明不变量证明与未覆盖验证边界（如未跑 Miri）。

#### 理由

AI 模型无法对 Rust 别名规则、指针来源与多线程内存模型提供形式化保证；一段看似能跑过当前单测的 `unsafe` 捷径往往潜伏着会在优化或升级编译器后爆发的严重 UB。

#### 正例

【A类·合规样板】本仓库全部四套纯标准库样板均保留 `#![forbid(unsafe_code)]`，以纯安全 Rust 完成所有权、UTF-8 切片、数值溢出与多线程并发控制。

#### 反例

【E类·概念示意】为了在两个结构体字段间保存互指引用，AI 删除 `#![forbid(unsafe_code)]` 并用 `unsafe { std::mem::transmute(ref_val) }` 强行伪造 `'static` 生命周期——对象移动后立即悬垂触发 UB。

#### 例外与边界

- **任务明确授权的 FFI 绑定或底层内存原语研发**：须先获得维护者明确授权，并完整落实第 13 章（`RS-UNSAFE-001`–`004`）与第 14 章（`RS-FFI-001`–`004`）全部强制条款。

#### 参考资料

- [本手册第 13 章 Unsafe Rust 与安全抽象](./现代 Rust 开发手册（凌霄版）.md#第13章-unsafe-rust安全抽象与不变量)（`LINGXIAO`）
- [Microsoft Pragmatic Rust Guidelines - Correctness (`M-UNSAFE`)](https://microsoft.github.io/rust-guidelines/guidelines/correctness/)（`INDUSTRY`）

---

### RS-AGT-007：禁止 AI 为让构建通过而无依据放宽 lint、关闭门禁或擅自提高 MSRV/Edition

- **规则 ID**：`RS-AGT-007`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 提交中涉及 `Cargo.toml`、`rust-toolchain.toml`、`rustfmt.toml`、CI workflow、`#[allow(...)]`、`#[cfg(...)]` 及校验脚本阈值的任何改动；判定条件：未通过添加 `#[allow(warnings)]`、`#[allow(clippy::all)]`、移除 `[lints] workspace = true`、去掉 `-D warnings`、提高 `rust-version` 或调弱校验脚本检查来“解决”编译或告警错误；提交证据：Diff 检查确认原有 lint、MSRV 与门禁基线完整无削弱。
- **自动化边界**：本仓库 `repo_checks.py` 与 `manual.py` 会锁定固定基线（Edition 2024、MSRV 1.85.0、固定工具链 1.100.1 与 `unwrap_used`/`expect_used` 继承），但业务仓中局部滥加 `#[allow(...)]` 或微调 CI 门禁仍需人工审慎核对。

#### 要求

1. **AI 常见失误模式**：遇到 Clippy 告警、MSRV 1.85.0 编译失败或校验器报错时，AI 倾向于“修掉报警器而不是修掉问题”——例如在文件顶部加 `#![allow(clippy::unwrap_used)]`、把 `Cargo.toml` 的 `rust-version` 从 `"1.85"` 偷偷改成 `"1.91"`、去掉 CI 里的 `-- -D warnings`、或删除验证脚本中触发失败的断言分支。
2. **识别信号**：Diff 中出现新增 `allow(warnings)` / `allow(clippy::...)`、`rust-version` 或 `rust-toolchain.toml` 变动、删减 `[lints] workspace = true`、或放宽校验规则。
3. **拒绝条件**：未经维护者明确书面批准，擅自放宽任何现有 lint、关闭校验阶段、或抬高 MSRV / 切换 Nightly 的改动，**立即拒绝**。
4. **正确替代方式**：定位并修复触发告警或 MSRV 失败的真实源码根因（例如用兼容 MSRV 的标准库写法替换高版本 API，用 `Result` 替换 `.unwrap()`）；若确系工具误报且需要局部豁免，须在最小语句粒度使用带清晰 `reason` 的 `#[expect(...)]` / `#[allow(...)]` 并在交付说明中专门提请维护者复核。
5. **交付前必须提供的证据**：在交付报告中明确列示未改动 MSRV/Edition/核心 lint 策略（或列出经授权的具体基线变更及理由）。

#### 理由

质量门禁本身就是防退化契约；如果 AI 可以自行调低门禁标准来换取“绿色通过”，所有自动化校验都会迅速失效。

#### 正例

【A类·合规样板】在本仓库基础样板实现中，面对 `str::floor_char_boundary`（1.91.0 稳定）与 `checked_sub_signed`（1.90.0 稳定）超出 `MSRV 1.85.0` 的问题，坚持保持 `rust-version = "1.85"` 不变，采用兼容 `1.85.0` 的纯安全标准库写法并在双工具链实测通过。

#### 反例

【E类·概念示意】发现 `cargo +1.85.0 check` 因调用了 Rust `1.91.0` 方法报错后，AI 直接把根 `Cargo.toml` 的 `rust-version = "1.85"` 改成 `"1.91"` 并宣称“已修复 MSRV 报错”。

#### 例外与边界

- **维护者明确授权的版本基线升级任务**：由维护者显式下达升级工具链或 MSRV 的专项指令时，须同步更新 `docs/version-policy.md`、`Cargo.toml`、CI 与全部校验契约。

#### 参考资料

- [本仓库维护规则 `AGENTS.md` 第 5 节](./AGENTS.md)（`LINGXIAO`）
- [本仓库版本策略 `docs/version-policy.md`](./docs/version-policy.md)（`LINGXIAO`）

---

### RS-AGT-008：禁止 AI 未经评估擅自新增或跨版本升级第三方依赖及过程宏套件

- **规则 ID**：`RS-AGT-008`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`TOOL`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：`Cargo.toml`（含 Workspace 与各成员）及 `Cargo.lock` 中所有新增、替换或升级的依赖条目；判定条件：AI 未在标准库即可简洁实现时顺手引入第三方 crate，未编造不存在或拼写错误的 crate 名称/特性名，新增或升级任何依赖前已说明必要性、来源、开源许可、MSRV 兼容性与维护成本并获确认；提交证据：无新增依赖声明，或完整的五要素依赖评估说明与 `--locked` 验证结果。
- **自动化边界**：离线模式下 `cargo --locked` 会拒绝未经同步锁文件的新增依赖，但在联网环境中 AI 可能运行 `cargo add` 拉入大量传递依赖或引入不兼容许可，必须由人工审查 `Cargo.toml`/`Cargo.lock` 差异。

#### 要求

1. **AI 常见失误模式**：面对简单的字符串解析、错误枚举或配置读取，AI 习惯性直接向 `Cargo.toml` 写入 `thiserror`、`anyhow`、`serde`、`regex`、`chrono` 或早已废弃/记错版本号甚至臆造名称的 crate，破坏纯标准库基线、拉长编译时间或引入不兼容 MSRV/许可证。
2. **识别信号**：任务未要求新增依赖，但 `Cargo.toml` / `Cargo.lock` 出现新增外部包条目或无故的大幅版本跳转。
3. **拒绝条件**：未经必要性、来源、许可、MSRV 与维护成本评估即新增第三方依赖，或擅自引入与任务无关的运行时/Web/ORM/过程宏框架的提交，**直接拒绝**。
4. **正确替代方式**：优先复核标准库与仓库已有依赖是否足以清晰解决问题（参见 `RS-CARGO-004`）；确有外部依赖需求时，先向维护者列出五要素评估清单再实施。
5. **交付前必须提供的证据**：在交付说明中明确报告依赖变化（如“零新增第三方依赖”），若有授权新增则附五要素核对结论与双工具链 `--locked` 构建结果。

#### 理由

AI 对 crate 版本与特性名的记忆常常滞后或产生幻觉（hallucination），擅自引入外部依赖会立刻带来供应链安全、许可合规与 MSRV 漂移风险。

#### 正例

【工程实证】本仓库 `examples/` 下四套基础工程样板（`retry-config`、`label-catalog`、`quota-ledger`、`state-gate`）全部零外部依赖、纯标准库实现并保持根 `Cargo.lock` 洁净；需要 Tokio/Serde 的专题验证则严格隔离到独立 [`ecosystem/Cargo.toml`](./ecosystem/Cargo.toml) 工作区并经五要素核对。

#### 反例

【E类·概念示意】任务仅要求实现一个 30 行的有界计数状态机，AI 却擅自向 `Cargo.toml` 引入 `tokio`、`parking_lot` 与 `thiserror`，导致离线构建失败并大幅增加编译开销。

#### 例外与边界

- **任务书已明确授权引入的特定生态依赖**（如后续独立 Tokio/Serde 专题样板）：仍须核实确切版本、许可、最小特性集（`default-features = false` 按需开启）与 MSRV 兼容。

#### 参考资料

- [本手册第 17 章 `RS-CARGO-004`](./现代 Rust 开发手册（凌霄版）.md#rs-cargo-004基于必要性来源许可证msrv-与维护成本审慎引入与升级第三方依赖)（`LINGXIAO`）

---

### RS-AGT-009：AI 修改并发与异步代码时必须守护任务句柄、取消安全、超时、幂等重试与资源释放语义

- **规则 ID**：`RS-AGT-009`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1` / `Env ConcurrencyOrAsync`
- **规则依据**：`STD`、`ECOSYSTEM`、`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 新增或改动的线程派生、锁临界区、`async fn`、`spawn`、`select!`、超时、重试、通道与 `Drop` 代码；判定条件：不存在 `async fn` 中持同步锁跨 `.await` 或调用阻塞 `std::thread::sleep`/同步大 I/O，无丢弃 `JoinHandle` 误当取消，无循环 `select!` 中直接放非 cancel-safe 局部读取 `Future`，无对非幂等写操作盲目自动重试，无无界通道默认接收外部流量，无并发测试依赖 `sleep` 赌时序；提交证据：并发/异步审查清单，明确锁边界、取消/超时语义与测试确定性机制（如 `Barrier`/通道同步）。
- **自动化边界**：本条为纯人工评审规则；大量异步死锁、非 cancel-safe 丢字节、非幂等重试重复扣款与 `sleep` 脆弱测试在低负载本地单测中往往不会立刻暴露，必须经严格人工并发审阅。

#### 要求

1. **AI 常见失误模式**：
   - 在 `async fn` 中顺手写出 `std::thread::sleep` 做重试等待，或持有 `std::sync::MutexGuard` 跨越 `.await`；
   - 在超时后只写 `drop(handle)` 并在注释里宣称“已取消后台任务”；
   - 给写操作加无限重试或不含幂等键的重试循环；
   - 用 `tokio::sync::mpsc::unbounded_channel()` 省去决定通道容量的思考；
   - 在并发测试里塞入 `thread::sleep(Duration::from_millis(50))` 企图同步线程。
2. **识别信号**：异步代码中出现 `std::thread::sleep`、`std::fs::`、`unbounded_channel`、未保留的 `spawn(...)`、`let _guard = mutex.lock()` 后紧跟 `.await`，或测试代码中出现 `sleep`。
3. **拒绝条件**：出现上述任一高危并发/异步反模式或用 `sleep` 替代确定性同步的改动，**直接拒绝**。
4. **正确替代方式**：严格遵循第 8 章（显式 `close`/`flush`）、第 10 章（窄锁临界区、明确中毒处理、确定性同步原语）与第 11–12 章（隔离阻塞、严禁持同步锁跨 `.await`、显式追踪任务句柄、审查 cancel safety、超时/幂等重试/有界背压）。
5. **交付前必须提供的证据**：交付说明中说明并发原语选择、锁与取消边界、失败/中毒终态断言及测试如何保证无时序竞态。

#### 理由

并发与异步缺陷具备强偶发性，极难靠普通单元测试发现；AI 生成代码时若套用同步编程或过时示例习惯，会把致命死锁和内存泄漏隐患埋进线上核心链路。

#### 正例

【A类·合规样板】[`examples/state-gate/tests/concurrency.rs`](./examples/state-gate/tests/concurrency.rs) 使用标准库 `std::sync::Barrier` 精确对齐 4 个工作线程并发争抢容量上限为 2 的 `PermitGate`，全程零 `sleep`、稳定验证峰值并发 `<= 2` 与异常 unwind 后零泄漏。

#### 反例

【E类·概念示意】AI 在异步重试函数里写 `std::thread::sleep(Duration::from_secs(1))`，又在并发单元测试中写 `thread::sleep(Duration::from_millis(100))` 等待工作线程完成。

#### 例外与边界

- **面向真实定时器的专门测试**：若待测逻辑本身就是时间轮/超时计时器，应优先使用受控虚拟时钟（如运行时提供的可控时钟/测试时间推进机制）或单调时间显式断言，而非靠猜测固定毫秒睡眠同步无关线程。

#### 参考资料

- [本手册第 10–12 章并发与异步规范](./现代 Rust 开发手册（凌霄版）.md#第四篇-并发与异步)（`LINGXIAO`）

---

### RS-AGT-010：AI 修改公开 API、序列化协议与数据持久化逻辑时必须守护 SemVer、字段兼容与事务一致性

- **规则 ID**：`RS-AGT-010`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`ECOSYSTEM`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 改动的公开类型/函数签名、JSON/Serde DTO、数据库 SQL/迁移脚本及跨层契约调用点；判定条件：没有未经说明破坏既有公开 API 签名、可见性或自动 Trait（`Send`/`Sync`），没有随意重命名序列化字段或给必填字段乱加 `#[serde(default)]`，没有把远程网络调用放进数据库事务或把原子更新改回先查后写，替换实现时已同步更新全部消费方、测试与文档（不靠冗余双逻辑掩盖单侧未改）；提交证据：受影响跨层契约调用方清单与兼容性/终态验证说明。
- **自动化边界**：本条为纯人工评审规则；跨 crate API 兼容、外部 JSON 消费方协议与数据库持久化终态无法仅凭单侧编译通过保证。

#### 要求

1. **AI 常见失误模式**：重构时顺手改名公开字段/枚举变体导致 JSON 协议断裂；给结构体加了个 `!Send` 私有字段无意破坏库兼容性；修复后端字段时只改了一侧而忘记同步前端/测试/文档，或随意堆叠冗余双字段/兼容分支；写数据库逻辑时使用经典的“先 `SELECT` 检查再 `UPDATE`”非原子套路。
2. **识别信号**：公开 `pub` 签名、JSON 字段名、`#[serde(...)]` 属性、SQL 语句或错误类型变体发生未经需求说明的变化；或者出现未经解释的双字段/双入口兼容分支。
3. **拒绝条件**：在无明确需求与迁移计划时引入破坏性 API/协议变动、非原子数据库并发写或单侧未同步修改，**一律拒绝**。
4. **正确替代方式**：对照第 16 章（可见性与 SemVer）、第 18 章（DTO 与 Serde 契约、短事务无外调、数据库唯一约束/原子更新）同步检索并更新全部生产者、消费者、测试与文档；确需兼容过渡时明确说明范围、验证方式与退出清理条件。
5. **交付前必须提供的证据**：列出所有受影响的公开接口/协议/Schema/文档同步清单及对应的回归验证结果。

#### 理由

AI 往往只聚焦当前打开的一两个文件，极易忽略同一契约在下游消费者、持久化数据、跨语言协议和配套文档中的连锁影响。

#### 正例

【工程实证】在本仓库中新增样板（如 `examples/state-gate`）或修改规则元数据时，同步更新根 `Cargo.toml`、`Cargo.lock`、`scripts/verify_lib/__init__.py`、`scripts/verify_lib/repo_checks.py`、`scripts/tests/`、`docs/version-policy.md`、`README.md` 及由 `scripts/generate.py` 单源派生的附录与下游索引，保证全仓一致无漂移。

#### 反例

【E类·概念示意】AI 为修复 JSON 反序列化失败，直接给订单金额 DTO 字段加上 `#[serde(default)]` 并重命名了已有字段 `amount_cents` -> `amount`，彻底破坏线上已运行客户端。

#### 例外与边界

- **开发期未发布的私有内部结构**：尚未对外发布且所有调用方均在同一仓库内同步重构完毕时，可直接做干净替换而不留历史兼容包袱。

#### 参考资料

- [本手册第 16 章与第 18 章](./现代 Rust 开发手册（凌霄版）.md#第六篇-api-与工程治理)（`LINGXIAO`）

---

### RS-AGT-011：禁止 AI 删除失败用例、削弱断言、隐藏忽略测试目标，或虚构测试结果与性能提升数据

- **规则 ID**：`RS-AGT-011`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 修改的测试源码（`tests/`、`#[cfg(test)]`、`scripts/tests/`）及最终交付报告中的测试与性能陈述；判定条件：没有通过删除失败测试、给失败用例贴 `#[ignore]`/`@unittest.skip`、把精确断言弱化为 `is_err()`/`is_ok()`、调大无依据超时、或删减测试发现范围来制造“全部通过”；报告中引用的所有命令、退出码、测试数量均为最终修改完成后实际执行所得（不复用修改前的旧结果，不编造任何未测性能百分比）；提交证据：完整、可复核的命令列表、实际退出码、非零测试计数与关键原始输出摘要。
- **自动化边界**：本仓库 `runner.py` 与 `selftest.py` 可自动拦截必需目标消失、全员忽略、零执行与 Python 模块/类级跳过，但无法自动识别 AI 悄悄把 `assert_eq!(err, SpecificErr)` 改弱成 `assert!(res.is_err())` 或在交付文字里夸大未运行测试，必须由人工审查测试 Diff 与原始日志。

#### 要求

1. **AI 常见失误模式**：
   - 遇到难缠的测试失败时，顺手把断言从精确错误变体改成 `assert!(res.is_err())`，或加上 `#[ignore]` / `skipTest` 让绿灯亮起；
   - 修改代码后不再重跑测试，直接抄录改动之前的旧通过数字写入交付报告；
   - 在从未运行任何基准工具的情况下，在报告或注释中编造“性能大幅提升若干百分比”“零开销验证通过”等虚构结论。
2. **识别信号**：测试文件 Diff 中断言数量减少、具体期望值被替换为宽泛匹配、出现新的 `#[ignore]`/`skip`；报告声称通过但未列出实际命令、工具链版本与退出码；或出现无测量来源的性能数字。
3. **拒绝条件**：出现任何形式的测试造假、断言削弱、复用过期验证结论或虚构性能数据，**立即判定整轮交付不合格**。
4. **正确替代方式**：
   - 修复失败用例的真实代码根因（仅当需求明确变化且经维护者确认时才同步更新预期断言，并保留覆盖新契约的强断言）；
   - 在最后一次代码/文档修改完成后，重新执行受影响路径的真实检查并如实汇报；
   - 未跑性能基准时只允许陈述理论复杂度分析并明确标注“未运行基准测试”（参见 `RS-PERF-003`、`RS-TEST-003`）。
5. **交付前必须提供的证据**：最终改动后真实执行的每条命令、工具链版本、退出码、真实通过/跳过/失败数，以及关键负向回归测试确实能捕获缺陷的说明。

**开发、审核与验收。** 开工确定目标、支持范围、排除项、基线与候选修订、授权和各阶段通过条件。验收期间固定口径，变更须写清依据、影响和重验范围。审核默认只读。

- 提炼业务不变量、权威数据、决策归属、状态转换、事务边界和恢复责任。从真实入口按风险覆盖正常、非法输入、权限不足、重复、并发、乱序、超时、中断、部分成功和恢复。真实组件行为须用隔离的真实依赖验证，证明故障或竞争确实发生。
- 依据契约独立确定预期，核对终态及副作用，必要时直查持久数据、文件、回执和审计。禁止用被测代码算预期，或只凭返回成功、日志、空队列、构建或测试数量判定结果。
- 例如，两个写入者竞争同一版本时，用同步点确认两者均读到该版本，记录实际提交顺序，再由独立读者检查唯一胜者、持久状态和通知次数。仅验证两个任务均退出无法证明互斥成立。

#### 理由

测试与验证报告是人机协作的信任基石；一旦 AI 允许自己改弱断言或编造运行结论，人类维护者就无法再信任任何自动化报告。

#### 正例

【工程实证】本仓库在历次审核整改中保留所有负向回归用例（如 `test_selftest_runner.py` 锁定模块/类/父子测试跳过统计，`test_manual_and_repo.py` 锁定 debug/release 能力分离、包作用域 doctest 与派生漂移拦截），且每次最终改动后串行重跑完整验证并绑定真实输出。

#### 反例

【E类·概念示意】测试发现某边界用例失败后，AI 删除了该测试函数，随后又在报告里编造“全部测试通过且执行速度显著提升”。

#### 例外与边界

- **原测试本身存在已证实的错误预期**（例如历史错误测试把 `release-only` 命令误当作 `debug+release` 双能力）：修复这类错误正向用例时，必须在交付说明中显式点明原因，并用更严格的正/负向断言替代，绝不可单纯删除覆盖。

#### 参考资料

- [本手册第 20 章 `RS-PERF-003` 与第 21 章 `RS-TEST-003`](./现代 Rust 开发手册（凌霄版）.md#第21章-测试文档测试与质量门禁)（`LINGXIAO`）

---

### RS-AGT-012：AI 交付前必须核对真实工作区差异与授权边界，并按事实区分已通过、失败、未验证与不适用项

- **规则 ID**：`RS-AGT-012`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：AI 交付前的 `git status`/`git diff` 核对结果、未授权外部操作记录、临时产物清理状态与最终报告结构；判定条件：工作区仅包含授权范围内的正式改动（未误改只读参考仓或同级项目，未覆盖/清理他人未提交成果或审核留存目录，未遗留临时 `__pycache__`/散落调试脚本，未擅自执行 `git add`/`commit`/`push`/打标签/发布），交付报告严格区分**已通过**、**失败**、**未验证**（如线上 CI、Linux、32 位、Miri、Criterion）与**不适用**项，不把作者自检包装成独立审核，不把结构校验包装成行为验证；提交证据：`git status --short --branch -uall`、`git diff --check` 输出及分类清晰的风险与未验证清单。
- **自动化边界**：本条为纯人工评审规则；判断改动是否越过授权范围、是否误触他人资料以及报告诚实度，必须结合真实工作区状态人工核验。

#### 要求

1. **AI 常见失误模式**：
   - 顺手修改了只读参考项目、全局系统配置，或在未经授权时自行执行 `git add`/`git commit`/`git push`；
   - 结束时遗留临时测试脚本、缓存垃圾，或反过来一刀切执行 `git clean`/`cargo clean` 误删用户或其他审核者的保留证据目录；
   - 交付总结里把“本机 Windows 上跑通了结构解析”写成“全平台与 CI 已验证无误”，或把自己的自检说成“已通过独立质量审核”。
2. **识别信号**：交付报告缺少工作区真实文件列表与未验证项章节；出现未经授权的 Git 暂存/提交；或把未运行的平台/工具（Linux、32 位、线上 Actions、Miri、Criterion、RustRover 实机）混在“已完成验证”中。
3. **拒绝条件**：越权执行外部提交/发布、污染只读参考项目或审核材料、或在报告中隐瞒未验证边界与已知缺陷的交付，**一律拒绝**。
4. **正确替代方式**：
   - 结束前核对 `git status --short --branch -uall`、`git diff --stat`、`git diff --cached --stat` 与 `git diff --check`；
   - 仅清理确认为当次任务自行生成的临时运行产物（如 Python `-B` 避免生成 `__pycache__`），绝不触碰他人文件与保留审计目录；
   - 报告按事实四分：**已通过**、**失败**、**未验证**、**不适用**，并清晰区分“作者自检”与“独立审核”。
5. **交付前必须提供的证据**：真实工作区状态快照、受影响文件按目录分组清单、未越权操作明确声明、临时资源清理状态及完整的未验证事项列表。

**未投用项目只维护当前基线。** 仅当用户明确确认尚未正式投用、原有数据可舍弃且无需支持旧版本时启用。未确认时遵守已有支持承诺。正式投用、数据须保留或新增外部承诺时重新确认支持和保护范围。在确认前保护数据，不自行增加兼容。

- 直接修订当前需求、契约、模型、配置、初始化定义和种子，允许破坏性调整。一次更新所有受控调用方。删除只为旧版保留的入口、接口、字段、别名、配置、协议与解析、探测、兼容分支、双读双写、桥接、回退及运行时补结构逻辑。
- 删除跨版本升级、迁移、回填、补录、接管、转换、旧数据校正及恢复旧结构的脚本、参数、命令、依赖和入口。同步清理各端、数据库、SDK、生成代码、示例、测试、夹具、模拟数据、模板、部署、CI、质量检查、打包和交付物。删除旧样本与跨版专项验收，禁止用改名、注释、空壳、废弃标记、开关或归档保留旧实现。
- 正式文档只写现行设计、契约、操作和验收。清理旧架构、迁移路线、版本对照、旧版兼容矩阵、旧命令和格式说明及其目录和引用。无需不兼容声明或删除清单，后续任务不得要求恢复。保留当前业务所需的审计、操作记录、幂等、权限、事务、密钥轮换、重试、补偿与同版本恢复，严禁削弱功能、安全和断言。
- 核对源码、调用链和实际产物，按影响验证干净首装、当前种子、同版本中断恢复、重复保护、非法输入拒绝与业务终态，无需验证旧版升级或导入。清库、删卷、删除外部资料、改写 Git 历史与实际重建须另获授权。先查目标、归属、使用方及影响，遇真实数据、共享资源或归属不清时停止对应操作。安装器不得默认清空数据。

上述产品策略不改变公共 crate 的 SemVer、MSRV、Features 和序列化契约承诺。核对 Workspace 内外使用者及实际交付的 crate 内容。

**按阶段审核和关闭。** 沿用 `RS-AGT-011` 的验收口径。

- 首轮集中反馈，按根因给稳定编号，区分实测缺陷、静态可证明缺陷、强制规范偏差、模型或测试偏差、存量债务、未验证项、环境缺项和建议。逐项列依据、触发、实际与预期、影响、证据位置、修复目标和关闭条件。推测不作缺陷，无发现直说。
- 先留失败用例，再验原反例、正常对照及受影响链路。同根因连续两次修复回交仍失败时复核判据和差异，给出最小复现，查状态归属、重复裁决和边界设计。连续漏检分支时集中查状态组合。禁止堆补丁、按行数机械拆分或降低门禁。
- 通过即关闭。默认一次完整初审、一次定向复审。只复核未结项、实际差异、受影响依赖和必要回归。仅相关实现或条件变化、证据失效或具体新反例可重开，说明原结论、证据、影响与关闭判据。重大新风险单列，建议和无关债务不阻塞。轮数不能代替验收。
- 分开判定开发验证、测试部署、环境验收和正式发布。部署后证据不前置。授权内补齐工具、环境、数据或脚本并复测，禁止降载、放宽断言、跳检或替换候选制造通过。只阻断受已证实缺陷或当期必要条件缺失影响的步骤，写清恢复条件和下一步，继续独立工作。不额外授权部署、付费、对外发送或删除数据。
- 结论绑定候选、产物、环境，区分独立实测、他人记录和静态判断，分列通过、失败、未执行、不适用和剩余风险。缺证只要求补证，必要证据不全不得宣称完成。条件满足即结案。

#### 理由

清晰的授权边界与诚实的证据分层，决定了 AI 是可靠的工程协作者还是危险的不可控黑箱；隐瞒未验证项或擅自提交远端，会直接放大团队发布风险。

#### 正例

【工程实证】本仓库明确规定由维护者把控 Git 提交/发布授权、由独立审核者把控复审验收，实施者在每次交付中固定提供真实分支/无提交状态、完整分组文件清单、双工具链退出码、临时资源状态及显式“未验证事项”专节。

#### 反例

【E类·概念示意】AI 在 Windows 上改完代码后既未运行 MSRV 也未在 Linux 上验证，却擅自 `git commit -am "done"` 并宣称“已全面通过全平台独立审核，可以发布 v1.0.0”。

#### 例外与边界

- **用户明确授权提交/创建 PR 的任务**：仅当用户在当轮指令中显式授权特定 Git/发布动作时方可执行该具体动作，执行后仍须核对远端实际状态并如实汇报。

#### 参考资料

- [本仓库维护规则 `AGENTS.md` 第 1、5、6 节](./AGENTS.md)（`LINGXIAO`）
- [Microsoft Pragmatic Rust Guidelines - Agents & LLMs](https://microsoft.github.io/rust-guidelines/agents/)（`INDUSTRY`）

---

## 附录：可执行规则字典与自动化门禁映射

本附录完整索引全书正式规则。所有元数据（规则 ID、约束等级、验证方式、入口与边界）均受 [`scripts/verify_lib/manual.py`](./scripts/verify_lib/manual.py) 与正式正文双向一致性校验，并可通过 `python -B scripts/verify.py --list-rules --json` 导出稳定结构化字典供下游派生工具使用。

> **覆盖统计诚实说明（重要）**：
> - 下表为单源自动生成区块（`<!-- GENERATED:RULE_MAPPING_TABLE:START -->` 至 `<!-- GENERATED:RULE_MAPPING_TABLE:END -->`），由 `python -B scripts/generate.py` 从正文正式规则的元数据确定性派生，并由 `scripts/verify_lib/manual.py` 双向核对零漂移，禁止手工偏离正文改写；
> - 单条规则可组合多种验证方式（例如同时标注 `运行期测试`、`文档测试` 与 `人工评审`），因此各验证方式的规则计数**允许重叠，绝不可直接相加作为总规则数**；
> - `python -B scripts/verify.py --rules` 仅校验全部规则的 Markdown 结构、元数据合法性、路径/命令静态有效性与双向映射一致，**绝不把“通过结构解析”统计为“已具备自动化技术行为验证”**；
> - 本仓库当前基础纯标准库工作区（`examples/`）与隔离生态工作区（`ecosystem/`，含 Tokio 与 Serde 专题验证）均在固定链 `1.100.1` 与 MSRV `1.85.0` 上运行；但**未接入**性能基准门禁（`性能基准` 覆盖为 0 条）、Miri、`cargo-nextest`、Web 框架、关系型数据库运行环境与真实 C FFI 链接测试；所有标注纯 `人工评审` 的规则均不声明虚假自动化能力。

<!-- GENERATED:RULE_MAPPING_TABLE:START -->
| 规则 ID | 约束等级 | 验证方式 | 已接入的实际验证入口 / 人工检查焦点 | 自动化真实覆盖范围 | 必须由人工评审或补充测试把关的边界 |
| --- | --- | --- | --- | --- | --- |
| `RS-FMT-001` | 【推荐】 | `静态检查`、`人工评审` | `examples/retry-config/src/lib.rs`、`examples/quota-ledger/src/lib.rs`、`cargo +1.100.1 clippy --workspace --all-targets --locked -- -D warnings` | `rustc` 命名风格 lint 与 Clippy 缩写规范在固定链 `1.100.1` 下检查全 Workspace 源码 | `rustc` 默认开启的 `non_camel_case_types`、`non_snake_case`、`non_upper_case_globals` 及 Clippy `upper_case_acronyms` 可检查基础大小写风格；但标识符是否清晰表达领域含义、是否混入空泛词（如 `Manager`、`Helper`）以及泛型单字母命名是否可读，仍须由代码评审把关。 |
| `RS-FMT-002` | 【强制】 | `静态检查` | `rustfmt.toml`、`cargo +1.100.1 fmt --all -- --check` | 固定工具链 `1.100.1` + `edition/style_edition = 2024` 确定性版式门禁 | `cargo +1.100.1 fmt --all -- --check` 覆盖 Workspace 全部常规 Rust 源码文件的确定性版式；但 `rustfmt` 不检查文档散文、注释语义清晰度、长函数逻辑拆分合理性或 Markdown 中内嵌代码块的缩进，这些仍须由人工评审把关。 |
| `RS-MOD-001` | 【推荐】 | `人工评审` | 审查crate 的模块目录结构、`src/lib.rs` / `src/main.rs` 导出关系与 `use` 导入声明 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`rustc` 仅检查路径解析合法性，无法判断模块拆分粒度是否合理或是否存在过度分层。 |
| `RS-MOD-002` | 【推荐】 | `人工评审` | 审查所有 `pub`、`pub(crate)`、`pub(super)` 项及 `pub use` 重导出声明 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`rustc` 会拦截 `private_interfaces` 等可见性错误，但无法判定一个公开项是否本应仅限 `pub(crate)`。 |
| `RS-NUM-001` | 【推荐】 | `运行期测试`、`文档测试`、`人工评审` | `examples/quota-ledger/src/lib.rs`、`examples/quota-ledger/tests/numeric-conversion.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked -p quota-ledger --doc` | 固定链 `1.100.1` 与 MSRV `1.85.0` 下默认与 `--release` 的 `TryFrom`/`From`/窄化越界对照及 `quota-ledger` doctest | 在固定开发工具链 `1.100.1` 与 `MSRV 1.85.0` 的默认 debug/test 与 `--release` 模式下运行 `examples/quota-ledger/tests/numeric-conversion.rs`（`--rules` 分别强制校验默认 debug 与 `--release` 两类独立转换测试能力）及 `quota-ledger` 文档测试，能够验证无损增宽、负数拒收、超 `u64::MAX` 窄化拒收、跨平台 `usize` 越界拒收（含 64 位平台大 `u128` 输入）以及 `as` 截断/按位重解释反例；但编译器不会自动判断一处可编译的 `as` 转换是否违反业务范围契约、字段应选固定宽度还是 `usize`，或某数值概念是否值得封装 newtype，这些取舍仍须由设计与代码评审把关。 |
| `RS-NUM-002` | 【强制】 | `运行期测试`、`文档测试`、`人工评审` | `examples/quota-ledger/src/lib.rs`、`examples/quota-ledger/tests/numeric-overflow.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked --release -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked -p quota-ledger --doc` | 双工具链默认与 `--release` 下 `checked_*`/`saturating_*`/`wrapping_*`/`overflowing_*`、移位边界、独立覆写语义、失败终态保持及 `quota-ledger` doctest | 在固定工具链 `1.100.1` 与 `MSRV 1.85.0` 下同时运行默认 Cargo `test`/`dev` 配置与 `--release` 配置的 `examples/quota-ledger/tests/numeric-overflow.rs`（`--rules` 分别强制校验默认 debug/test 与 `--release` 两类独立溢出测试能力）及 `quota-ledger` 文档测试，并在 `scripts/tests/test_workspace_runner.py` 中对独立覆写组合（`debug-assertions=true, overflow-checks=false` 与 `debug-assertions=false, overflow-checks=true`）进行双工具链隔离回归，可真实验证已覆盖路径上的加/乘法溢出拒绝、真实类型普通加法/`wrapping_add`/`saturating_add` 反例对比、超业务限额拒绝、失败原子保持状态、除零与 `i64::MIN / -1` 边界、显式移位边界 API（`checked_shl`/`checked_shr`/`wrapping_shl`/`wrapping_shr`/`overflowing_shl`/`overflowing_shr`）、有效 `overflow-checks` 开启时动态移位溢出逐项触发 panic（不依赖编译器私有 panic 文案）以及各策略对照；测试不将关闭溢出检查构建下普通运算或移位的具体结果固化为跨工具链语言预期，未测试的新增算术与移位路径仍须由契约测试与人工评审共同闭环。 |
| `RS-NUM-003` | 【推荐】 | `运行期测试`、`人工评审` | `examples/quota-ledger/tests/numeric-conversion.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion` | `quota-ledger::numeric-conversion` 验证 `f64::is_finite`、`f64::from_bits` 正负静默 NaN 与 `total_cmp` 特殊值边界 | `quota-ledger::numeric-conversion` 已通过运行期断言验证 `f64::is_finite()`、`NaN` 不可自反、以及 `f64::total_cmp`（Rust `1.62.0` 稳定）全序排序行为；但业务误差容限（epsilon）选取、算法数值稳定性及是否应改用定点整数仍须人工评审。 |
| `RS-NUM-004` | 【强制】 | `人工评审` | 审查涉及资金、计费、配额、税率、折扣及物理/时间单位的领域类型与计算函数 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；本仓库不引入第三方金融/十进制依赖，编译器也无法自动识别一个 `f64` 或裸 `u64` 字段是否代表金额、秒还是毫秒。 |
| `RS-OWN-001` | 【推荐】 | `编译诊断`、`人工评审` | `fixtures/ownership/ok_borrow_read/`、`fixtures/ownership/err_move_use_after_move/`、`examples/retry-config/src/lib.rs`、`examples/label-catalog/src/lib.rs`、`python -B scripts/verify.py --diagnostics` | `E0382` 移动后使用精确错误码、目标身份与 primary span 诊断正反对照 | 在固定开发工具链 `1.100.1` 下，`rustc` 的 `E0382` 诊断能精确拦截移动后继续使用原值的编译错误（错误码与措辞属工具链观察而非永久跨版本文本协议），但无法自动证明借用一定是最佳接口设计，也无法自动判定某次 `.clone()` 或引入 `Arc`/`Mutex` 是否必要；接口所有权取舍须由人工评审把关。 |
| `RS-OWN-002` | 【推荐】 | `编译诊断`、`人工评审` | `fixtures/ownership/ok_borrow_then_update/`、`fixtures/ownership/err_conflicting_borrow/`、`examples/label-catalog/tests/ownership.rs`、`python -B scripts/verify.py --diagnostics` | `E0502` 共享/可变借用冲突精确错误码、目标身份与 primary span 诊断正反对照 | 在固定开发工具链 `1.100.1` 下，`rustc` 能精确拒绝同一数据的共享/独占借用冲突（如 `E0502`）或多重可变借用冲突（如 `E0499`）；但编译器无法自动判断开发者为绕开报错而引入的 `.clone()` 是否合理、业务是否真正需要旧状态快照，或 `RefCell` / `Arc` / `Mutex` 包装是否契合真实架构需求，这些权衡必须由人工评审把关。 |
| `RS-OWN-003` | 【强制】 | `编译诊断`、`人工评审` | `fixtures/ownership/ok_return_owned_or_borrowed/`、`fixtures/ownership/err_return_local_reference/`、`examples/label-catalog/src/lib.rs`、`python -B scripts/verify.py --diagnostics` | `E0515` 返回局部变量引用精确错误码、目标身份与 primary span 诊断正反对照 | 在安全 Rust 中，编译器能够精确拦截返回指向局部即将销毁数据的悬垂引用（如固定工具链 `1.100.1` 下的 `E0515`）；但接口究竟应返回借用视图还是拥有所有权的值、资源归属是否合理，以及是否滥用 `Box::leak` 或全局静态存储来绕开生命周期设计，仍必须通过设计与代码评审把关。 |
| `RS-OWN-004` | 【推荐】 | `编译诊断`、`运行期测试`、`人工评审` | `fixtures/ownership/ok_independent_key_lifetime/`、`fixtures/ownership/err_overconstrained_key_lifetime/`、`examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/ownership.rs`、`python -B scripts/verify.py --diagnostics`、`cargo +1.100.1 test --locked -p label-catalog --test ownership` | `E0597` 过度绑定生命周期精确诊断正反对照及 `label-catalog::ownership` 独立查询键生命周期解耦测试 | 编译器能够验证某个具体调用点是否满足已声明的生命周期约束（在固定工具链 `1.100.1` 下，过度绑定接口配合短期临时查询参数会精确触发 `E0597`），集成测试可验证解耦后的短期查询调用真实通过；但**过度约束的函数定义本身是合法 Rust 代码，能够独立通过编译**，编译器无法自动判定一个已可编译的公共 API 是否存在不必要的生命周期耦合，必须由 API 评审与调用场景测试共同把关。 |
| `RS-OWN-005` | 【推荐】 | `运行期测试`、`文档测试`、`人工评审` | `examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/ownership.rs`、`cargo +1.100.1 test --locked -p label-catalog --test ownership`、`cargo +1.100.1 test --locked -p label-catalog --doc` | `label-catalog::ownership` 与 `label-catalog` doctest 验证独立快照、`Rc::clone` 及混合派生 `Clone` 共享语义对照 | 编译器不会区分某次 `.clone()` 在业务上被期望为“独立历史快照”还是“共享句柄”；运行期行为测试（如 `examples/label-catalog/tests/ownership.rs`）与文档测试能够验证已登记场景的快照隔离与共享观测行为，但公共类型是否准确记录 `Clone` 语义、以及热路径中某次复制是否构成真实性能瓶颈，仍需人工 API 评审与实测性能剖析把关。 |
| `RS-STR-001` | 【强制】 | `运行期测试`、`文档测试`、`人工评审` | `examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections`、`cargo +1.100.1 test --locked -p label-catalog --doc` | `label-catalog::text-and-collections` 与 `label-catalog` doctest 验证中文/4 字节 UTF-8 边界安全截断、非法字节边界及空串处理 | `label-catalog::text-and-collections` 与 `safe_utf8_prefix` 文档测试在 `1.100.1` 与 `1.85.0` 双工具链上验证了中文多字节、4 字节 Emoji、非法字节索引 `get(0..1) == None` 及 `is_char_boundary` 前缀截取；但业务上是否需要按 Unicode 扩展字素簇（grapheme cluster，须评估外部库如 `unicode-segmentation`）截断展示文本，仍须人工评审。 |
| `RS-STR-002` | 【推荐】 | `运行期测试`、`人工评审` | `examples/retry-config/tests/cli.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p retry-config --test cli`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections` | `label-catalog::text-and-collections` 验证 `Cow<'a, str>` 返回借用或拥有值的分支（不计量实际分配次数），`retry-config::cli` 验证 CLI `OsString` 参数解析（含 Unix 条件编译非 UTF-8 用例） | `examples/retry-config/tests/cli.rs` 已编写条件编译的 Windows 孤立 UTF-16 代理项与 Unix 非 UTF-8 字节参数测试，当前已在 Windows（`x86_64-pc-windows-msvc`）实测通过 `args_os()` 无 panic 拦截（Unix 分支待 Linux/macOS 环境实测）；`label-catalog::text-and-collections` 验证了 `Cow<'_, str>` 零分配借用路径；但公共库是否应将路径参数泛化为 `impl AsRef<Path>`（参考 Microsoft `M-IMPL-ASREF`）须结合单态化成本人工评审。 |
| `RS-COL-001` | 【推荐】 | `运行期测试`、`人工评审` | `examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections` | `label-catalog::text-and-collections` 验证 `BTreeMap` 确定性有序输出、重复键更新与 `Vec` 常规集合契约 | `label-catalog::text-and-collections` 验证了 `BTreeMap` 的确定性字典序迭代与重复键覆盖返回旧值语义；但具体业务场景在 `Vec`、`HashMap`、`BTreeMap` 间的访问模式与内存局部性权衡仍须结合规模与剖析由人工评审。 |
| `RS-ITER-001` | 【推荐】 | `运行期测试`、`人工评审` | `examples/label-catalog/src/lib.rs`、`examples/label-catalog/tests/text-and-collections.rs`、`cargo +1.100.1 test --locked -p label-catalog --test text-and-collections` | `label-catalog::text-and-collections` 验证 `iter`/`iter_mut`/`into_iter` 三态遍历、短路求值与单次借用语义 | `label-catalog::text-and-collections` 验证了 `iter`、`iter_mut`、`into_iter` 的所有权语义及惰性 `find` 短路行为；但是否存在可消除的中间 `.collect::<Vec<_>>()` 或不合理的迭代器嵌套，仍须代码评审把关。 |
| `RS-ITER-002` | 【参考】 | `人工评审` | 审查包含多层嵌套组合子或复杂错误处理/提前返回的迭代器链与循环代码 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；可读性权衡及特定优化器生成指令的实测差异不能由静态规则自动裁定。 |
| `RS-TYPE-001` | 【推荐】 | `运行期测试`、`文档测试`、`人工评审` | `examples/retry-config/src/lib.rs`、`examples/quota-ledger/src/lib.rs`、`cargo +1.100.1 test --locked -p retry-config --test contract`、`cargo +1.100.1 test --locked -p retry-config --doc`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked -p quota-ledger --doc` | `retry-config` 与 `quota-ledger` 的集成测试与 doctest 验证 `RetryCount`/`RetryConfig`/`ByteCount`/`QuotaLedger` 入口构造校验与不变量守护 | `retry-config`（`contract` 与 `--doc`）与 `quota-ledger`（`numeric-conversion`、`numeric-overflow` 与 `--doc`）分别验证了 `RetryCount(0..=10)` 与 `QuotaLedger(0 <= used <= limit)` 的边界守恒；但哪些字段值得建模为受验证类型、是否需要 Builder（如多可选参数配置）仍须设计与人工评审判断。 |
| `RS-TYPE-002` | 【推荐】 | `人工评审` | 审查领域状态机结构体、任务/连接/订单生命周期模型与函数参数列表 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；编译器无法判定结构体中的多个 `bool` 或 `Option` 字段在业务领域上是否互斥。 |
| `RS-TYPE-003` | 【推荐】 | `人工评审` | 审查对领域枚举、错误分类枚举及状态枚举执行的 `match` 表达式 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`rustc` 仅检查匹配是否穷尽，无法判断作者写下的 `_ =>` 是有意兜底还是偷懒掩盖了未来新增变体。 |
| `RS-TYPE-004` | 【参考】 | `人工评审` | 审查公共库对外导出的 `pub struct` 与 `pub enum` 及其 `#[non_exhaustive]` 标注 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`rustc` 按规则执行 `#[non_exhaustive]` 语义，但无法代替维护者做公共库演进决策。 |
| `RS-TRAIT-001` | 【推荐】 | `人工评审` | 审查新增 `pub trait` 定义及只有一个具体实现类型的抽象层 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；静态工具无法判断一个单实现 Trait 是合理的可替换边界还是多余抽象。 |
| `RS-TRAIT-002` | 【推荐】 | `人工评审` | 审查公共接口中的泛型约束、关联类型、`impl Trait` 返回值与 `dyn Trait` 对象设计 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`rustc` 会拒绝非 dyn-compatible Trait 转为 `dyn Trait`，但无法判断静态与动态分发对当前工程编译时长和扩展性的最优权衡。 |
| `RS-TRAIT-003` | 【推荐】 | `运行期测试`、`人工评审` | `examples/quota-ledger/src/lib.rs`、`examples/quota-ledger/tests/numeric-conversion.rs`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion` | `quota-ledger::numeric-conversion` 验证 `From`/`TryFrom` 在数值与领域边界的无损与可失败转换语义 | `quota-ledger::numeric-conversion` 验证了 `From<u32>` 无损转换与 `TryFrom<i64>`/`TryFrom<u128>` 可失败转换契约；但是否误用 `Deref` 模拟面向对象继承、或 `Borrow` 实现是否违背 `Eq`/`Ord`/`Hash` 一致性契约，仍须人工评审把关。 |
| `RS-TRAIT-004` | 【参考】 | `人工评审` | 审查大型泛型函数、多层嵌套泛型包装类型及对外 API 中的泛型边界 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；编译耗时、代码体积与优化后指令开销取决于具体调用图和编译器优化，需结合编译统计与剖析评审。 |
| `RS-ERR-001` | 【强制】 | `运行期测试`、`人工评审` | `examples/retry-config/tests/contract.rs`、`examples/retry-config/tests/cli.rs`、`fixtures/semantic/bad_default_fallback/`、`python -B scripts/verify.py` | `retry-config` 契约/CLI 测试与语义反例 `bad_default_fallback` 拦截，验证显式失败与终态保持 | 单元测试、集成测试与语义反例契约检查可验证已登记输入的错误分类与状态保持；`rustc` 与 Clippy 均无法自动证明业务失败语义完整未被篡改，新增输入路径须依赖契约测试与人工评审。 |
| `RS-ERR-002` | 【强制】 | `静态检查`、`人工评审` | `Cargo.toml`、`fixtures/error_handling/ok_result_propagation/`、`fixtures/error_handling/err_unwrap_used/`、`fixtures/error_handling/err_expect_used/`、`python -B scripts/verify.py --diagnostics` | 根 Workspace 真实继承 `clippy::unwrap_used = deny` / `expect_used = deny` 精确诊断与正反对照 | 在固定开发工具链 `1.100.1` 下，根 `Cargo.toml` 显式设为 `"deny"` 并由成员继承的 `clippy::unwrap_used` 与 `clippy::expect_used` 通过 `cargo clippy --all-targets` 覆盖正常 Cargo 目标与测试目标；但该命令**不检查** `rustdoc` 文档代码块与 Markdown 手册代码块，也**不覆盖**切片越界索引、`panic!()`、`unreachable!()`、整数除零等其他 panic 源，更无法拦住 `unwrap_or_default()` 等错误吞没，须配合业务测试与人工评审。 |
| `RS-ERR-003` | 【推荐】 | `人工评审` | 审查函数返回类型（`Option<T>` vs `Result<T, E>`）以及代码中的 `panic!`、`assert!`、`debug_assert!` 调用 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；静态工具无法区分一个返回 `None` 的函数是在表达正常缺失还是吞掉了底层 I/O 失败原因。 |
| `RS-ERR-004` | 【推荐】 | `运行期测试`、`人工评审` | `examples/retry-config/tests/contract.rs`、`examples/quota-ledger/tests/numeric-conversion.rs`、`examples/quota-ledger/tests/numeric-overflow.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p retry-config --test contract`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-conversion`、`cargo +1.100.1 test --locked -p quota-ledger --test numeric-overflow`、`cargo +1.100.1 test --locked -p state-gate --test concurrency` | 四组样板集成测试验证 `RetryConfigError`、`QuotaError` 与 `GateError` 的 `Display`、`Error`/`source()` 与变体断言 | 上述四组集成测试分别验证了 `RetryConfigError`、`QuotaError` 与 `GateError` 的 `Display` 与 `Error::source()` 契约；但多层跨边界传播中是否丢失关键排障上下文（如文件名、配置键）或重复打印同一原因链，仍须代码评审把关。 |
| `RS-ERR-005` | 【参考】 | `人工评审` | 审查工程 `Cargo.toml` 的 `panic` 策略、`catch_unwind` 使用位置及错误依赖选型（标准库 vs `thiserror` / `anyhow`） | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；本仓库当前未引入 `thiserror` / `anyhow` 第三方依赖，相关生态选型边界须由人工评审把关。 |
| `RS-RES-001` | 【推荐】 | `运行期测试`、`人工评审` | `examples/label-catalog/tests/ownership.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p label-catalog --test ownership`、`cargo +1.100.1 test --locked -p state-gate --test concurrency` | `label-catalog::ownership` 与 `state-gate::concurrency` 验证 `Rc` 单线程共享句柄与 `Arc` 多线程共享门控基础行为 | `label-catalog::ownership` 与 `state-gate::concurrency` 验证了单线程 `Rc::clone` 与跨线程 `Arc` 共享句柄的行为；但图中是否存在 `Rc`/`Arc` 强引用环导致内存泄漏，或共享包装是否本可用普通所有权/借用替代，仍须架构与代码评审把关。 |
| `RS-RES-002` | 【强制】 | `运行期测试`、`人工评审` | `examples/label-catalog/tests/ownership.rs`、`cargo +1.100.1 test --locked -p label-catalog --test ownership` | `label-catalog::ownership` 验证 `Cell` 与 `RefCell`（`try_borrow_mut`/`drop`/`try_borrow`）受控访问 | `label-catalog::ownership` 验证了单线程 `Cell` 与 `RefCell::try_borrow` 的受控访问；但大型调用链中是否存在重入回调导致的 `borrow_mut()` 运行期冲突，仍须通过代码评审与重入测试排查。 |
| `RS-RES-003` | 【推荐】 | `运行期测试`、`文档测试`、`人工评审` | `examples/state-gate/src/lib.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --test concurrency`、`cargo +1.100.1 test --locked -p state-gate --doc` | `state-gate::concurrency` 与 `state-gate` doctest 验证 `PermitGuard` RAII 回收、unwind 释放及显式可失败 `release()`/`close()` | `state-gate::concurrency` 与文档测试验证了 `PermitGuard` 在正常返回与线程展开 panic 时均通过 `Drop` 回收配额，以及显式 `PermitGate::close() -> Result<GateSummary, GateError>` 与 `PermitGuard::release() -> Result<(), GateError>` 报告可恢复错误且在失败时不破坏状态；但外部文件/网络刷盘句柄是否在所有业务路径都显式调用了 `flush`/`sync_all`/`close`，仍须人工评审。 |
| `RS-RES-004` | 【强制】 | `人工评审` | 审查依赖 `Drop` 维护安全前提或跨进程/外部系统一致性的代码 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；正常单元测试退出路径通常会运行 `Drop`，无法自动暴露 `SIGKILL`、断电或 `mem::forget` 场景下的设计缺陷。 |
| `RS-MEM-001` | 【参考】 | `人工评审` | 审查高频传递的枚举/错误类型、深层嵌套结构体及大数组字段 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`clippy::large_enum_variant` / `result_large_err` 在默认阈值下可提示极端案例，但是否应装箱取决于调用频次与分配成本权衡。 |
| `RS-MEM-002` | 【推荐】 | `人工评审` | 审查循环内构造字符串/集合的热路径代码与按外部长度预分配的入口 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；静态工具无法区分可信内部长度与恶意外部长度，也不能自动判断某段循环是否位于真实热路径。 |
| `RS-MEM-003` | 【参考】 | `人工评审` | 审查围绕性能发起的生命周期复杂化、对象池或零拷贝重构 PR | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；工程权衡依赖业务 SLA、延迟/内存预算与实测剖析数据。 |
| `RS-CON-001` | 【强制】 | `运行期测试`、`人工评审` | `examples/state-gate/src/lib.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --test concurrency` | `state-gate::concurrency` 验证 `Arc<SharedGate>`（单 `Mutex<GateState>`）在多线程并发与关闭竞争下的容量和汇总不变式 | `rustc` 编译期强制检查 `Send`/`Sync` 自动 trait 边界，`state-gate::concurrency` 验证了 `Arc<SharedGate>`（内部由同一把 `Mutex<GateState>` 原子保护 `capacity`、`active`、`peak_active`、`completed` 与 `closed`）在多线程竞争与并发关闭下的安全共享与精确汇总；但究竟选用消息传递（channel）、互斥锁、读写锁还是无锁原子更契合具体负载竞争形态，仍须设计与剖析评审。 |
| `RS-CON-002` | 【强制】 | `运行期测试`、`人工评审` | `examples/state-gate/src/lib.rs`、`examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --lib`、`cargo +1.100.1 test --locked -p state-gate --test concurrency` | `state-gate` 单元测试与 `state-gate::concurrency` 验证窄单锁临界区、并发释放/关闭一致性及 `PoisonError -> GateError::LockPoisoned` 映射 | `state-gate` 单元测试验证了持有互斥锁的线程 panic 后，`PermitGate` 全部读/写/释放入口稳定返回 `Err(GateError::LockPoisoned)` 而非触发级联 `.unwrap()` panic（且不向生产公开测试后门）；`state-gate::concurrency` 验证了并发关闭与显式释放/RAII `Drop` 竞争下的单锁原子一致性；但跨模块多锁获取顺序是否全局无环、临界区内是否隐含重 I/O 或递归重入，仍须人工评审把关。 |
| `RS-CON-003` | 【强制】 | `人工评审` | 审查所有 `std::sync::atomic::*` 读写、`compare_exchange` 与 `fence` 调用 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；弱内存序架构（如 ARM64）上的乱序重排缺陷在 x86-64 测试机上可能长期潜伏而不复现，无法靠普通单元测试穷尽证明。 |
| `RS-CON-004` | 【强制】 | `运行期测试`、`人工评审` | `examples/state-gate/tests/concurrency.rs`、`cargo +1.100.1 test --locked -p state-gate --test concurrency` | `state-gate::concurrency` 使用确定性 `Barrier`（零 `sleep`）验证多线程容量上限、关闭/释放竞态回归与最终状态守恒 | `state-gate::concurrency` 通过 `std::sync::Barrier` 同步多线程起跑（不使用 `thread::sleep` 时序），验证了并发下峰值活跃数不越界、全部线程结束后活跃数归零、完成总数守恒及关闭状态机契约；但有限次多线程压力测试**只能捕获暴露出的竞态缺陷，不能数学证明所有调度交错下绝对无竞态或死锁**，核心协议仍须结合设计评审与状态机分析。 |
| `RS-ASYNC-001` | 【强制】 | `人工评审` | 审查异步函数（`async fn`）、手写 `Future` 实现、公共库异步接口与运行时依赖声明 | 无自动化门禁（纯人工评审） | 本仓库基础 `examples/` 保持零外部依赖，`ecosystem/async-lifecycle` 仅覆盖 Tokio 异步任务生命周期与背压专题；`rustc` 具备 `unused_must_use` 告警可提醒未使用的 `Future`，但运行时选型与跨运行时兼容性属于纯人工评审边界。 |
| `RS-ASYNC-002` | 【强制】 | `人工评审` | 审查所有 `async fn` 及其同步调用链中的 I/O、睡眠、锁等待与计算密集循环 | 无自动化门禁（纯人工评审） | 本仓库未接入异步运行时与运行期阻塞检测探针；`rustc` 无法区分同步函数是否会阻塞当前 OS 线程，必须通过人工评审与压测定位。 |
| `RS-ASYNC-003` | 【强制】 | `人工评审` | 审查`async fn` 与 `async` 块中对 `std::sync::Mutex`/`RwLock` 及运行时异步锁（如 `tokio::sync::Mutex`）的全部加锁点 | 无自动化门禁（纯人工评审） | 本仓库当前未接入针对 `clippy::await_holding_lock` 的专用异步反例夹具；多线程 `tokio::spawn` 下 `MutexGuard: !Send` 可在编译期拦截部分错误，但单线程/未 `spawn` 的 `async fn` 不会被 `!Send` 拦住，必须人工评审。 |
| `RS-ASYNC-004` | 【强制】 | `运行期测试`、`人工评审` | `ecosystem/async-lifecycle/src/lib.rs`、`ecosystem/async-lifecycle/tests/async-lifecycle.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --test async-lifecycle` | `ecosystem/async-lifecycle`（`tokio 1.54.2`）验证 `drop(JoinHandle)` 仅分离而非取消、`AbortHandle::abort` 中止及 `JoinError` 传播 | 独立生态工作区 `ecosystem/async-lifecycle`（依赖 `tokio 1.54.2`）已通过运行期测试验证“丢弃 `JoinHandle` 仅 detach 而任务仍执行副作用”、“通过 `AbortHandle` 显式取消并触发 RAII 析构”、“`abort()` 与正常完成竞争”以及 `JoinSet` 回收业务错误与 `JoinError::is_panic()`；但真实线上服务中所有 `spawn` 点的归属与监督拓扑仍须人工评审。 |
| `RS-ASYNC-005` | 【强制】 | `人工评审` | 审查所有 `select!` 宏分支、`timeout(...)` 包裹的 `Future` 及自定义多阶段 `async fn` | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；Cancellation Safety 属于异步状态机语义契约，编译器无法自动证明被丢弃的 `Future` 不曾消耗部分输入缓冲。 |
| `RS-ASYNC-006` | 【强制】 | `运行期测试`、`人工评审` | `ecosystem/async-lifecycle/src/lib.rs`、`ecosystem/async-lifecycle/tests/async-lifecycle.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --test async-lifecycle` | `ecosystem/async-lifecycle` 使用 Tokio 虚拟时钟验证客户端超时返回 `TimedOut` 不代表远端副作用未发生 | `ecosystem/async-lifecycle` 使用 Tokio 确定性虚拟时钟（`start_paused = true`，零 wall-clock `sleep`）验证了“客户端 `timeout` 返回 `TimedOut` 时，超时前已执行的外部副作用已经真实发生”；但生产服务中每个远端调用是否遗漏超时配置、以及协作取消标志与阻塞池回收策略仍须人工评审。 |
| `RS-ASYNC-007` | 【强制】 | `人工评审` | 审查所有重试循环、客户端自动重试中间件及批量失败补偿逻辑 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`retry-config` 样板已验证重试次数配置范围与状态保持，但具体远端接口是否满足幂等性及退避抖动策略仍须设计与评审把关。 |
| `RS-ASYNC-008` | 【强制】 | `运行期测试`、`文档测试`、`人工评审` | `ecosystem/async-lifecycle/src/lib.rs`、`ecosystem/async-lifecycle/tests/async-lifecycle.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --test async-lifecycle`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p async-lifecycle --doc` | `ecosystem/async-lifecycle` 集成测试验证 `QueueFull`、满载取消、`JoinSet` 并发上限、排空与终态对账，doctest 演示批处理调用 | `ecosystem/async-lifecycle`（依赖 `tokio 1.54.2`）通过集成测试验证了有界 `mpsc::channel` 的 `QueueFull` 背压拒绝、`JoinSet` 并发峰值不越界、优雅关闭排空在途任务及取消关闭释放 RAII 计数；但生产服务停机超时阈值与底层外部连接刷新顺序仍须人工评审。 |
| `RS-UNSAFE-001` | 【强制】 | `人工评审` | 审查仓库内任何新增 `unsafe` 代码及无 `unsafe` 需求 crate 的 `#![forbid(unsafe_code)]` / `#![deny(unsafe_code)]` 声明 | 无自动化门禁（纯人工评审） | 本仓库通过 `repo_checks.py` 检查现有基础样板 crate 根声明了 `#![forbid(unsafe_code)]`（不在根 Workspace 永久全局封死，以便未来底层样板可受控启用）；但一处新增 `unsafe` 的业务必要性与安全替代可行性仍属纯人工评审。 |
| `RS-UNSAFE-002` | 【强制】 | `人工评审` | 审查全部 `unsafe { ... }` 块、`unsafe fn`、`unsafe trait`、`unsafe impl` 定义与文档注释 | 无自动化门禁（纯人工评审） | Edition 2024 中 `rustc` 默认以 `warn` 启用 `unsafe_op_in_unsafe_fn`（Clippy 亦有 `undocumented_unsafe_blocks` 属 `restriction` 组）；但注释内容是否真正在逻辑上成立、是否遗漏隐含前提，只能由人工安全审查确认。 |
| `RS-UNSAFE-003` | 【强制】 | `人工评审` | 审查所有原始指针解引用/转换、`MaybeUninit<T>` 初始化流程、`transmute` 及 `unsafe impl Send/Sync` | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`rustc` 无法验证 `unsafe` 代码块内部的指针有效性、别名合法性与未初始化状态。 |
| `RS-UNSAFE-004` | 【推荐】 | `人工评审` | 审查包含 `unsafe` 的底层库设计与验证计划文档 | 无自动化门禁（纯人工评审） | 本仓库当前未接入 Nightly 与 Miri 运行环境（且基础样板全部 `#![forbid(unsafe_code)]`）；本条为纯人工评审规则，不将 Miri 声明为已接入的自动化门禁。 |
| `RS-FFI-001` | 【强制】 | `人工评审` | 审查所有 `extern` 块、导出给外部语言调用的 `extern` 函数以及 `no_mangle`/`export_name`/`link_section` 属性 | 无自动化门禁（纯人工评审） | 本仓库当前未集成 C 编译器与原生 FFI 链接测试夹具；`rustc` 会在 Edition 2024 拒绝裸 `extern` 块与非 `unsafe(...)` 的 `no_mangle` 属性，但外部 C 头文件签名一致性与 panic 边界契约须人工审查。 |
| `RS-FFI-002` | 【强制】 | `人工评审` | 审查所有跨越 FFI 边界传递的结构体、枚举、联合体及 newtype 句柄 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`rustc` 的 `improper_ctypes` lint 可提示部分明显违规类型，但无法核对 C 头文件中的真实结构体对齐、位域、平台 `c_long` 差异或枚举底层整数宽度。 |
| `RS-FFI-003` | 【强制】 | `人工评审` | 审查所有跨 FFI 传递的指针、字节缓冲、C 字符串（`CStr`/`CString`）、不透明句柄与回调函数 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；跨分配器错误释放（如 C `free()` 释放 Rust `Box` 内存）会导致堆损坏甚至静默内存破坏，无法由 Rust 编译器发现。 |
| `RS-FFI-004` | 【推荐】 | `人工评审` | 审查调用原生 C/系统库的 Rust crate 模块结构 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；架构分层与包装完整性须由设计与代码评审把关。 |
| `RS-MACRO-001` | 【推荐】 | `人工评审` | 审查新增的 `macro_rules!` 声明宏与 `proc-macro` crate | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；静态工具无法判断是否本可用更简单的泛型函数替代自定义宏。 |
| `RS-MACRO-002` | 【强制】 | `人工评审` | 审查所有自定义 `macro_rules!` 与过程宏实现 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；宏在作者自己的测试模块（已 `use` 各种类型）中往往能编译通过，却会在外部调用方作用域出错，须由专项调用测试与评审核验。 |
| `RS-MACRO-003` | 【推荐】 | `人工评审` | 审查仓库中任何 `build.rs` 构建脚本与代码生成工具 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；Cargo 默认在未声明 `rerun-if-changed` 时扫描整个包目录，且无法阻止构建脚本产生非确定性输出或隐蔽网络请求。 |
| `RS-API-001` | 【参考】 | `运行期测试`、`人工评审` | `examples/retry-config/src/lib.rs`、`examples/retry-config/tests/contract.rs`、`cargo +1.100.1 test --locked -p retry-config --test contract` | `retry-config::contract` 验证 `RetryConfigError` 精确错误变体、`Display` 文本与 `std::error::Error`/`source()` 契约 | `retry-config::contract` 验证了领域错误枚举 `RetryConfigError` 的精确分类匹配、`Display` 文案与 `std::error::Error` 契约；但不同公共库或应用边界究竟采用精细错误枚举、不透明结构体错误还是聚合上下文错误，取决于调用方恢复需求与 API 演进承诺，必须由人工设计评审权衡。 |
| `RS-API-002` | 【强制】 | `人工评审` | 审查公共库 crate 的全部 `pub` 项、模块 `pub use` re-export、公开字段、公开 Trait 签名及版本变更说明 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；本仓库未接入 `cargo-semver-checks` 等自动 ABI/API 差异工具，SemVer 破坏性变化（如收紧泛型边界、向已发布 Trait 新增无默认方法、暴露裸字段后需要加不变量）必须经人工核对。 |
| `RS-API-003` | 【推荐】 | `人工评审` | 审查公共库对外暴露的核心类型、错误类型、返回 `Future` 及出现在 `pub` 签名中的第三方 crate 类型 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；向结构体内部添加一个私有 `Rc<T>` 或 `Cell<T>` 不会引起库自身编译失败，却会静默撤销该公开类型的 `Send`/`Sync` 自动实现并破坏下游多线程/异步代码。 |
| `RS-API-004` | 【推荐】 | `人工评审` | 审查公共库与应用的 `Cargo.toml` 中 `rust-version` 变更、`#[deprecated(...)]` 属性与 `CHANGELOG.md` / 迁移说明 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；本仓库对固定基线 `MSRV 1.85.0` 的合规性由 `--msrv` 验证，但未来何时合理提升 MSRV、弃用窗口长度与迁移文档质量属于治理决策。 |
| `RS-CARGO-001` | 【强制】 | `静态检查`、`运行期测试`、`人工评审` | `Cargo.toml`、`Cargo.lock`、`rust-toolchain.toml`、`cargo +1.100.1 metadata --locked --no-deps --format-version 1`、`python -B scripts/verify.py --msrv` | 根虚拟 Workspace、Edition 2024、Resolver 3、MSRV `1.85.0` 双链兼容与 `Cargo.lock --locked` 依赖解析图一致 | `cargo metadata --locked` 与 `--rules` / `--msrv` 验证了本仓库的根虚拟 Workspace 配置、Edition 2024、Resolver 3、MSRV `1.85.0`、`Cargo.lock` 同步及成员继承一致性；但外部独立纯库项目是否提交 `Cargo.lock` 以及多目标拆分架构的业务合理性仍须按项目角色人工确认。 |
| `RS-CARGO-002` | 【强制】 | `静态检查`、`人工评审` | `Cargo.toml`、`cargo +1.100.1 clippy --workspace --all-targets --locked -- -D warnings`、`python -B scripts/verify.py --rules` | 根 `[workspace.lints]` 集中配置、成员 `[lints] workspace = true` 真实继承与 `-D warnings` 门禁 | `repo_checks.py` 与 `diagnostics.py` 强制核对所有样板及 Clippy 夹具真实配置了 `[lints] workspace = true`，并由 Clippy 在无额外硬塞 `-D` 参数下真实拦截 `unwrap_used`/`expect_used`；但团队是否增删某条 pedantic/restriction lint 及局部 `#[allow(...)]` 理由是否充分，须由人工评审判断。 |
| `RS-CARGO-003` | 【强制】 | `人工评审` | 审查所有 `Cargo.toml` 的 `[features]` 定义、源码中 `#[cfg(feature = "...")]` 条件编译分支及 CI 特性测试矩阵 | 无自动化门禁（纯人工评审） | 本仓库当前四套纯标准库样板均无自定义可选 Feature；本条为纯人工评审规则。需特别注意，`cargo test --all-features` 永远无法暴露仅在 `--no-default-features` 或单个特性独立开启时才出现的编译缺失导入错误。 |
| `RS-CARGO-004` | 【推荐】 | `人工评审` | 审查`Cargo.toml` 与 `Cargo.lock` 中新增、替换或跨版本升级的依赖项 | 无自动化门禁（纯人工评审） | 本仓库当前四套纯标准库样板零第三方运行时依赖，未接入 `cargo-deny` / `cargo-audit` 供应链自动扫描；不得将未接入的依赖审计工具写成已通过门禁或宣称“零漏洞”。 |
| `RS-WEB-001` | 【强制】 | `人工评审` | 审查HTTP/RPC 路由处理器、请求提取器（Extractor）、中间件载荷限制及统一错误到响应映射层 | 无自动化门禁（纯人工评审） | 本仓库当前未引入 Web 框架（如 Axum / Actix-web）与 HTTP 服务运行测试，仅在纯标准库样板中验证了“入口解析校验 -> 领域类型 -> 错误分类”的通用核心模式；Web 框架中间件配置与响应安全脱敏须由人工评审与业务集成测试把关。 |
| `RS-SER-001` | 【强制】 | `运行期测试`、`文档测试`、`人工评审` | `ecosystem/serde-contract/src/lib.rs`、`ecosystem/serde-contract/tests/serde-contract.rs`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p serde-contract --test serde-contract`、`cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --locked -p serde-contract --doc` | `ecosystem/serde-contract`（`serde 1.0.230` / `serde_json 1.0.157`）通过运行期与文档测试验证 `deny_unknown_fields`、`#[serde(try_from)]` 领域校验、兼容 DTO 忽略未知字段及三态 `PatchField<T>`（缺失/`null`/显式值）失败保原值契约 | `ecosystem/serde-contract` 在 JSON（自描述格式）下验证了配置严格模式、API 前向兼容模式、`#[serde(try_from)]` 领域校验及三态 `PatchField<T>` 局部更新；但非自描述二进制格式（如 `bincode`/`postcard`）的格式限制、生产跨版本协议兼容矩阵与大整数跨语言精度约定仍须人工评审与对应格式专项测试把关。 |
| `RS-DB-001` | 【强制】 | `人工评审` | 审查数据库连接池初始化配置、事务开启/提交/回滚作用域及事务内调用链 | 无自动化门禁（纯人工评审） | 本仓库当前未集成真实数据库服务与驱动（如 SQLx / Diesel / SeaORM），本条为纯人工评审规则；不得把某 ORM 框架的默认连接池大小或事务回滚实现写成 Rust 语言保证。 |
| `RS-DB-002` | 【强制】 | `人工评审` | 审查写操作去重逻辑、余额/配额/状态机更新 SQL、批量查询与分页接口、集成测试断言 | 无自动化门禁（纯人工评审） | 本仓库在纯内存样板 `quota-ledger` / `retry-config` 中已通过运行期测试落实“失败后状态不变”理念，但真实关系型数据库唯一约束、事务隔离级别与并发 SQL 竞争须由业务项目的真实数据库集成测试与人工评审把关。 |
| `RS-OBS-001` | 【推荐】 | `人工评审` | 审查服务日志埋点、`tracing` span 定义、错误传播与指标标签（labels/attributes）定义 | 无自动化门禁（纯人工评审） | 本仓库当前未接入 `tracing` / Metrics 运行时依赖；日志级别恰当性、重复记录及指标标签基数爆炸风险属于设计审查范畴，须由人工评审把关。 |
| `RS-OBS-002` | 【强制】 | `人工评审` | 审查承载密码、API Key、Bearer Token、Cookie、私钥、数据库连接串或个人敏感信息（PII）的全部结构体 `#[derive(Debug)]`、手工 `Debug`/`Display` 实现及日志打印点 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`#[derive(Debug)]` 在编译期合法且极易在报错 `{:?}` 或 `tracing::debug!(?config)` 时将整份含密码结构体倾倒进日志。 |
| `RS-OBS-003` | 【强制】 | `人工评审` | 审查`main` 启动初始化流程、配置加载失败处理、后台工作线程/异步任务最外层错误与 panic 捕获及进程退出码策略 | 无自动化门禁（纯人工评审） | 本仓库 `retry-config` CLI 测试已验证单机命令行非法参数返回非零退出码与清晰 `stderr` 诊断；长运行服务的后台监督策略、健康检查探针降级与优雅停机编排须由人工评审与服务集成测试验证。 |
| `RS-PERF-001` | 【推荐】 | `人工评审` | 审查以“性能优化”为目的的代码改动与架构提案 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；本仓库未接入自动性能剖析与基准回归流水线，性能目标与热点归因须由开发者提供真实测量报告并经评审核验。 |
| `RS-PERF-002` | 【推荐】 | `人工评审` | 审查所有宣称包含性能基准的测试代码、对比报告及构建配置 | 无自动化门禁（纯人工评审） | **本仓库当前未接入 `Criterion` 或任何性能基准门禁**（校验器会直接拒绝任何宣称 `性能基准` 为已接入自动化方式的规则）；本条为纯人工评审规则，供下游或后续接入性能专项时遵循。 |
| `RS-PERF-003` | 【强制】 | `人工评审` | 审查代码注释、PR 描述、文档、优化类提交及 `Cargo.toml` 中 `[profile.release]` 调整 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；静态检查无法判断 PR 描述里声称的提速百分比或延迟降幅究竟来自真实复现基准还是凭空臆造。 |
| `RS-TEST-001` | 【强制】 | `运行期测试`、`文档测试`、`人工评审` | `examples/retry-config/tests/contract.rs`、`examples/retry-config/tests/cli.rs`、`cargo +1.100.1 test --workspace --all-targets --locked`、`cargo +1.100.1 test --workspace --doc --locked`、`python -B scripts/verify.py --msrv` | 根 Workspace 四套纯标准库样板的单元、集成、CLI、并发与 rustdoc 文档测试双链真实执行 | `cargo test --workspace --all-targets` 与 `--doc` 真实执行并验证四套样板的单元、集成、CLI、并发与文档测试；但新增业务逻辑是否遗漏关键边界分支、断言是否真正核验了失败后的最终状态，仍须人工评审检查。 |
| `RS-TEST-002` | 【推荐】 | `编译诊断`、`静态检查`、`人工评审` | `scripts/verify_lib/diagnostics.py`、`python -B scripts/verify.py --diagnostics` | Cargo JSON 精确校验错误码、目标身份、primary span 行号、正反对照与无意外报错 | `diagnostics.py` 通过 Cargo `--message-format=json` 在隔离临时沙箱中精确校验全部正反例的退出码、精确诊断码（`E0382`/`E0502`/`E0515`/`E0597`/`clippy::unwrap_used`/`clippy::expect_used`）、目标包与 `src_path` 身份、primary span 源文件和行号，且拒绝任何意外附加错误；但宏库常用的第三方快照工具（如 `trybuild`）当前未在本仓库引入。 |
| `RS-TEST-003` | 【强制】 | `运行期测试`、`文档测试`、`人工评审` | `scripts/verify_lib/runner.py`、`scripts/verify_lib/selftest.py`、`python -B scripts/verify.py --workspace`、`python -B scripts/verify.py --self-tests`、`python -B scripts/verify.py --msrv` | 必需集成测试目标身份、非零真实执行、双工具链/指定 release 双构建模式及 Python 自测防跳过门禁 | 本仓库 `runner.py` 与 `selftest.py` 强制校验必需 Rust 集成测试目标的真实存在性、非零有效执行数（拒绝目标消失、零测试、`autotests = false` 或必需目标内跳过用例），按包核验必要单元测试及 doctest、双工具链（`1.100.1` 与 `1.85.0`）及指定数值目标的 debug + release 双构建模式执行，且校验 Python 自测无模块/类级跳过漏网；但业务新增需求是否漏写对应测试用例、单条测试内部断言是否被悄悄改弱，仍须人工审查 Diff。 |
| `RS-TEST-004` | 【参考】 | `人工评审` | 审查项目 CI 配置、测试文档及质量报告中提及的各类验证工具 | 无自动化门禁（纯人工评审） | 本仓库当前校验器显式拒绝在规则验证入口中声明未接入的 `miri`、`nextest`、`criterion`、`bench`、`+nightly` 命令；下游项目选型与报告诚实度仍需评审把关。 |
| `RS-AGT-001` | 【强制】 | `运行期测试`、`人工评审` | `fixtures/semantic/bad_default_fallback`、`scripts/verify_lib/diagnostics.py`、`python -B scripts/verify.py --diagnostics`、`python -B scripts/verify.py --self-tests` | 语义静默回退反例（`unwrap_or_default()` 覆盖为 `0`）被共享业务契约捕获及验证器自测防退化 | 本仓库通过 `fixtures/semantic/bad_default_fallback`（静态检查全绿、却因调用 `unwrap_or_default()` 将非法输入静默转为 `Ok(0)` 并覆盖状态为 `0` 而被共享业务契约测试证伪）与 `scripts/tests/` 回归自测演示该类语义篡改的真实拦截；但真实业务项目中任意需求语义、权限校验与状态流转是否被 AI 悄悄改写，仍须结合契约测试与人工 Diff 评审把关。 |
| `RS-AGT-002` | 【强制】 | `人工评审` | 审查AI 执行记录中的前置只读检查与最终交付报告中的环境信息 | 无自动化门禁（纯人工评审） | 本仓库 `--msrv` 会在 `1.85.0` 下捕获超出 MSRV 的编译错误，但 AI 是否在改码前完整核对 Features、目标平台、已有未提交差异以及是否在说明中把 `stable` 当作固定版本号，仍须人工审查。 |
| `RS-AGT-003` | 【强制】 | `人工评审` | 审查AI 生成或修改的 Diff 中所有新增 `.clone()`、`.to_owned()`、`.to_string()`、`String::from(...)` 与集合整体克隆点 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；Clippy `redundant_clone` 仅能识别局部明显冗余克隆，无法识别“本来该改为 `&str`/`&[T]` 借用参数却被 AI 改成传值 + 调用方 `.clone()`”的架构退化。 |
| `RS-AGT-004` | 【强制】 | `人工评审` | 审查AI 新增的 `Arc<Mutex<T>>`、`Rc<RefCell<T>>`、冗余 `'static` 约束及 `Box::leak` / `once_cell` / 全局可变状态 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；`Arc<Mutex<T>>`、`Rc<RefCell<T>>` 与 `Box::leak` 均为完全合法的安全 Rust，编译器不会拦截滥用，必须由人工代码评审识别架构退化。 |
| `RS-AGT-005` | 【强制】 | `人工评审` | 审查AI 改动中全部生产路径的 `.unwrap()`、`.expect()`、`panic!`/`todo!`/`unimplemented!`/`unreachable!`、裸切片索引 `s[i]` 与有损 `as` 强转 | 无自动化门禁（纯人工评审） | 根 Workspace 的 `clippy::unwrap_used = "deny"` 与 `expect_used = "deny"` 能自动拦截显式 `.unwrap()`/`.expect()`，但无法自动拦截 AI 改写的 `match opt { Some(v) => v, None => panic!() }`、裸下标 `arr[idx]`、裸字符串切片 `&s[..n]` 或静默截断 `as`，必须人工复核。 |
| `RS-AGT-006` | 【强制】 | `人工评审` | 审查AI 提交中任何新增的 `unsafe` 关键字、原始指针强转、`transmute`、或移除 `#![forbid(unsafe_code)]` 的改动 | 无自动化门禁（纯人工评审） | 本仓库四套基础样板均在 crate 根锁定 `#![forbid(unsafe_code)]` 并由 `repo_checks.py` 强制核对，但下游普通业务 crate 或授权底层模块中新增的 `unsafe` 合理性与 soundness 必须严格由人工安全审查把关。 |
| `RS-AGT-007` | 【强制】 | `人工评审` | 审查AI 提交中涉及 `Cargo.toml`、`rust-toolchain.toml`、`rustfmt.toml`、CI workflow、`#[allow(...)]`、`#[cfg(...)]` 及校验脚本阈值的任何改动 | 无自动化门禁（纯人工评审） | 本仓库 `repo_checks.py` 与 `manual.py` 会锁定固定基线（Edition 2024、MSRV 1.85.0、固定工具链 1.100.1 与 `unwrap_used`/`expect_used` 继承），但业务仓中局部滥加 `#[allow(...)]` 或微调 CI 门禁仍需人工审慎核对。 |
| `RS-AGT-008` | 【强制】 | `人工评审` | 审查`Cargo.toml`（含 Workspace 与各成员）及 `Cargo.lock` 中所有新增、替换或升级的依赖条目 | 无自动化门禁（纯人工评审） | 离线模式下 `cargo --locked` 会拒绝未经同步锁文件的新增依赖，但在联网环境中 AI 可能运行 `cargo add` 拉入大量传递依赖或引入不兼容许可，必须由人工审查 `Cargo.toml`/`Cargo.lock` 差异。 |
| `RS-AGT-009` | 【强制】 | `人工评审` | 审查AI 新增或改动的线程派生、锁临界区、`async fn`、`spawn`、`select!`、超时、重试、通道与 `Drop` 代码 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；大量异步死锁、非 cancel-safe 丢字节、非幂等重试重复扣款与 `sleep` 脆弱测试在低负载本地单测中往往不会立刻暴露，必须经严格人工并发审阅。 |
| `RS-AGT-010` | 【强制】 | `人工评审` | 审查AI 改动的公开类型/函数签名、JSON/Serde DTO、数据库 SQL/迁移脚本及跨层契约调用点 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；跨 crate API 兼容、外部 JSON 消费方协议与数据库持久化终态无法仅凭单侧编译通过保证。 |
| `RS-AGT-011` | 【强制】 | `人工评审` | 审查AI 修改的测试源码（`tests/`、`#[cfg(test)]`、`scripts/tests/`）及最终交付报告中的测试与性能陈述 | 无自动化门禁（纯人工评审） | 本仓库 `runner.py` 与 `selftest.py` 可自动拦截必需目标消失、全员忽略、零执行与 Python 模块/类级跳过，但无法自动识别 AI 悄悄把 `assert_eq!(err, SpecificErr)` 改弱成 `assert!(res.is_err())` 或在交付文字里夸大未运行测试，必须由人工审查测试 Diff 与原始日志。 |
| `RS-AGT-012` | 【强制】 | `人工评审` | 审查AI 交付前的 `git status`/`git diff` 核对结果、未授权外部操作记录、临时产物清理状态与最终报告结构 | 无自动化门禁（纯人工评审） | 本条为纯人工评审规则；判断改动是否越过授权范围、是否误触他人资料以及报告诚实度，必须结合真实工作区状态人工核验。 |
<!-- GENERATED:RULE_MAPPING_TABLE:END -->

---

## 权威参考资料汇总

### 一、Rust 官方一手文档与规范（`LANG` / `STD` / `TOOL` / `OFFICIAL`）

- [The Rust Programming Language (The Book)](https://doc.rust-lang.org/book/)
- [The Rust Reference](https://doc.rust-lang.org/reference/)（含 Behavior Considered Undefined、Behavior Not Considered Unsafe、Operator Expressions、Lifetime Elision、Type Layout、Attributes、External Blocks、Macros）
- [Rust Standard Library (`std` / `core` / `alloc`)](https://doc.rust-lang.org/std/)（结合本机 `1.85.0` 与 `1.100.1` 固定版本文档核对具体方法稳定版本）
- [The Rust Edition Guide (Rust 2024)](https://doc.rust-lang.org/edition-guide/rust-2024/)
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/)
- [The Rust Style Guide](https://doc.rust-lang.org/style-guide/)
- [The Rustonomicon](https://doc.rust-lang.org/nomicon/)
- [The Cargo Book](https://doc.rust-lang.org/cargo/)（Workspaces、Resolver 3、Features、Manifest、Profiles、SemVer、Build Scripts、External Tools JSON）
- [The rustc Book](https://doc.rust-lang.org/rustc/)（Codegen Options、JSON Output、Tests / libtest）
- [The Rustdoc Book](https://doc.rust-lang.org/rustdoc/)
- [Clippy Documentation & Lint List](https://doc.rust-lang.org/clippy/)
- [Rustup Documentation](https://rust-lang.github.io/rustup/)
- [Rust Releases Blog](https://blog.rust-lang.org/releases/)（含 `1.85.0`、`1.88.0`、`1.90.0`、`1.91.0`、`1.100.0`、`1.100.1` 发布说明）
- [Rust Unsafe Code Guidelines Reference](https://rust-lang.github.io/unsafe-code-guidelines/)（演进中参考，明确标注未定论边界）

### 二、主流 Rust 生态参考（`ECOSYSTEM`，明确标注依赖前提）

- [Tokio Documentation & Tutorials](https://tokio.rs/)（`spawn`、`JoinHandle`、`spawn_blocking`、`select!` Cancellation Safety、Channels & Shutdown）
- [Serde Official Documentation](https://serde.rs/)（Attributes、Container/Field 语义与限制）
- [Tracing Documentation](https://docs.rs/tracing/latest/tracing/)
- [The Rust Performance Book](https://nnethercote.github.io/perf-book/)
- [Criterion.rs User Guide](https://bheisler.github.io/criterion.rs/book/)
- [cargo-nextest Documentation](https://nexte.st/)
- [Miri Repository & Usage Boundaries](https://github.com/rust-lang/miri)

### 三、企业实践参考对照：Microsoft Pragmatic Rust Guidelines（`INDUSTRY`）

本手册系统调研了 [Microsoft Pragmatic Rust Guidelines](https://microsoft.github.io/rust-guidelines/)，始终将其明确定位为**公开企业级工程参考（`INDUSTRY`）**而非 Rust 语言官方强制标准，并按本手册定位做了清晰取舍：

- **吸收并原创重构的设计**：`M-UNSAFE`（默认禁止 `unsafe`、仅在 FFI/底层原语/实测热路径隔离使用）、`M-TYPES-SEND`（守护公开类型的 `Send`/`Sync` 自动 Trait）、`M-DONT-LEAK-TYPES`（警惕公开 API 暴露不稳定第三方类型）、`M-LOG-STRUCTURED`（结构化日志）、`M-YIELD-POINTS`（防止异步工作线程被同步长计算饿死）、`M-ISOLATE-DLL-STATE`（FFI 跨动态库分配/状态隔离）、`M-MACRO-LAST-RESORT`（函数与泛型优先于宏）、`M-STRONG-TYPES`（适度使用领域新类型）、`M-WEASEL-WORDS` / `M-SHORT-NAMES`（清晰领域命名）以及面向 AI/LLM 的可定位规则结构化思路。
- **结合凌霄版工程原则调整的设计**：对强类型包装（`M-STRONG-TYPES`）与逃生舱（`M-ESCAPE-HATCHES`）强调“按领域不变量适度使用、避免过度包装”；对错误与 panic 进一步结合仓库可运行的 Workspace lint 继承与共享契约反例门禁形成闭环；对 AI 协作扩展为独立前置执行协议与 12 条面向 Rust 高频失误的专门拦截条款（第 22 章）。
- **明确不采用或暂不照搬的设计**：不照搬微软内部特定产品线命名/Azure SDK 专属接口约束；不采用要求盲目全面启用苛刻 Clippy 分组的做法；不把任何单家企业的库设计习惯写成 Rust 官方强制要求。

### 四、许可协议与已知未定论/演进边界

- **开源许可**：本仓库采用 [Apache License 2.0](./LICENSE)。
- **已知演进与未验证边界**：
  1. **版本演进**：Rust 每六周更新稳定版，标准库新方法与语法特性持续稳定；具体 API 是否可用于特定工程，以项目声明的精确 MSRV 与对应版本官方文档实测为准。
  2. **Unsafe 别名模型**：Stacked Borrows 与 Tree Borrows 仍在持续演进规范中，本手册要求采取保守指针来源策略，不依赖灰色边缘语义。
  3. **外部生态与运行时**：隔离生态工作区 [`ecosystem/`](./ecosystem/README.md) 已接入 Tokio（`1.54.2`）与 Serde（`1.0.230` / `serde_json 1.0.157`）专项验证，但 Web 框架、关系型数据库驱动、原生 C FFI 链接、Miri、Criterion 与 `cargo-nextest` 均尚未作为本仓库自动化运行门禁接入，对应章节规则当前诚实标为 `人工评审` 或标注边界。
  4. **性能结论**：本仓库尚未建立真实性能基准流水线，正文中一切性能分析均严格限定为理论复杂度或分配机理说明，不含虚构基准数字。
