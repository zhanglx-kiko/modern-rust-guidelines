# 验证体系、门禁分工与未验证边界（`docs/verification.md`）

- **适用手册版本**：`0.1.0-dev`
- **基础工具链基线**：`Edition 2024` / `MSRV 1.85.0` / 固定开发链 `1.100.1` / `Cargo Resolver 3` / Python `3.11+` 标准库

---

## 1. 统一验证入口（`scripts/verify.py`）与阶段矩阵

所有涉及 Cargo `target/` 的检查必须**串行执行**，严禁并发共享同一编译输出目录或锁文件。

| 命令 / 参数 | 验证范围 | 依赖工具 | 默认全量是否包含 |
| --- | --- | --- | --- |
| `python -B scripts/verify.py` | 核心全量验证：`--rules` + `--generated` + `--configs` + `--workspace` + `--diagnostics` + `--self-tests` + `--msrv` | Python 3.11+、Rust `1.100.1`、`1.85.0`（**不依赖 Node**） | 是（默认组合） |
| `--list-rules` / `--list-rules --json` | 从中文主手册单源解析并导出全部规则元数据与统计 | Python 3.11+ | 独立导出模式 |
| `--rules` | 必需文件、UTF-8 无 BOM / LF 编码、规则结构与能力精确匹配、附录零漂移、Workspace/夹具配置、相对链接、独立 Skill 索引与派生同步 | Python 3.11+ | 是 |
| `--generated` | 严格只读核对 `scripts/generate.py` 派生的全部产物与中文主手册零漂移（含附录、英文速查、`ai/AGENTS.md`、Skill 切片与站点各章、双语首页统计、路由与归属清单） | Python 3.11+ | 是 |
| `--configs` | 静态校验 `configs/` 模板，并在独立临时消费 Cargo 工程中实测 `rustfmt --check`、`clippy` 合规通过与 `unwrap_used`/`expect_used` 精确拒绝 | Python 3.11+、Rust `1.100.1` | 是 |
| `--workspace` | 固定开发链 `1.100.1` 下根 Workspace 4 套纯标准库样板的 `metadata`、`fmt --check`、`check`、`clippy -D warnings`、`test --all-targets`、`test --doc`、`doc`、7 组必需集成测试目标非零真实执行（含 `quota-ledger` 双目标 `--release`）及 CLI 冒烟 | Python 3.11+、Rust `1.100.1` | 是 |
| `--diagnostics` | 在隔离沙箱中对 12 组正反例夹具运行 Cargo JSON 精确诊断校验（`E0382`/`E0502`/`E0515`/`E0597`/`clippy::unwrap_used`/`clippy::expect_used`）及共享业务契约反例 `bad_default_fallback` | Python 3.11+、Rust `1.100.1` | 是 |
| `--self-tests` | 基于 `unittest` 结构化结果运行全部 Python 验证器回归自测，拦截 0 测试、模块/类/父子测试跳过与静默异常 | Python 3.11+、Rust `1.100.1`、`1.85.0` | 是 |
| `--msrv` | 独立 MSRV `1.85.0` 工具链下根 Workspace `metadata`、`check`、`test --all-targets`、`test --doc` 与全部必需集成测试目标（含 `quota-ledger` 双目标 `--release`） | Python 3.11+、Rust `1.85.0` | 是 |
| `--ecosystem` | 隔离生态工作区 `ecosystem/Cargo.toml`（`async-lifecycle` on Tokio `1.54.2`、`serde-contract` on Serde `1.0.230`）在两套工具链执行 `check`、`test --all-targets`、`test --doc` 及指定包与目标。仅开发链执行 `fmt --check`、`clippy` 和 `doc --no-deps` | Python 3.11+、Rust `1.100.1`、`1.85.0` | 独立阶段 |
| `--site` | 构建 VitePress 文档站（`npm --prefix site run docs:build`）并执行 `site/scripts/verify-site.mjs` 校验全部 HTML 页面、内部 href、重复 ID、中英文规则锚点与构建后的 MiniSearch 索引 | Python 3.11+、Node `20+`、`npm` | 独立阶段 |

---

## 2. 六类验证方式的诚实边界

