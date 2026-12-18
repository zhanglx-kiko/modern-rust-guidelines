# 参与贡献与仓库维护指南

欢迎参与《现代 Rust 开发手册（凌霄版）》（Modern Rust Guidelines）的规则共建、样板完善与校验器改进。当前仓库处于全书完整中文初稿精修与开发阶段（`0.1.0-dev`），所有人工与 AI 贡献均须遵守单一事实源、诚实验证边界与原创原则。

---

## 1. 单一事实源（SSOT）与派生同步关系

| 事实源 | 权威内容 | 联动检查对象 |
| --- | --- | --- |
| [`现代 Rust 开发手册（凌霄版）.md`](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md) | 手册版本标识、全部正式规则正文、编号、等级、场景、依据、验证方式与附录门禁映射 | `README.md`、`CHANGELOG.md`、`docs/version-policy.md`、`docs/project-architecture.md`、`scripts/verify_lib/manual.py` |
| [`Cargo.toml`](./Cargo.toml) · [`Cargo.lock`](./Cargo.lock) · [`rust-toolchain.toml`](./rust-toolchain.toml) · [`rustfmt.toml`](./rustfmt.toml) | 根虚拟 Workspace 成员、Edition、MSRV、Resolver、共享 lint、固定开发工具链与格式化风格 | `examples/*/Cargo.toml`、`fixtures/`、`docs/version-policy.md`、`.github/workflows/verify.yml` |
| [`examples/retry-config/`](./examples/retry-config/) · [`examples/label-catalog/`](./examples/label-catalog/) · [`examples/quota-ledger/`](./examples/quota-ledger/) · [`examples/state-gate/`](./examples/state-gate/) | 合规可运行样板的库/CLI 逻辑、单元测试、集成测试与文档测试 | 手册正反例、`fixtures/semantic/bad_default_fallback/`、`scripts/verify_lib/__init__.py`、`README.md` |
| [`fixtures/`](./fixtures/) | 独立隔离的合规对照样例、编译期/Clippy 精确失败样例与语义反例 | `scripts/verify_lib/diagnostics.py`、`scripts/tests/` |

> **禁止另建手工维护的第二份完整 JSON/YAML 规则清单**。校验器与未来所有派生产物（英文速查、下游 AI 指引、Agent Skill、在线文档站，详见 [`docs/project-architecture.md`](./docs/project-architecture.md)）均从中文手册单源解析或通过 `python -B scripts/verify.py --list-rules --json` 提取。

---

## 2. 正式规则格式契约与验证方式

### 2.1 永久 ID、约束等级、场景与依据分类

- **规则 ID**：固定格式 `RS-<领域>-<三位序号>`（正则 `^RS-[A-Z]{2,6}-\d{3}$`）。ID 与章节位置解耦，禁止以章节号作为永久 ID，禁止复用、重编或无故删除已有规则 ID。
- **约束等级**（与 `rustc` / Clippy 告警等级相互独立）：`【强制】`、`【推荐】`、`【参考】`。
- **适用场景**（顿号分隔、反引号包裹）：`APP`、`LIB`、`INFRA`、`TEST`、`EXAMPLE`。
- **依据分类**（顿号分隔、反引号包裹）：`LANG`、`STD`、`TOOL`、`IMPL`、`UNSTABLE`、`RFC`、`OFFICIAL`、`ECOSYSTEM`、`INDUSTRY`、`LINGXIAO`。
- **验证方式**（顿号分隔、反引号包裹，可组合）：
  - `编译诊断`：已接入 Cargo JSON 精确错误码与主 span 夹具校验；
  - `静态检查`：已接入 `rustfmt --check`、继承根配置 Clippy 或 `cargo metadata`/配置校验；
  - `运行期测试`：已接入真实执行的单元、集成、CLI、并发或共享契约测试（绝不含 `--no-run` 或 `cargo check`）；
  - `文档测试`：已接入真实执行的 `cargo test --doc`；
  - `性能基准`：当前仓库**尚未接入**基准门禁，任何规则不得声明该方式（校验器会直接拒绝）；
  - `人工评审`：当前未接入自动化或本质属设计/架构评审的规则。

### 2.2 正文排版契约（自动化/混合 vs 纯人工评审）

每条正式规则以非代码围栏下的三级标题 `### RS-<领域>-<三位序号>：<标题>` 开头，包含结构化元数据与六个固定四级子节（`要求`、`理由`、`正例`、`反例`、`例外与边界`、`参考资料`），正反例代码须诚实标注 **【A类】–【E类】** 或 **【工程实证】** 来源分类。

**自动化或混合验证规则模板**：

