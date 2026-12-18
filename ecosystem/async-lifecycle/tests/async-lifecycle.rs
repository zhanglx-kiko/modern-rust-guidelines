#![forbid(unsafe_code)]

use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::time::Duration;

use async_lifecycle::{
    BoundedJobRunner, JobAction, JobSpec, RunnerConfig, RunnerError, run_with_timeout,
};
use tokio::sync::{Barrier, Notify, oneshot};

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn bounded_concurrency_and_mixed_outcomes_reconcile_on_graceful_shutdown() {
    let cfg = match RunnerConfig::new(8, 2) {
        Ok(c) => c,
        Err(e) => panic!("valid config failed: {e}"),
    };
    let runner = BoundedJobRunner::spawn(cfg);
    let sync_barrier = Arc::new(Barrier::new(2));

    assert_eq!(
        runner.try_submit(JobSpec {
            id: 1,
            action: JobAction::SyncThenSucceed(Arc::clone(&sync_barrier)),
        }),
        Ok(())
    );
    assert_eq!(
        runner.try_submit(JobSpec {
            id: 2,
            action: JobAction::SyncThenSucceed(Arc::clone(&sync_barrier)),
        }),
        Ok(())
    );
    assert_eq!(runner.try_submit(JobSpec::succeed(3)), Ok(()));
    assert_eq!(
        runner.try_submit(JobSpec::fail_business(4, "quota exceeded")),
        Ok(())
    );
    assert_eq!(
        runner.try_submit(JobSpec::panic_task(5, "unexpected bug")),
        Ok(())
    );

    let summary = match bounded(runner.shutdown_graceful()).await {
        Ok(s) => s,
        Err(e) => panic!("graceful shutdown failed: {e}"),
    };

    assert_eq!(summary.succeeded, 3);
    assert_eq!(summary.business_failed, 1);
    assert_eq!(summary.panicked, 1);
    assert_eq!(summary.cancelled, 0);
    assert_eq!(summary.peak_in_flight, 2);
    assert_eq!(summary.active_at_shutdown, 0);
}

#[tokio::test(start_paused = true)]
async fn bounded_queue_applies_backpressure_with_queue_full() {
    let cfg = match RunnerConfig::new(1, 1) {
        Ok(c) => c,
        Err(e) => panic!("valid config failed: {e}"),
    };
    let runner = BoundedJobRunner::spawn(cfg);

    let started = Arc::new(Notify::new());
    assert_eq!(runner.try_submit(parked(&started, &Arc::default())), Ok(()));
    bounded(started.notified()).await;

    // Queue capacity is 1: job 2 fills the channel buffer, job 3 hits QueueFull backpressure.
    assert_eq!(runner.try_submit(JobSpec::succeed(2)), Ok(()));
    assert_eq!(
        runner.try_submit(JobSpec::succeed(3)),
        Err(RunnerError::QueueFull)
    );

    let summary =
        match tokio::time::timeout(Duration::from_secs(65), runner.shutdown_graceful()).await {
            Ok(Ok(s)) => s,
            other => panic!("shutdown failed: {other:?}"),
        };
    assert_eq!(summary.accepted, 2);
    assert_eq!(summary.started, 2);
    assert_eq!(summary.succeeded, 2);
    assert_eq!(summary.active_at_shutdown, 0);
}

#[tokio::test(flavor = "current_thread")]
async fn dropping_join_handle_detaches_task_rather_than_cancelling_it() {
    // Demonstrates RS-ASYNC-004: dropping Tokio JoinHandle detaches the task; it keeps running.
    let side_effects = Arc::new(AtomicUsize::new(0));
    let (done_tx, done_rx) = oneshot::channel::<()>();

    let se = Arc::clone(&side_effects);
    let handle = tokio::spawn(async move {
        tokio::task::yield_now().await;
        se.fetch_add(1, Ordering::AcqRel);
        let _ = done_tx.send(());
    });

    // Dropping the JoinHandle does NOT cancel the spawned task!
    drop(handle);

    assert!(bounded(done_rx).await.is_ok());
    assert_eq!(side_effects.load(Ordering::Acquire), 1);
}

