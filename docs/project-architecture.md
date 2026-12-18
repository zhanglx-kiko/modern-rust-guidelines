# 项目整体架构与后续派生交付路线

本文档说明《现代 Rust 开发手册（凌霄版）》（Modern Rust Guidelines，当前版本 `0.1.0-dev`）的单一事实源架构、验证体系、目录职责划分与后续多产物派生路线，确保后续演进（英文规则速查、下游 AI 指引、Agent Skill、IDE 接入配置与在线文档站）无需推倒重做。

---

## 1. 核心架构原则：单一事实源（SSOT）与可重建派生链路

本项目严格坚持 **“一份中文规范正文作为唯一事实源，其余结构化导出、英文速查、AI 模板、Skill 资料与文档站页面均为可验证或可重建派生产物”** 的治理模式，禁止手工维护两套互相漂移的完整规则库。

```text
现代 Rust 开发手册（凌霄版）.md（唯一事实源 SSOT）
        │
        ▼
结构化规则模型（scripts/verify_lib/manual.py -> RuleRecord）
        │
        ├──▶ 统一单源派生与漂移检查（scripts/generate.py）
        │      ├── 附录规则门禁映射表（内嵌回主手册 GENERATED 区块）
        │      ├── 英文规则速查（site/en/rule-reference.md <- docs/i18n/rules-en.json + SSOT）
        │      ├── 下游业务仓库 AI 速查索引（ai/AGENTS.md GENERATED 区块）
        │      ├── 项目内 Agent Skill 切片（skills/modern-rust-guidelines/references/*.md）
        │      └── VitePress 文档站各独立章节、附录与侧边栏（site/guide/*.md）
        │
        ├──▶ 仓库一致性与真实门禁验证器（scripts/verify.py）
        │      ├── --rules       结构、元数据、包级能力与附录精确一致性核对
        │      ├── --generated   只读核对所有派生文件与中文主手册零漂移
        │      ├── --configs     在独立消费 Cargo 工程中实测 Cargo、Clippy、rustfmt，静态检查 VS Code
        │      ├── --workspace   1.100.1 fmt / check / clippy / test / doc / 指定 release
        │      ├── --diagnostics Cargo JSON 精确错误码、目标身份、primary span 与语义契约
        │      ├── --self-tests  Python 校验器自身回归测试（拒绝空跑与模块/类/父级跳过）
        │      ├── --msrv        1.85.0 真实 MSRV check / test / 指定 release / doctest
        │      ├── --ecosystem   隔离生态工作区（Tokio / Serde）双工具链验证
        │      └── --site        VitePress 构建、内部链接、HTML 锚点与 MiniSearch 搜索校验
        │
        └──▶ 稳定机器可读字典导出（python -B scripts/verify.py --list-rules --json）
```

### 机器可读单源导出接口（当前已就绪）

运行 `python -B scripts/verify.py --list-rules --json` 可直接从中文手册实时提取完整、稳定的 JSON 规则字典，当前已稳定输出：

- 顶层元数据：`manual_version`、`rule_count`、`level_counts`、`verification_method_counts`、`manual_only_count`、`automated_or_hybrid_count`、`verification_method_overlap_note`；
- 逐条规则对象：`id`、`title`、`level`、`part`、`chapter`、`scenes`、`version_scope`、`version_scope_parsed`、`evidence`、`verification_methods`、`is_manual_only`、`verification_entries`、`manual_review_requirements`、`verification_capabilities`、`automation_boundary`、`line_number`。

生成器复用解析模块，生成规则索引、章节、语言路由和双语统计。`scripts/generated-files.json` 只记录整份生成文件的归属摘要。英文翻译保留逐条来源摘要，维护步骤见 [贡献指南](../CONTRIBUTING.md)。站点任务还在 Chromium 中验证生产构建的搜索和语言切换。

---

## 2. 仓库目录职责规划（现状 vs 后续阶段）

本仓库按需增量建置目录，**不为形式齐全提前创建空目录、`.gitkeep` 或空占位脚本**。下表明确每个目录的长期归属与当前交付状态：

