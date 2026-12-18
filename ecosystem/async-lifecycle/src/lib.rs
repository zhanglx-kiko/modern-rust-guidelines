#![forbid(unsafe_code)]

//! Isolated Tokio ecosystem sample demonstrating bounded async queues, controlled concurrency,
//! task handle collection, explicit cancellation vs detach, timeout side-effect boundaries,
//! panic observation (`JoinError`), and graceful shutdown.
//!
//! # Ecosystem Scope
//!
//! This crate lives in the isolated `ecosystem/` Cargo workspace so the root `examples/`
//! workspace remains 100% pure-stdlib with zero third-party dependencies. Behavioral guarantees
//! below describe **Tokio 1.x ecosystem contracts** (`ECOSYSTEM`), not Rust core language rules.
//!
//! # Examples
//!
//! ```
//! use async_lifecycle::{JobSpec, RunnerConfig, run_bounded_batch};
//!
//! let rt = tokio::runtime::Builder::new_current_thread()
//!     .enable_all()
//!     .build();
//! assert!(rt.is_ok());
//! if let Ok(rt) = rt {
//!     let summary = rt.block_on(async {
//!         let cfg = RunnerConfig::new(4, 2)?;
//!         let jobs = vec![JobSpec::succeed(1), JobSpec::fail_business(2, "invalid payload")];
//!         run_bounded_batch(cfg, jobs).await
//!     });
//!     assert!(summary.is_ok());
//!     if let Ok(s) = summary {
//!         assert_eq!(s.succeeded, 1);
//!         assert_eq!(s.business_failed, 1);
//!         assert_eq!(s.panicked, 0);
//!         assert_eq!(s.active_at_shutdown, 0);
//!     }
//! }
//! ```

use std::error::Error;
use std::fmt;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Duration;

use tokio::sync::{Barrier, Notify, Semaphore, mpsc};
use tokio::task::JoinSet;

/// Configuration for [`BoundedJobRunner`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RunnerConfig {
    queue_capacity: usize,
    max_concurrency: usize,
}

impl RunnerConfig {
    /// Creates a validated configuration with both limits in `1..=Semaphore::MAX_PERMITS`.
    pub const fn new(queue_capacity: usize, max_concurrency: usize) -> Result<Self, RunnerError> {
        if queue_capacity == 0
            || max_concurrency == 0
            || queue_capacity > Semaphore::MAX_PERMITS
            || max_concurrency > Semaphore::MAX_PERMITS
        {
            return Err(RunnerError::InvalidConfig);
        }
        Ok(Self {
            queue_capacity,
            max_concurrency,
        })
    }

    /// Returns the bounded channel capacity.
    pub const fn queue_capacity(self) -> usize {
        self.queue_capacity
    }

    /// Returns the maximum concurrent in-flight worker tasks.
    pub const fn max_concurrency(self) -> usize {
        self.max_concurrency
    }
}

/// Typed operational errors for [`BoundedJobRunner`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum RunnerError {
    /// Queue capacity or concurrency limit was outside `1..=Semaphore::MAX_PERMITS`.
    InvalidConfig,
    /// Bounded submission queue is currently full (backpressure).
    QueueFull,
    /// Runner is shutting down and no longer accepts new jobs.
    ShuttingDown,
    /// Timed out waiting for a task or shutdown deadline.
    TimedOut,
    /// The runtime cancelled the supervisor before it could reconcile.
    SupervisorCancelled,
    /// A supervisor panic invalidated the summary (distinct from worker panics).
    SupervisorPanicked,
}

impl fmt::Display for RunnerError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::InvalidConfig => f.write_str(
                "queue_capacity and max_concurrency must be in 1..=Semaphore::MAX_PERMITS",
            ),
            Self::QueueFull => f.write_str("bounded job queue is full (backpressure applied)"),
            Self::ShuttingDown => f.write_str("job runner is shutting down"),
            Self::TimedOut => f.write_str("async operation timed out"),
            Self::SupervisorCancelled => f.write_str("supervisor cancelled"),
            Self::SupervisorPanicked => f.write_str("supervisor panicked"),
        }
    }
}