1. **编译诊断**：由 `scripts/verify_lib/diagnostics.py` 解析 Cargo `--message-format=json`，同时校验非零退出码、精确错误码、包/目标身份、primary span 源文件和行号，且拒绝任何非预期附加错误。
   - Windows 下，验证器对实际存在的绝对路径解析 8.3 短名，再核对清单、目标源码和主诊断位置。若指定的沙箱比仓库 `target/` 路径更长，源码保留在沙箱内，编译产物放入 `target/` 下本次创建的独立子目录，以缩短 MSVC 链接输入路径。
   - 多阶段夹具报告首个非零进程退出码。所有进程退出码均为零时，产物身份或业务契约校验仍可能失败。验收时同时核对夹具判定和各阶段详情。
   - 稳定版 `rustdoc`（实测 `1.85.0` 与 `1.100.1`）对 `` ```compile_fail,E0382 `` **不校验精确错误码**（精确错误码校验仅属 Nightly 不稳定能力），因此核心预期失败门禁一律使用 Cargo JSON。
2. **静态检查**：涵盖 `rustfmt --check`、继承根 `[workspace.lints]` 的 Clippy 精确诊断（不靠命令行硬塞 `-D clippy::unwrap_used`）、`configs/` 独立消费工程校验及 `cargo metadata` 对齐。
3. **运行期测试**：全部必需集成测试目标通过 `runner.py` 校验 Cargo `Running <path>` 身份横幅、libtest 行级与汇总计数一致及至少 1 条真实通过（拒绝零测试、跳过与必需用例缺失）；默认模式与 `--release` 模式能力严格分离，互不冒充。
4. **文档测试**：按包粒度（`rust_doctests:<pkg>` / `ecosystem_doctests:<pkg>`）登记能力，防止用不相关包的 `--doc` 顶替目标包。
5. **性能基准**：本仓库当前**未接入** Criterion 或任何基准门禁（覆盖为 0 条），任何规则均不得声明 `性能基准` 为已生效门禁。
6. **人工评审**：纯 `人工评审` 规则必须提供实质性的 `检查对象：`、`判定条件：`、`提交证据：`，校验器显式拒绝占位符（`TODO`/`TBD`/`待补充`）与虚假自动化/Miri/基准声明。

---

## 3. 从条款到执行证据

1. `manual.py` 解析验证入口。JSON 导出的 `command_capabilities` 表示该命令能调度的检查，区分工具链、工作区、包、目标、默认与 release 模式。导出本身不会运行这些测试。
2. `REQUIRED_RULE_CAPABILITIES` 只登记每条自动化或混合规则需要的证据。`verification_capabilities` 限于本条实际匹配的部分。例如 `RS-ERR-001` 只依赖重试配置契约、CLI 与错误回退反例。统一入口同时运行的借用诊断不能为它作证。
3. `runner.py` 根据 `required_cases.py` 的源文件、测试名及 doctest 项目名逐包复验，核对退出码、Cargo 横幅、libtest 明细和汇总。必需的文档示例必须来自对应的可执行围栏，`ignore`、`no_run`、`compile_fail` 不能替代它。`cargo doc` 只构建 API 文档。全工作区和定向复验有交集，统计时按工具链和模式去重。

根工作区仅 `quota-ledger` 的 `numeric-conversion` 与 `numeric-overflow` 在两条链上追加 release 复验。生态样板仅测试默认模式。`--self-tests` 在临时目录运行变异，并对手册的 `with_c_bytes` 做双链元数据编译与借用逃逸拒绝检查，不执行不安全指针操作。测试名称及输出能证明指定用例运行过，断言是否覆盖业务要求仍需评审。

`--configs` 在成员继承和独立 crate 两种场景检查 Cargo、Clippy 与 rustfmt。VS Code 设置只做键值和结构比对。`--rules` 检查 Skill 的本地链接、显式锚点、目标切片和永久 ID，`--self-tests` 另在仅复制 Skill 目录的环境中验证。

## 4. 生产站点与浏览器

在项目根目录依次执行。首次使用或升级 Playwright 后，若本机没有配套浏览器，在 `site` 下运行 `npx playwright install chromium`。CI 的站点任务另安装 Linux 系统依赖。

```bash
npm --prefix site ci
python -B scripts/verify.py --site
npm --prefix site run docs:browser
```

`--site` 会重新构建，再用 parse5 扫描全部 HTML、解析项目子路径和片段，并检查两个生产搜索索引。浏览器入口复用这次构建，启动仅监听回环地址的临时静态服务，检查序列化后的分词函数、逐字输入、跳转、语言切换、移动深色模式和浏览器错误，结束后关闭服务。两步使用相同的 `VITEPRESS_BASE`，默认 `/modern-rust-guidelines/`，覆盖时使用首尾均为 `/` 的站点路径。只验证站内链接，外部网站可用性需另查。

站点独立锁定 MiniSearch（与 VitePress 索引版本一致）、parse5（MIT）与 Playwright（Apache-2.0）。后两者只用于验证。维护成本包括浏览器下载、缓存、Linux 运行库和升级后的回归。升级 VitePress 时须复核默认主题 `VPNav` 的语言解析导入、索引文件名和序列化方式。锁文件完整性和许可证元数据不能替代安全审计。

## 5. 明确未接入或未验证事项（必须如实报告）

- **跨平台与架构**：本地 Windows x86_64 MSVC 验收不能替代 Linux、macOS、ARM64（弱内存序）或 32 位（`usize = 32-bit`）实机验证。
- 在 [GitHub Actions 的 Verify 工作流](https://github.com/zhanglx-kiko/modern-rust-guidelines/actions/workflows/verify.yml) 中按提交 SHA 核对 Linux x64、Windows MSVC x64、独立 MSRV、生态样板和文档站五项结果。工作流触发后，等待各作业结束再做验收。
- **桌面 GUI IDE 交互**：RustRover 与 VS Code 图形界面点击操作属于文档指引，未进行无头 GUI 自动化点击实测。
- **未接入工具与外部系统**：`Miri`、`Criterion`、`cargo-nextest`、真实 Web 框架（Axum/Actix）、真实关系型数据库驱动（SQLx/PostgreSQL）与原生 C 编译器 FFI 链接测试均未接入当前自动化门禁。
- **独立审核**：实施者自检不等于独立质量审核。
