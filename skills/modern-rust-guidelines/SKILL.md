---
name: modern-rust-guidelines
description: Apply Modern Rust Guidelines (Lingxiao Edition) when writing, reviewing, debugging, or refactoring Rust code, Cargo workspaces, Clippy/rustfmt configs, error handling, numeric safety, ownership/lifetimes, concurrency/async lifecycles, Serde/DB/Web boundaries, or Unsafe/FFI contracts.
---

# Modern Rust Guidelines (Lingxiao Edition)

Use this skill to apply the **Modern Rust Guidelines (Lingxiao Edition)** (`0.1.0-dev`) consistently during Rust coding, code review, refactoring, and verification.

## Preflight

Check repository instructions, local changes, toolchains, features, targets and the authorized scope first. Resolve an ID through the [rule index](./references/00-rule-index.md), then read its requirements and exceptions. Paths and verification commands in the slices describe the upstream manual repository. In a downstream crate use its own equivalent tests and report gaps. The upstream scripts and fixtures need not exist locally.

For a bounded runner, observe every accepted outcome, keep cancellation responsive under saturation and join aborted tasks. Drop cannot await cleanup. A running blocking operation may need cooperative shutdown. Keep bytes behind an ordinary shared slice immutable for its borrow, including reentrant callbacks.

## Authoritative Scope & Honesty Boundary

- **Chinese SSOT**: All formal rules (`RS-<DOMAIN>-<NNN>`), levels (`【强制】`/`【推荐】`/`【参考】`), scenes, version scopes, and verification boundaries originate from the Chinese manual and are mirrored deterministically into [`references/`](./references/00-rule-index.md).
- **What AI review does NOT prove**: Reading rules or passing static checks never proves `unsafe` soundness, deadlock freedom, weak-memory (ARM64) ordering correctness, or unmeasured performance gains. Always combine rule application with real compiler/Clippy/test execution and report unverified items honestly.
- **No custom IDE/Clippy plugins**: Rely on standard `cargo`, `clippy`, `rustfmt`, RustRover, and VS Code `rust-analyzer`.

## Standard Execution Workflow

### Step 1: Probe Real Engineering Baseline Before Editing
1. Inspect root and target `Cargo.toml`, `rust-toolchain.toml`, `rustfmt.toml`, `Cargo.lock`, and `git status`.
2. Verify actual `rustc -Vv`, `cargo -V`, `cargo clippy -V`, `rustfmt --version`, Edition, MSRV (`rust-version`), active Features, and target triple.
3. Never infer fixed versions from the `stable` alias; never assume `Edition 2024` grants post-MSRV standard library APIs.

### Step 2: Classify Scope & Conflict Priority
Determine applicable scenes (`APP`, `LIB`, `INFRA`, `TEST`, `EXAMPLE`). Resolve rule tensions strictly in order:
1. Rust memory soundness & language validity;
2. Business correctness, permissions, data integrity & side-effect contracts;
3. Public API, wire protocol, MSRV & platform compatibility;
4. Other mandatory (`【强制】`) rules;
5. Recommended (`【推荐】`) rules;
6. Reference (`【参考】`) guidance & local style preferences.

### Step 3: Load Only the Relevant Reference Slice(s)
Use progressive disclosure — consult [`references/00-rule-index.md`](./references/00-rule-index.md) to look up any rule ID, or open only the topic slices relevant to the current task:

| Task Focus | Reference File | Rules Covered |
| --- | --- | --- |
| Quick lookup of all rule IDs | [`references/00-rule-index.md`](./references/00-rule-index.md) | All rules (`RS-*`) |
| Naming, formatting, modules, numerics, ownership, strings, collections, iterators | [`references/01-core-coding.md`](./references/01-core-coding.md) | Ch 1–4 (`RS-FMT-*`, `RS-MOD-*`, `RS-NUM-*`, `RS-OWN-*`, `RS-STR-*`, `RS-COL-*`, `RS-ITER-*`) |
| Structs/enums, `#[non_exhaustive]`, traits/generics, `Option`/`Result`/`panic` | [`references/02-types-traits-errors.md`](./references/02-types-traits-errors.md) | Ch 5–7 (`RS-TYPE-*`, `RS-TRAIT-*`, `RS-ERR-*`) |
| Smart pointers, `Cell`/`RefCell`, RAII/`Drop`, layout & allocation | [`references/03-memory-resources.md`](./references/03-memory-resources.md) | Ch 8–9 (`RS-RES-*`, `RS-MEM-*`) |
| Threads, `Send`/`Sync`, locks, atomics, Tokio/async lifecycle, cancellation, retries, backpressure | [`references/04-concurrency-async.md`](./references/04-concurrency-async.md) | Ch 10–12 (`RS-CON-*`, `RS-ASYNC-*`) |
| Unsafe Rust, soundness, Miri boundaries, FFI/ABI, declarative & proc macros, `build.rs` | [`references/05-unsafe-ffi-macros.md`](./references/05-unsafe-ffi-macros.md) | Ch 13–15 (`RS-UNSAFE-*`, `RS-FFI-*`, `RS-MACRO-*`) |
| Public APIs, error representation, SemVer, MSRV, Cargo Workspaces, lints, Features, dependencies | [`references/06-api-cargo-governance.md`](./references/06-api-cargo-governance.md) | Ch 16–17 (`RS-API-*`, `RS-CARGO-*`) |
| Web ingress, Serde contracts, DB pools/transactions, observability/redaction, performance, testing | [`references/07-enterprise-testing.md`](./references/07-enterprise-testing.md) | Ch 18–21 (`RS-WEB-*`, `RS-SER-*`, `RS-DB-*`, `RS-OBS-*`, `RS-PERF-*`, `RS-TEST-*`) |
| AI coding anti-patterns, guardrails, verification honesty & authorization boundaries | [`references/08-ai-collaboration.md`](./references/08-ai-collaboration.md) | Ch 22 (`RS-AGT-001`–`012`) |

### Step 4: Enforce High-Signal Guardrails During Coding / Review
- **Never** silence `clippy::unwrap_used` / `expect_used` by converting failures to `unwrap_or_default()`, `else { panic!() }`, raw indexing (`slice[0]`, `&s[..n]`), or unvalidated `as` narrowing (`RS-ERR-001`, `RS-AGT-001`, `RS-AGT-005`).
- **Never** pile on `.clone()`, `Arc<Mutex<T>>`, `RefCell`, `'static`, `Box::leak`, or `unsafe` merely to dodge borrow/lifetime errors (`RS-AGT-003`, `RS-AGT-004`, `RS-AGT-006`).
- **Never** hold sync `MutexGuard` across `.await`, mistake `drop(JoinHandle)` for task cancellation, treat timeouts as remote non-execution, or synchronize concurrent tests with `thread::sleep` (`RS-CON-004`, `RS-ASYNC-003`–`008`, `RS-AGT-009`).
- **Never** weaken lints, drop `[lints] workspace = true`, delete failing tests, weaken assertions, silently bump MSRV, add unrequested dependencies, or fabricate performance numbers (`RS-PERF-003`, `RS-TEST-003`, `RS-AGT-007`, `RS-AGT-008`, `RS-AGT-011`).

### Step 5: Verify Serially & Report Four-Way Status
Run appropriate checks serially against the target repository (`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test --all-targets`, `cargo test --doc`, plus `--release` / MSRV checks when applicable). Report **Passed**, **Failed**, **Unverified**, and **Not Applicable** with exact commands, toolchain versions, exit codes, and real counts; respect Git and publishing authorization boundaries (`RS-AGT-012`).
