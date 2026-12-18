# 独立生态验证工作区（`ecosystem/`）

本目录是独立于根目录纯标准库 Workspace 的 Cargo 工作区（拥有独立的 [`ecosystem/Cargo.toml`](./Cargo.toml) 与 [`ecosystem/Cargo.lock`](./Cargo.lock)，配套《现代 Rust 开发手册（凌霄版）》`v0.1.0-dev`），用于在**不污染根 `examples/` 零第三方依赖基线**的前提下，为手册中的代表性生态条款提供真实可编译、可测试的运行期契约验证。

## 依赖与基线清单

| 成员 Crate | 业务场景 | 直接生态依赖 | 许可证 | 声明 MSRV | 对应手册规则 |
| --- | --- | --- | --- | --- | --- |
| [`async-lifecycle`](./async-lifecycle/) | 有界异步队列、受控并发、`JoinHandle` detach vs `abort()`、虚拟时钟超时副作用与优雅关闭 | `tokio 1.54.2`（`rt`, `rt-multi-thread`, `sync`, `time`, `macros`；dev 增加 `test-util`） | `MIT` | `1.85` | `RS-ASYNC-004`、`RS-ASYNC-006`、`RS-ASYNC-008` |
| [`serde-contract`](./serde-contract/) | 严格配置 vs 兼容 API、真实三态 `PatchField<T>` 反序列化（缺失/`null`/显式值）与 `TryFrom` 领域校验（复用 `retry-config`） | `serde 1.0.230`（`derive`, `std`）、`serde_json 1.0.157`（`std`） | `MIT OR Apache-2.0` | `1.71` | `RS-SER-001` |

> **语义区分提醒**：本工作区演示的是 **Tokio 1.x 与 Serde 1.x 生态契约（`ECOSYSTEM`）**，不得将其表述为 Rust 核心语言保证（`LANG`）。本工作区采用与根仓库一致的 `Edition 2024`、`MSRV 1.85.0`、`resolver = "3"`、`Apache-2.0` 许可及 `unwrap_used = "deny"` / `expect_used = "deny"` Clippy 继承配置。

## 提交、关闭与结果

`try_submit` 在队列满时返回 `QueueFull`，被拒任务没有进入系统。有限批处理 `run_bounded_batch` 逐项等待通道容量，再关闭入口并等待监督者。它没有硬截止时间，调用者要为业务操作安排超时。两项容量都取 `1..=Semaphore::MAX_PERMITS`，后者也是本样板选用的并发上限。监督者只在 `JoinSet` 有空位时接收，满载时仍轮询取消和已完成任务。

成功入队即接受。排队和已派发但尚未轮询均未算启动。显式关闭消费 runner，只能执行一次。优雅关闭排空，取消关闭停止接收、计入排队取消、请求中止并逐个等待实际结果。取得汇总时必须满足 `accepted = succeeded + business_failed + panicked + cancelled`、`cancelled_before_start = accepted - started` 和 `active_at_shutdown = 0`。启动前取消已包含在取消总数内。业务失败与任务 panic 分开统计。监督者异常返回 `SupervisorPanicked` 或 `SupervisorCancelled`，无法提供可靠汇总。其 `JoinSet` 析构请求中止剩余任务，异常返回不保证它们已完成清理。

丢弃 runner、关闭 Future 或批处理 Future 会请求取消。监督者仍负责清理，前提是运行时继续运行。`Drop` 无法等待清理完成。需要确定终态就显式等待关闭。普通 Future 的析构、分离 `JoinHandle`、请求 `abort` 和收到 `JoinError` 含义不同。`timeout` 无法抢占不让出执行权的代码，已开始的 `spawn_blocking` 要协作退出。副作用可能已经发生，外部结果未知时须核验后再决定是否重试。

## 验证命令（从仓库根目录执行）

```bash
cargo +1.100.1 fmt --manifest-path ecosystem/Cargo.toml --all -- --check
cargo +1.100.1 check --manifest-path ecosystem/Cargo.toml --workspace --all-targets --locked
cargo +1.100.1 clippy --manifest-path ecosystem/Cargo.toml --workspace --all-targets --locked -- -D warnings
cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --workspace --all-targets --locked
cargo +1.100.1 test --manifest-path ecosystem/Cargo.toml --workspace --doc --locked

cargo +1.100.1 doc --manifest-path ecosystem/Cargo.toml --workspace --no-deps --locked

cargo +1.85.0 check --manifest-path ecosystem/Cargo.toml --workspace --all-targets --locked
cargo +1.85.0 test --manifest-path ecosystem/Cargo.toml --workspace --all-targets --locked
cargo +1.85.0 test --manifest-path ecosystem/Cargo.toml --workspace --doc --locked
```

也可通过统一校验入口运行：

```bash
python -B scripts/verify.py --ecosystem
```