#[tokio::test(flavor = "current_thread")]
async fn abort_handle_cancels_pending_task_and_handles_abort_vs_completion_race() {
    // 1. Explicit AbortHandle cancels a parked task and releases its RAII resource guard.
    let released = Arc::new(AtomicUsize::new(0));
    let started = Arc::new(Notify::new());
    let parked = Arc::new(Notify::new());

    struct DropCounter(Arc<AtomicUsize>);
    impl Drop for DropCounter {
        fn drop(&mut self) {
            self.0.fetch_add(1, Ordering::AcqRel);
        }
    }

    let r = Arc::clone(&released);
    let s = Arc::clone(&started);
    let p = Arc::clone(&parked);
    let handle = tokio::spawn(async move {
        let _guard = DropCounter(r);
        s.notify_one();
        p.notified().await;
    });
    let abort_handle = handle.abort_handle();

    bounded(started.notified()).await;
    abort_handle.abort();

    let join_res = bounded(handle).await;
    assert!(join_res.is_err());
    if let Err(err) = join_res {
        assert!(err.is_cancelled());
    }
    assert_eq!(released.load(Ordering::Acquire), 1);

    // 2. Abort may race with completion. Accept either observable outcome.
    let done_handle = tokio::spawn(async { 42u64 });
    done_handle.abort();
    match bounded(done_handle).await {
        Ok(val) => assert_eq!(val, 42),
        Err(err) => assert!(err.is_cancelled()),
    }
}

#[tokio::test(flavor = "current_thread", start_paused = true)]
async fn timeout_does_not_prove_remote_side_effect_never_happened() {
    // Deterministic virtual clock (`start_paused = true`): ZERO wall-clock sleep!
    let side_effects = Arc::new(AtomicUsize::new(0));
    let started = Arc::new(Notify::new());

    let se = Arc::clone(&side_effects);
    let st = Arc::clone(&started);
    let res = run_with_timeout(Duration::from_secs(1), async move {
        // Remote/external side effect executes BEFORE waiting for slow acknowledgement.
        se.fetch_add(1, Ordering::AcqRel);
        st.notify_one();
        tokio::time::sleep(Duration::from_secs(10)).await;
        "acked"
    })
    .await;

    assert_eq!(res, Err(RunnerError::TimedOut));
    // Crucial RS-ASYNC-006 proof: caller timed out, yet the side effect ALREADY occurred!
    assert_eq!(side_effects.load(Ordering::Acquire), 1);
}

#[tokio::test(flavor = "current_thread", start_paused = true)]
async fn explicit_cancel_shutdown_aborts_parked_workers_and_releases_resources() {
    let cfg = match RunnerConfig::new(4, 2) {
        Ok(c) => c,
        Err(e) => panic!("valid config failed: {e}"),
    };
    let runner = BoundedJobRunner::spawn(cfg);
    let side_effects = Arc::new(AtomicUsize::new(0));
    let started = Arc::new(Notify::new());

    assert_eq!(
        runner.try_submit(JobSpec {
            id: 10,
            action: JobAction::SideEffectThenWait {
                side_effects: Arc::clone(&side_effects),
                started: Arc::clone(&started),
                wait_duration: Duration::from_secs(60),
            },
        }),
        Ok(())
    );

    bounded(started.notified()).await;
    assert_eq!(runner.in_flight(), 1);
    assert_eq!(side_effects.load(Ordering::Acquire), 1);

    let summary = match bounded(runner.shutdown_cancel()).await {
        Ok(s) => s,
        Err(e) => panic!("cancel shutdown failed: {e}"),
    };
    assert_eq!(summary.cancelled, 1);
    assert_eq!(summary.active_at_shutdown, 0);
}

fn parked(started: &Arc<Notify>, effects: &Arc<AtomicUsize>) -> JobSpec {
    JobSpec {
        id: 1,
        action: JobAction::SideEffectThenWait {
            started: started.clone(),
            side_effects: effects.clone(),
            wait_duration: Duration::from_secs(60),
        },
    }
}

async fn bounded<T>(future: impl std::future::Future<Output = T>) -> T {
    match tokio::time::timeout(Duration::from_secs(1), future).await {
        Ok(value) => value,
        Err(e) => panic!("handshake or teardown stalled: {e}"),
    }
}

#[tokio::test(start_paused = true)]
async fn regression_saturated_cancel() -> Result<(), RunnerError> {
    let (started, effects) = (Arc::new(Notify::new()), Arc::new(AtomicUsize::new(0)));
    let r = BoundedJobRunner::spawn(RunnerConfig::new(2, 1)?);
    r.try_submit(parked(&started, &effects))?;
    r.try_submit(JobSpec::succeed(2))?;
    bounded(started.notified()).await;
    assert_eq!(r.in_flight(), 1);
    let s = bounded(r.shutdown_cancel()).await?;
    assert_eq!((s.accepted, s.started, s.cancelled_before_start), (2, 1, 1));
    assert_eq!((s.cancelled, s.active_at_shutdown), (2, 0));
    assert_eq!(effects.load(Ordering::Acquire), 1);
    Ok(())
}