impl Error for RunnerError {}

/// Domain business failure returned by an individual job.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JobBusinessError {
    pub job_id: u64,
    pub reason: String,
}

impl fmt::Display for JobBusinessError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "job {} failed: {}", self.job_id, self.reason)
    }
}

impl Error for JobBusinessError {}

/// Job behavior descriptor used for deterministic async lifecycle verification.
#[derive(Debug, Clone)]
pub enum JobAction {
    /// Completes successfully after optionally recording a side-effect counter increment.
    Succeed,
    /// Returns a recoverable business error.
    BusinessFail(String),
    /// Triggers an unexpected panic inside the worker task (observed via `JoinError::is_panic`).
    Panic(String),
    /// Synchronizes on a shared barrier (for deterministic concurrency/peak tests) then succeeds.
    SyncThenSucceed(Arc<Barrier>),
    /// Records an external side effect, notifies caller, then waits on a completion gate or delay.
    SideEffectThenWait {
        side_effects: Arc<AtomicUsize>,
        started: Arc<Notify>,
        wait_duration: Duration,
    },
}

/// One submitted job specification.
#[derive(Debug, Clone)]
pub struct JobSpec {
    pub id: u64,
    pub action: JobAction,
}

impl JobSpec {
    /// Convenience constructor for a succeeding job.
    pub const fn succeed(id: u64) -> Self {
        Self {
            id,
            action: JobAction::Succeed,
        }
    }

    /// Convenience constructor for a recoverable business error job.
    pub fn fail_business(id: u64, reason: impl Into<String>) -> Self {
        Self {
            id,
            action: JobAction::BusinessFail(reason.into()),
        }
    }

    /// Convenience constructor for a panicking worker job.
    pub fn panic_task(id: u64, msg: impl Into<String>) -> Self {
        Self {
            id,
            action: JobAction::Panic(msg.into()),
        }
    }
}

/// Final reconciled summary produced after all accepted jobs have a terminal outcome.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct ShutdownSummary {
    /// Successful submissions, including jobs discarded from the queue.
    pub accepted: usize,
    /// Workers polled at least once.
    pub started: usize,
    /// Subset of `cancelled` never polled (queued or aborted before first poll).
    pub cancelled_before_start: usize,
    pub succeeded: usize,
    pub business_failed: usize,
    pub panicked: usize,
    /// Includes cancellation both before and after first poll.
    pub cancelled: usize,
    pub peak_in_flight: usize,
    pub active_at_shutdown: usize,
}

/// Runs at most the configured number of workers. Dropping the runner requests
/// cancellation. Await a shutdown method to observe completion and all outcomes.
/// A supervisor failure drops its JoinSet (abort requested, no teardown guarantee).
pub struct BoundedJobRunner {
    tx: Option<mpsc::Sender<JobSpec>>,
    supervisor: tokio::task::JoinHandle<ShutdownSummary>,
    in_flight: Arc<AtomicUsize>,
    peak_in_flight: Arc<AtomicUsize>,
    cancel_notify: Arc<Notify>,
}