| 目录 / 路径 | 当前状态 | 职责定位与核心边界 |
| --- | --- | --- |
| `现代 Rust 开发手册（凌霄版）.md` | **已交付初稿** | 全部正式规则正文、编号、等级、场景、依据、验证方式与手册版本的唯一事实源（SSOT）。 |
| `Cargo.toml` · `Cargo.lock` · `rust-toolchain.toml` · `rustfmt.toml` · `LICENSE` | **已交付** | 根虚拟 Workspace 基线（Edition `2024`、MSRV `1.85`、Resolver `3`、固定开发链 `1.100.1`、共享 `[workspace.lints]` 与 Apache License 2.0）。 |
| `examples/` | **已交付 4 套纯标准库样板** | 合规、可运行、可测试的零依赖工程样板（`retry-config`、`label-catalog`、`quota-ledger`、`state-gate`），纳入根 Workspace 接受双工具链、Clippy、测试与 doctest 验证。 |
| `ecosystem/` | **已交付 2 套隔离生态样板** | 独立 Workspace（[`ecosystem/Cargo.toml`](../ecosystem/Cargo.toml)），包含 `async-lifecycle`（Tokio `1.54.2`）与 `serde-contract`（Serde `1.0.230` / `serde_json 1.0.157`），双工具链（`1.100.1` + `1.85.0`）验证且不污染根纯标准库基线。 |
| `fixtures/` | **已交付 12 组正反例** | 独立隔离的编译失败（`E0382`/`E0502`/`E0515`/`E0597`）、Clippy 拒绝（`unwrap_used`/`expect_used`）、合规对照与语义反例夹具，不加入根 Workspace 成员列表。 |
| `configs/` | **已交付** | 面向下游项目的 Cargo Workspace lints、成员继承、单 crate、`rustfmt.toml`、Clippy 分层说明与 VS Code `rust-analyzer` 模板，`--configs` 在隔离工程实测 Cargo、Clippy 和 rustfmt，编辑器设置只做静态检查。 |
| `scripts/` | **已交付** | 基于 Python 3.11+ 标准库的单源解析器、统一派生器（`generate.py`）、配置模板验证器、Workspace/MSRV/Ecosystem 调度器、Cargo JSON 精确诊断器、可靠自测运行器及 `scripts/tests/` 回归套件。 |
| `docs/` | **已交付** | 存放版本策略（`version-policy.md`）、架构说明（`project-architecture.md`）、IDE 接入指南（`ide-integration.md`）、验证体系说明（`verification.md`）与英文词条翻译资源（`i18n/rules-en.json`）。 |
| `ai/` | **已交付** | 面向下游业务/公共库 Rust 仓库的可复用 AI 协同指引模板 [`ai/AGENTS.md`](../ai/AGENTS.md)（含单源派生规则速查索引），与根仓维护规则严格隔离。 |
| `skills/modern-rust-guidelines/` | **已交付（项目内分发）** | 项目内 Agent Skill（`SKILL.md` + 总索引与按篇派生的参考切片覆盖全部规则），不自动安装到用户全局目录。 |
| `site/` | **已交付并经本地构建搜索验证** | 中英双语 VitePress 文档站（中文章节 + 英文规则速查 + 自定义 Rust/中英文 MiniSearch 分词器与构建后锚点/搜索校验脚本）。 |
| `.github/workflows/` | **已交付（待推送后线上实测）** | GitHub Actions 自动化验证流水线（Linux/Windows 开发链、独立 MSRV 1.85.0、生态专题、VitePress 站点构建与搜索校验）。 |

> **明确不开发的范围**：本项目**不开发**自研 IntelliJ IDEA / RustRover 插件、自研 VS Code 扩展或自研 Clippy 编译器插件，而是依托标准 Cargo Workspace lints、Clippy、`rustfmt`、`rust-analyzer`、RustRover 原生集成、命令行校验器与 CI 流水线形成工程闭环。

---

## 3. 验证能力分层与诚实度约束

1. **六类正式验证方式**：`编译诊断`、`静态检查`、`运行期测试`、`文档测试`、`性能基准`（当前未接入，校验器禁止任何规则声明）、`人工评审`（纯人工规则必须给出 `检查对象：`、`判定条件：`、`提交证据：`，且禁止伪造自动化能力）。
2. **禁止统计混淆**：
   - 单条规则可组合多种验证方式，各方式覆盖数量存在重叠，报告中严禁简单相加；
   - `--rules` 结构解析通过仅证明文档格式、元数据与引用完整，**绝不等于**全部规则都已实现自动化行为验证；
   - 统一入口 `--workspace` 仅声明 `runner.py` 实际调度的目标与构建模式（例如仅对 `verify_release=True` 的数值测试目标声明 release 能力）。
3. **既有基线防退化**：已接入编译诊断、Clippy 或业务测试的规则受 `REQUIRED_RULE_CAPABILITIES` 保护，不得降级为纯人工评审，不得通过删测试、削弱断言、全员忽略或提升 MSRV 制造通过。

---

## 4. 后续分阶段演进路线

| 阶段方向 | 核心目标 | 验收前提 |
| --- | --- | --- |
| **独立审核与集中精修** | 由独立审核者复核全书规则、全部样板、生成器与文档站，收敛审校反馈 | 独立复审通过且全量回归零退化 |
| **更多未接入专项扩展（按需）** | 按需在隔离工作区评估 Web 服务、数据库事务、原生 C FFI、Miri 与 Criterion 基准专项 | 保持基础标准库样板零外部依赖与 MSRV `1.85.0` 洁净 |
| **跨平台与正式发布准备** | 完成推送授权后的 Linux/Windows 线上 GitHub Actions 实测、桌面 IDE 实机复核及 `1.0.0` 正式版发布评审 | 全平台线上 CI 绿灯且经维护者正式授权 |