#[tokio::test(start_paused = true)]
async fn regression_queued_cancel() -> Result<(), RunnerError> {
    let r = BoundedJobRunner::spawn(RunnerConfig::new(2, 1)?);
    r.try_submit(JobSpec::succeed(1))?;
    r.try_submit(JobSpec::succeed(2))?;
    let s = bounded(r.shutdown_cancel()).await?;
    assert_eq!((s.accepted, s.started, s.cancelled_before_start), (2, 0, 2));
    assert_eq!((s.cancelled, s.peak_in_flight), (2, 0));
    Ok(())
}

#[tokio::test(start_paused = true)]
async fn regression_batch_owns_accepted_work() -> Result<(), RunnerError> {
    let (started, effects) = (Arc::new(Notify::new()), Arc::new(AtomicUsize::new(0)));
    let jobs = vec![parked(&started, &effects), JobSpec::succeed(2)];
    let result = tokio::time::timeout(
        Duration::from_secs(65),
        async_lifecycle::run_bounded_batch(RunnerConfig::new(1, 1)?, jobs),
    )
    .await;
    let at_return = effects.load(Ordering::Acquire);
    bounded(started.notified()).await;
    assert_eq!(
        effects.load(Ordering::Acquire),
        at_return,
        "side effect after return: {result:?}"
    );
    assert!(matches!(result, Ok(Ok(s)) if s.succeeded == 2 && s.active_at_shutdown == 0));
    assert_eq!(at_return, 1);
    Ok(())
}

#[test]
fn regression_queue_limit() {
    check_limits(|n| RunnerConfig::new(n, 1));
}
#[test]
fn regression_worker_limit() {
    check_limits(|n| RunnerConfig::new(1, n));
}
fn check_limits(config: impl Fn(usize) -> Result<RunnerConfig, RunnerError>) {
    let max = tokio::sync::Semaphore::MAX_PERMITS;
    for n in [1, max - 1, max] {
        assert!(config(n).is_ok());
    }
    for n in [0, max + 1, usize::MAX] {
        assert_eq!(config(n), Err(RunnerError::InvalidConfig));
    }
}

#[tokio::test(flavor = "multi_thread", worker_threads = 2)]
async fn mixed_cancel_reconciles_exactly_once() -> Result<(), RunnerError> {
    let config = RunnerConfig::new(4, 3)?;
    assert_eq!(
        bounded(BoundedJobRunner::spawn(config).shutdown_cancel()).await?,
        Default::default()
    );
    for _ in 0..16 {
        let runner = BoundedJobRunner::spawn(config);
        let started = Arc::new(Notify::new());
        runner.try_submit(JobSpec::succeed(0))?;
        runner.try_submit(JobSpec::panic_task(1, "panic"))?;
        runner.try_submit(JobSpec::fail_business(2, "invalid"))?;
        runner.try_submit(parked(&started, &Arc::default()))?;
        bounded(started.notified()).await;
        let s = bounded(runner.shutdown_cancel()).await?;
        assert_eq!(s.accepted, 4);
        assert_eq!(
            s.accepted,
            s.cancelled + s.panicked + s.succeeded + s.business_failed
        );
        assert_eq!(s.accepted, s.started + s.cancelled_before_start);
        assert!(s.cancelled > s.cancelled_before_start);
        assert!(s.succeeded <= 1 && s.panicked <= 1 && s.business_failed <= 1);
        assert_eq!(s.active_at_shutdown, 0);
    }
    Ok(())
}

#[tokio::test(start_paused = true)]
async fn abandoned_runner_or_shutdown_requests_teardown() -> Result<(), RunnerError> {
    for graceful in [true, false] {
        let r = BoundedJobRunner::spawn(RunnerConfig::new(2, 1)?);
        let started = Arc::new(Notify::new());
        let effects = Arc::new(AtomicUsize::new(0));
        r.try_submit(parked(&started, &effects))?;
        r.try_submit(parked(&started, &effects))?;
        bounded(started.notified()).await;
        if graceful {
            assert!(
                tokio::time::timeout(Duration::from_secs(1), r.shutdown_graceful())
                    .await
                    .is_err()
            );
        } else {
            drop(r);
        }
        tokio::time::sleep(Duration::from_secs(61)).await;
        assert_eq!(effects.load(Ordering::Acquire), 1);
        assert_eq!(Arc::strong_count(&effects), 1);
    }
    Ok(())
}