impl BoundedJobRunner {
    /// Spawns a bounded job runner inside the active Tokio runtime.
    pub fn spawn(config: RunnerConfig) -> Self {
        let (tx, mut rx) = mpsc::channel::<JobSpec>(config.queue_capacity);
        let in_flight = Arc::new(AtomicUsize::new(0));
        let peak_in_flight = Arc::new(AtomicUsize::new(0));
        let cancel_notify = Arc::new(Notify::new());
        let active = in_flight.clone();
        let peak = peak_in_flight.clone();
        let cancel = cancel_notify.clone();
        let supervisor = tokio::spawn(async move {
            let mut tasks = JoinSet::new();
            let mut summary = ShutdownSummary::default();
            let started = Arc::new(AtomicUsize::new(0));
            let mut receiving = true;
            while receiving || !tasks.is_empty() {
                tokio::select! {
                    biased;
                    () = cancel.notified() => {
                        rx.close();
                        tasks.abort_all();
                        // The sole sender is private. No permits escape to third parties.
                        while rx.recv().await.is_some() {
                            summary.accepted += 1;
                            summary.cancelled += 1;
                        }
                        while let Some(joined) = tasks.join_next().await {
                            summary.record(joined);
                        }
                        break;
                    }
                    Some(joined) = tasks.join_next(), if !tasks.is_empty() => summary.record(joined),
                    // A slot is reserved by spawning synchronously. Neither a pending
                    // receive nor waiting for a free slot blocks the cancellation arm.
                    job = rx.recv(), if receiving && tasks.len() < config.max_concurrency => {
                        let Some(job) = job else {
                            receiving = false;
                            continue;
                        };
                        summary.accepted += 1;
                        let active = active.clone();
                        let peak = peak.clone();
                        let started = started.clone();
                        tasks.spawn(async move {
                            started.fetch_add(1, Ordering::Relaxed);
                            let now = active.fetch_add(1, Ordering::AcqRel) + 1;
                            let _guard = InFlightGuard(active);
                            peak.fetch_max(now, Ordering::AcqRel);
                            execute_job(job).await
                        });
                    }
                }
            }
            summary.started = started.load(Ordering::Acquire);
            summary.cancelled_before_start = summary.accepted - summary.started;
            summary.peak_in_flight = peak.load(Ordering::Acquire);
            summary.active_at_shutdown = active.load(Ordering::Acquire);
            summary
        });

        Self {
            tx: Some(tx),
            supervisor,
            in_flight,
            peak_in_flight,
            cancel_notify,
        }
    }

    /// Attempts to enqueue a job immediately without waiting, enforcing explicit backpressure.
    pub fn try_submit(&self, job: JobSpec) -> Result<(), RunnerError> {
        let Some(ref tx) = self.tx else {
            return Err(RunnerError::ShuttingDown);
        };
        tx.try_send(job).map_err(|err| match err {
            mpsc::error::TrySendError::Full(_) => RunnerError::QueueFull,
            mpsc::error::TrySendError::Closed(_) => RunnerError::ShuttingDown,
        })
    }

    /// Returns currently active in-flight worker count.
    pub fn in_flight(&self) -> usize {
        self.in_flight.load(Ordering::Acquire)
    }

    /// Returns peak concurrent workers observed so far.
    pub fn peak_in_flight(&self) -> usize {
        self.peak_in_flight.load(Ordering::Acquire)
    }

    /// Stops accepting new jobs, drains already-queued and in-flight jobs, and awaits the supervisor.
    pub async fn shutdown_graceful(mut self) -> Result<ShutdownSummary, RunnerError> {
        // Dropping the sender closes the channel cleanly so the supervisor drains queued work.
        self.tx.take();
        self.finish().await
    }

    /// Triggers explicit cancellation of queued/in-flight tasks and awaits full task teardown.
    pub async fn shutdown_cancel(mut self) -> Result<ShutdownSummary, RunnerError> {
        self.cancel_notify.notify_one();
        self.tx.take();
        self.finish().await
    }

    async fn finish(&mut self) -> Result<ShutdownSummary, RunnerError> {
        (&mut self.supervisor).await.map_err(|err| {
            if err.is_panic() {
                RunnerError::SupervisorPanicked
            } else {
                RunnerError::SupervisorCancelled
            }
        })
    }
}

impl Drop for BoundedJobRunner {
    fn drop(&mut self) {
        // Also runs if a caller drops a pending shutdown or batch future. The
        // supervisor owns cleanup while the runtime lives. Drop cannot await it.
        self.cancel_notify.notify_one();
    }
}

