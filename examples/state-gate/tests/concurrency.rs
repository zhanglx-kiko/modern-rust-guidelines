#![forbid(unsafe_code)]

use std::error::Error;
use std::sync::{Arc, Barrier};
use std::thread;

use state_gate::{GateError, GateSummary, PermitGate};

#[test]
fn concurrent_threads_respect_capacity_invariant_and_reconcile_final_state_without_sleep() {
    const CAPACITY: usize = 2;
    const THREADS: usize = 4;
    const ITERATIONS_PER_THREAD: usize = 40;

    let gate = match PermitGate::new(CAPACITY) {
        Ok(g) => g,
        Err(err) => panic!("failed to create PermitGate: {err}"),
    };
    let start_barrier = Arc::new(Barrier::new(THREADS));
    let mut handles = Vec::with_capacity(THREADS);

    for _ in 0..THREADS {
        let gate_handle = gate.clone();
        let barrier = Arc::clone(&start_barrier);
        handles.push(thread::spawn(move || {
            barrier.wait();
            let mut acquired_count = 0usize;
            while acquired_count < ITERATIONS_PER_THREAD {
                match gate_handle.try_acquire() {
                    Ok(permit) => {
                        acquired_count += 1;
                        // Explicit release on even iterations, RAII Drop on odd iterations.
                        if acquired_count % 2 == 0 {
                            assert_eq!(permit.release(), Ok(()));
                        } else {
                            drop(permit);
                        }
                    }
                    Err(GateError::CapacityExhausted) => {
                        thread::yield_now();
                    }
                    Err(other) => {
                        panic!("unexpected concurrency error: {other}");
                    }
                }
            }
        }));
    }

    for handle in handles {
        assert!(handle.join().is_ok(), "worker thread must not panic");
    }

    assert_eq!(gate.active_permits(), Ok(0));
    let peak = match gate.peak_active() {
        Ok(p) => p,
        Err(err) => panic!("unexpected peak_active error: {err}"),
    };
    assert!(
        (1..=CAPACITY).contains(&peak),
        "peak active permits {peak} must stay within 1..={CAPACITY}"
    );
    let expected_total = (THREADS * ITERATIONS_PER_THREAD) as u64;
    assert_eq!(gate.total_completed(), Ok(expected_total));

    let summary = gate.close();
    assert_eq!(
        summary,
        Ok(GateSummary {
            capacity: CAPACITY,
            peak_active: peak,
            total_completed: expected_total,
        })
    );
    // Double close fails deterministically without altering closed state.
    assert_eq!(gate.close(), Err(GateError::AlreadyClosed));
}

#[test]
fn concurrent_close_vs_explicit_release_never_returns_undercounted_summary() {
    // Runs Barrier-synchronized concurrent races between `PermitGuard::release` and
    // `PermitGate::close` without any `sleep`. Both race outcomes are valid, but a
    // successful `close()` MUST report the exact released total (`1`).
    const ROUNDS: usize = 200;

    for round in 0..ROUNDS {
        let gate = match PermitGate::new(1) {
            Ok(g) => g,
            Err(err) => panic!("round {round}: failed to create gate: {err}"),
        };
        let permit = match gate.try_acquire() {
            Ok(p) => p,
            Err(err) => panic!("round {round}: failed to acquire permit: {err}"),
        };

        let race_barrier = Arc::new(Barrier::new(2));
        let worker_barrier = Arc::clone(&race_barrier);
        let worker = thread::spawn(move || {
            worker_barrier.wait();
            assert_eq!(permit.release(), Ok(()));
        });

        race_barrier.wait();
        let close_result = gate.close();
        assert!(worker.join().is_ok(), "round {round}: worker panicked");

        match close_result {
            Ok(summary) => {
                assert_eq!(
                    summary,
                    GateSummary {
                        capacity: 1,
                        peak_active: 1,
                        total_completed: 1,
                    },
                    "round {round}: close() succeeded after release yet undercounted completed permits"
                );
                assert_eq!(gate.total_completed(), Ok(1));
                assert_eq!(gate.close(), Err(GateError::AlreadyClosed));
            }
            Err(GateError::ActivePermitsRemaining(1)) => {
                // Closer legitimately ran before release completed; follow-up close must see exact count 1.
                assert_eq!(gate.active_permits(), Ok(0));
                assert_eq!(gate.total_completed(), Ok(1));
                assert_eq!(
                    gate.close(),
                    Ok(GateSummary {
                        capacity: 1,
                        peak_active: 1,
                        total_completed: 1,
                    })
                );
            }
            Err(other) => panic!("round {round}: unexpected close error: {other}"),
        }
    }
}