````markdown
### RS-ERR-001：规则简要标题

- **规则 ID**：`RS-ERR-001`
- **约束等级**：【强制】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`运行期测试`、`人工评审`
- **验证入口**：`examples/retry-config/tests/contract.rs`、`cargo +1.100.1 test --locked -p retry-config --test contract`
- **自动化覆盖**：`retry-config::contract` 验证失败语义与状态保持。
- **自动化边界**：清楚区分已验证行为与必须由人工评审把关的边界。
````

**纯人工评审规则模板与验收标准**：

````markdown
### RS-MOD-001：规则简要标题

- **规则 ID**：`RS-MOD-001`
- **约束等级**：【推荐】
- **适用场景**：`APP`、`LIB`、`INFRA`
- **版本作用域**：`Edition 2024` / `MSRV 1.85.0` / `Toolchain 1.100.1`
- **规则依据**：`OFFICIAL`、`LINGXIAO`
- **验证方式**：`人工评审`
- **人工检查要求**：检查对象：<具体源码或配置对象>；判定条件：<可判定的通过/拒绝条件>；提交证据：<评审或测试记录要求>。
- **自动化边界**：说明为何当前未自动覆盖及潜在静态工具局限。
````

纯人工规则验收硬要求：
1. 必须完整包含 `检查对象：`、`判定条件：`、`提交证据：` 三项实质内容（禁止仅写“人工检查”四字敷衍）；
2. 禁止填写自动化 `验证入口`，禁止在附录映射表中伪造命令行或宣称自动化已覆盖；
3. 原有已接入自动化能力的基线规则（受 `REQUIRED_RULE_CAPABILITIES` 保护）禁止降级为纯 `人工评审`。

### 2.3 新增或修订规则的标准步骤

1. 在手册对应章节按上述契约新增或修订正式条款（复用现有领域前缀或经评审确立清晰新领域），确保所有技术结论核对官方文档、发布说明或固定工具链实测；自动化/混合规则必须填写 `- **自动化覆盖**：`；
2. 同步更新 [`docs/i18n/rules-en.json`](./docs/i18n/rules-en.json) 中该永久 ID 对应的英文 `title`、`summary`、`exception`（禁止复制等级/场景/验证方式等 SSOT 字段）；
   复核变更后按下文更新 `source_sha256`。
3. 若涉及自动化覆盖，同步补充/更新样板测试或诊断夹具，并在 `scripts/verify_lib/` 中接入真实能力（见第 3–4 节）；
4. 若新增或调整章节标题，同步更新手册第二节全书目录与 `README.md` 章节索引；
5. 运行 `python -B scripts/generate.py` 单源重新生成手册附录映射表、英文规则速查、`ai/AGENTS.md` 索引、`skills/modern-rust-guidelines/references/` 切片与 `site/guide/` 拆章页面；
6. 运行 `python -B scripts/generate.py --check`、`python -B scripts/verify.py --rules` 与 `python -B scripts/verify.py --list-rules --json` 验证零漂移、零错误与锚点完整。

### 2.4 永久 ID、翻译确认与派生文件归属

- 分配新 ID 时在 `scripts/verify_lib/__init__.py` 的 `ALLOCATED_IDS` 追加分配范围，保留原有编号及其技术职责。退役需先评审版本、替代条款和兼容承诺，在变更日志说明，再在 `RETIRED_RULE_IDS` 保留墓碑并同步检查历史契约和全部引用。不得回收编号。新增自动化规则还需登记 `REQUIRED_RULE_CAPABILITIES`，将必需测试身份与实际源文件绑定到 `required_cases.py`。
- `python -B scripts/generate.py --check` 遇到中文来源变更会列出对应 ID 和候选摘要。逐条对照标题、要求、例外、版本及验证边界，修订英文后只更新已复核条目的 `source_sha256`。等级和场景等元数据由生成器继承。摘要忽略换行、连续空白及章节位置，不验证翻译质量。常规生成不会代替译者确认。
- 首次建库可在根目录批量列出候选值，按复核清单逐条登记。以下命令只读。

```bash
python -B -c "from pathlib import Path; from scripts.verify_lib.manual import parse_manual_file; from scripts.verify_lib.generator import source_digest; print({r.rule_id: source_digest(r) for r in parse_manual_file(Path.cwd(), check_mapping_table=False).rules})"
```