struct InFlightGuard(Arc<AtomicUsize>);
impl Drop for InFlightGuard {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::AcqRel);
    }
}

impl ShutdownSummary {
    fn record(&mut self, joined: Result<Result<u64, JobBusinessError>, tokio::task::JoinError>) {
        match joined {
            Ok(Ok(_)) => self.succeeded += 1,
            Ok(Err(_)) => self.business_failed += 1,
            Err(err) if err.is_cancelled() => self.cancelled += 1,
            Err(_) => self.panicked += 1,
        }
    }
}

async fn execute_job(job: JobSpec) -> Result<u64, JobBusinessError> {
    match job.action {
        JobAction::Succeed => Ok(job.id),
        JobAction::BusinessFail(reason) => Err(JobBusinessError {
            job_id: job.id,
            reason,
        }),
        JobAction::Panic(msg) => panic!("simulated worker panic for job {}: {msg}", job.id),
        JobAction::SyncThenSucceed(barrier) => {
            barrier.wait().await;
            Ok(job.id)
        }
        JobAction::SideEffectThenWait {
            side_effects,
            started,
            wait_duration,
        } => {
            side_effects.fetch_add(1, Ordering::AcqRel);
            started.notify_one();
            tokio::time::sleep(wait_duration).await;
            Ok(job.id)
        }
    }
}

/// Runs a finite batch of jobs through [`BoundedJobRunner`] and returns the reconciled shutdown summary.
pub async fn run_bounded_batch(
    config: RunnerConfig,
    jobs: Vec<JobSpec>,
) -> Result<ShutdownSummary, RunnerError> {
    let mut runner = BoundedJobRunner::spawn(config);
    for job in jobs {
        // Wait for capacity. If the receiver vanished, observe its actual exit.
        let Some(tx) = &runner.tx else {
            return Err(RunnerError::ShuttingDown);
        };
        if tx.send(job).await.is_err() {
            runner.finish().await?;
            return Err(RunnerError::ShuttingDown);
        }
    }
    runner.shutdown_graceful().await
}

/// Runs an operation with a cooperative Tokio timeout, returning [`RunnerError::TimedOut`] if elapsed.
///
/// A non-yielding poll may finish late without an error. Dropping a JoinHandle
/// detaches the task. Abort and await it explicitly when cancellation is required.
/// A running spawn_blocking closure cannot be aborted.
/// Returning `Err(RunnerError::TimedOut)` drops the inner owned future, which does **not** undo any external side effect already executed prior to timeout.
pub async fn run_with_timeout<F, T>(duration: Duration, fut: F) -> Result<T, RunnerError>
where
    F: std::future::Future<Output = T>,
{
    tokio::time::timeout(duration, fut)
        .await
        .map_err(|_| RunnerError::TimedOut)
}

#[cfg(test)]
mod tests {
    use super::{BoundedJobRunner, RunnerConfig, RunnerError};

    #[tokio::test(start_paused = true)]
    async fn supervisor_failures_are_distinct() -> Result<(), RunnerError> {
        let config = RunnerConfig::new(1, 1)?;
        let mut runner = BoundedJobRunner::spawn(config);
        runner.supervisor.abort();
        assert_eq!(runner.finish().await, Err(RunnerError::SupervisorCancelled));
        runner.supervisor = tokio::spawn(async { panic!("simulated supervisor failure") });
        assert_eq!(
            runner.shutdown_cancel().await,
            Err(RunnerError::SupervisorPanicked)
        );
        Ok(())
    }

    #[test]
    fn zero_queue_or_concurrency_config_is_rejected() {
        assert_eq!(RunnerConfig::new(0, 1), Err(RunnerError::InvalidConfig));
        assert_eq!(RunnerConfig::new(1, 0), Err(RunnerError::InvalidConfig));
        assert!(RunnerConfig::new(2, 2).is_ok());
    }
}