#[test]
fn concurrent_close_vs_raii_drop_never_returns_undercounted_summary() {
    // Runs Barrier-synchronized concurrent races between `Drop for PermitGuard` and
    // `PermitGate::close` without any `sleep`.
    const ROUNDS: usize = 200;

    for round in 0..ROUNDS {
        let gate = match PermitGate::new(1) {
            Ok(g) => g,
            Err(err) => panic!("round {round}: failed to create gate: {err}"),
        };
        let permit = match gate.try_acquire() {
            Ok(p) => p,
            Err(err) => panic!("round {round}: failed to acquire permit: {err}"),
        };

        let race_barrier = Arc::new(Barrier::new(2));
        let worker_barrier = Arc::clone(&race_barrier);
        let worker = thread::spawn(move || {
            worker_barrier.wait();
            drop(permit);
        });

        race_barrier.wait();
        let close_result = gate.close();
        assert!(worker.join().is_ok(), "round {round}: worker panicked");

        match close_result {
            Ok(summary) => {
                assert_eq!(
                    summary,
                    GateSummary {
                        capacity: 1,
                        peak_active: 1,
                        total_completed: 1,
                    },
                    "round {round}: close() succeeded after drop yet undercounted completed permits"
                );
                assert_eq!(gate.total_completed(), Ok(1));
            }
            Err(GateError::ActivePermitsRemaining(1)) => {
                assert_eq!(gate.active_permits(), Ok(0));
                assert_eq!(gate.total_completed(), Ok(1));
                assert_eq!(
                    gate.close(),
                    Ok(GateSummary {
                        capacity: 1,
                        peak_active: 1,
                        total_completed: 1,
                    })
                );
            }
            Err(other) => panic!("round {round}: unexpected close error: {other}"),
        }
    }
}

#[test]
fn concurrent_close_against_mixed_release_and_drop_workers_reconciles_exact_total() {
    const WORKERS: usize = 4;
    const ROUNDS: usize = 80;

    for round in 0..ROUNDS {
        let gate = match PermitGate::new(WORKERS) {
            Ok(g) => g,
            Err(err) => panic!("round {round}: failed to create gate: {err}"),
        };
        let mut permits = Vec::with_capacity(WORKERS);
        for _ in 0..WORKERS {
            match gate.try_acquire() {
                Ok(p) => permits.push(p),
                Err(err) => panic!("round {round}: failed to acquire permit: {err}"),
            }
        }

        let barrier = Arc::new(Barrier::new(WORKERS + 1));
        let mut handles = Vec::with_capacity(WORKERS);
        for (idx, permit) in permits.into_iter().enumerate() {
            let b = Arc::clone(&barrier);
            handles.push(thread::spawn(move || {
                b.wait();
                if idx % 2 == 0 {
                    assert_eq!(permit.release(), Ok(()));
                } else {
                    drop(permit);
                }
            }));
        }

        barrier.wait();
        let close_result = gate.close();
        for h in handles {
            assert!(h.join().is_ok(), "round {round}: worker panicked");
        }

        match close_result {
            Ok(summary) => {
                assert_eq!(summary.total_completed, WORKERS as u64);
                assert_eq!(summary.peak_active, WORKERS);
                assert_eq!(gate.active_permits(), Ok(0));
                assert_eq!(gate.total_completed(), Ok(WORKERS as u64));
            }
            Err(GateError::ActivePermitsRemaining(n)) => {
                assert!((1..=WORKERS).contains(&n));
                assert_eq!(gate.active_permits(), Ok(0));
                assert_eq!(gate.total_completed(), Ok(WORKERS as u64));
                assert_eq!(
                    gate.close(),
                    Ok(GateSummary {
                        capacity: WORKERS,
                        peak_active: WORKERS,
                        total_completed: WORKERS as u64,
                    })
                );
            }
            Err(other) => panic!("round {round}: unexpected close error: {other}"),
        }
    }
}

#[test]
fn raii_guard_releases_permit_when_worker_thread_panics_outside_lock() {
    let gate = match PermitGate::new(1) {
        Ok(g) => g,
        Err(err) => panic!("failed to create PermitGate: {err}"),
    };
    let worker_gate = gate.clone();

    let join_res = thread::spawn(move || {
        let _guard = match worker_gate.try_acquire() {
            Ok(g) => g,
            Err(err) => panic!("unexpected acquire error: {err}"),
        };
        panic!("simulated business panic while holding RAII permit");
    })
    .join();

    // Thread panicked, but RAII Drop unwound cleanly and returned the permit without poisoning the lock.
    assert!(join_res.is_err());
    assert_eq!(gate.active_permits(), Ok(0));
    assert_eq!(gate.total_completed(), Ok(1));
    assert_eq!(
        gate.close(),
        Ok(GateSummary {
            capacity: 1,
            peak_active: 1,
            total_completed: 1,
        })
    );
}

#[test]
fn gate_error_variants_implement_display_and_std_error() {
    let errors: [(GateError, &str); 6] = [
        (
            GateError::ZeroCapacity,
            "permit gate capacity must be at least 1",
        ),
        (
            GateError::CapacityExhausted,
            "permit gate capacity exhausted",
        ),
        (GateError::AlreadyClosed, "permit gate is already closed"),
        (
            GateError::ActivePermitsRemaining(2),
            "cannot close permit gate with 2 active permit(s)",
        ),
        (
            GateError::CounterOverflow,
            "permit gate completed counter reached u64::MAX limit",
        ),
        (
            GateError::LockPoisoned,
            "permit gate internal lock is poisoned",
        ),
    ];
    for (err, expected) in errors {
        let dyn_err: &dyn Error = &err;
        assert_eq!(dyn_err.to_string(), expected);
        assert!(dyn_err.source().is_none());
    }
}