`README.md`、`README_EN.md`、双语站点首页、中文手册和 `ai/AGENTS.md` 只替换指定成对标记间的内容。人工备注放在区块外，使用 UTF-8 无 BOM 与 LF。整份派生物由 `scripts/generated-files.json` 记录上次生成的路径与内容摘要。只有旧清单、摘要和生成标记都吻合的过期文件才可清理。遇到陌生文件、目录、冲突或标记损坏时先保留原件，核对来源，把应保留的更改合并到真正的源文件。不要靠改写归属摘要消除冲突。写入前先检查全计划，按文件原子替换，最后更新清单。若磁盘错误中断，按已写入清单逐项核对并复验。

---

## 3. 新增合规样板与接入自动化门禁

1. 在 `examples/<crate-name>/` 创建独立 crate 并加入根 `Cargo.toml` 的 `[workspace].members`，运行 `cargo +1.100.1 generate-lockfile` 同步 `Cargo.lock`。
2. 成员 `Cargo.toml` 必须显式继承根基线：`publish = false`、`edition.workspace = true`、`rust-version.workspace = true`、`license.workspace = true`、`[lints] workspace = true`；无 `unsafe` 需求的样板在 crate 根声明 `#![forbid(unsafe_code)]`。
3. 接入关键集成测试门禁的步骤：
   - 在 `scripts/verify_lib/__init__.py` 的 `REQUIRED_WORKSPACE_MEMBERS` 与 `REQUIRED_RUST_TEST_TARGETS` 登记新成员与目标（如确需验证 `--release` 构建差异，显式设置 `verify_release=True` 与 `release_capability`）；
   - 如需锁定某规则不得失去该自动化能力，在 `REQUIRED_RULE_CAPABILITIES` 中绑定最低能力集合；
   - 在 `scripts/verify_lib/repo_checks.py` 与 `scripts/tests/test_workspace_runner.py` 同步必需文件与元数据回归测试；
   - 保持 `1.100.1` 与 `1.85.0` 双工具链均能离线（`--locked`）通过全部单元、集成与文档测试。
4. 禁止编写恒真断言、依赖 `thread::sleep` 赌时序的并发测试，或引入高于 `MSRV 1.85.0` 的语法与标准库 API。

---

## 4. 新增预期失败夹具与诊断校验

1. 故意触发编译错误、Clippy 拒绝或语义违规的样例放在 `fixtures/` 独立子目录，**不得**纳入根 Workspace `members`，但须保留 `publish = false` 与 `.workspace = true` 继承。
2. 编译/Clippy 预期失败夹具须在目标行放置唯一标记（如 `// EXPECTED_DIAG: E0382`），配对提供合规对照正例，并在 `scripts/verify_lib/diagnostics.py` 与 `scripts/verify_lib/__init__.py`（`FIXTURE_PACKAGE_SPECS`、`DIAGNOSTIC_CAPABILITY_FIXTURES`）登记精确错误码、目标身份与 primary span 校验。
3. Clippy 反例必须在隔离沙箱中继承根 `[workspace.lints]` 真实触发，严禁在脚本中硬塞 `-D clippy::unwrap_used` 等额外标志冒充配置验证。

---

## 5. AI 与人工贡献共同纪律及自测要求

- 所有 AI 编程助手贡献本仓库时，必须严格遵守手册[第22章 AI 智能体协同编码专项规约](./%E7%8E%B0%E4%BB%A3%20Rust%20%E5%BC%80%E5%8F%91%E6%89%8B%E5%86%8C%EF%BC%88%E5%87%8C%E9%9C%84%E7%89%88%EF%BC%89.md#第22章-ai-智能体协同编码专项规约)与仓库根 [`AGENTS.md`](./AGENTS.md)：改码前实测工具链、绝不删测/削弱断言/放宽 lint/擅自提 MSRV、绝不虚构性能数据或复用过期测试结果。
- 修改解析器或校验器逻辑时，须在 `scripts/tests/` 同步补充正负向回归测试（严禁在测试中直接改坏原工作区文件）。
- 交付前串行运行完整验证：

```bash
python -B scripts/verify.py --self-tests
python -B scripts/verify.py
```

---

## 6. 文本格式、原创性与开源许可

- **编码与换行**：除 `.bat`/`.cmd` 外，全部文本文件采用 **UTF-8 无 BOM**、**LF 换行**且保留末尾换行符；公开文档与脚本不写入个人机器绝对路径。
- **原创与引用**：正文与代码均为原创，引用 Rust 官方文档、生态文档或 Microsoft Pragmatic Rust Guidelines 时须准确标注依据类别，不混淆企业参考与语言强制标准。
- **开源许可**：本项目正式采用 [Apache License 2.0](./LICENSE)（根目录 `LICENSE` 全文受 SHA-256 完整性保护）。本仓库**不计划**开发自研 IDE/RustRover/VS Code/Clippy 编译器插件。
