#![forbid(unsafe_code)]

//! Pure-stdlib concurrency and RAII resource lifecycle sample for Modern Rust Guidelines.
//!
//! # Domain Invariants
//!
//! - [`PermitGate`] bounds concurrent active permits to `0 <= active <= capacity` (`capacity >= 1`).
//! - `active`, `peak_active`, `completed`, and `closed` live inside the **same** `Mutex<GateState>`
//!   so permit acquisition, release/drop, and `close()` execute within one atomic critical section.
//!   A concurrent `close()` can never observe `active == 0` while missing a just-released permit's
//!   completion count.
//! - Each [`PermitGuard`] automatically releases its permit when dropped (RAII), including on early
//!   return or unwinding panic.
//! - [`PermitGate::close`] provides an explicit fallible finalization boundary returning `Result`
//!   (rejecting closing while permits remain active or double closing without mutating state).
//! - Issuing a permit checks that `completed + active + 1 <= u64::MAX`, so releasing an already
//!   issued permit cannot overflow `completed`.
//! - Lock poisoning (`std::sync::PoisonError`) is surfaced explicitly as [`GateError::LockPoisoned`]
//!   instead of calling `.unwrap()` or silently ignoring invariant violations.
//!
//! # Examples
//!
//! ```
//! use state_gate::{GateError, PermitGate};
//!
//! let gate = PermitGate::new(2);
//! assert!(gate.is_ok());
//! if let Ok(gate) = gate {
//!     let guard = gate.try_acquire();
//!     assert!(guard.is_ok());
//!     assert_eq!(gate.active_permits(), Ok(1));
//!     // Cannot close while a permit is still held.
//!     assert_eq!(gate.close(), Err(GateError::ActivePermitsRemaining(1)));
//!     drop(guard);
//!     assert_eq!(gate.active_permits(), Ok(0));
//!     assert_eq!(gate.total_completed(), Ok(1));
//!     assert!(gate.close().is_ok());
//! }
//! ```

use std::error::Error;
use std::fmt;
use std::sync::{Arc, Mutex};

/// Typed domain errors for [`PermitGate`] capacity, lifecycle, counter, and lock-poisoning boundaries.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum GateError {
    /// Gate capacity must be at least 1.
    ZeroCapacity,
    /// All capacity permits are currently checked out.
    CapacityExhausted,
    /// Gate has already been closed and no longer accepts new permits or another close.
    AlreadyClosed,
    /// Gate cannot close cleanly while permits remain checked out.
    ActivePermitsRemaining(usize),
    /// Issuing another permit could overflow the `u64` completed-permit counter on release.
    CounterOverflow,
    /// Internal mutex was poisoned by a panic in a thread holding the lock.
    LockPoisoned,
}

impl fmt::Display for GateError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::ZeroCapacity => f.write_str("permit gate capacity must be at least 1"),
            Self::CapacityExhausted => f.write_str("permit gate capacity exhausted"),
            Self::AlreadyClosed => f.write_str("permit gate is already closed"),
            Self::ActivePermitsRemaining(count) => {
                write!(f, "cannot close permit gate with {count} active permit(s)")
            }
            Self::CounterOverflow => {
                f.write_str("permit gate completed counter reached u64::MAX limit")
            }
            Self::LockPoisoned => f.write_str("permit gate internal lock is poisoned"),
        }
    }
}

impl Error for GateError {}

/// Immutable summary returned upon cleanly closing a [`PermitGate`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct GateSummary {
    /// Configured upper concurrency limit.
    pub capacity: usize,
    /// Peak concurrent permits observed while open.
    pub peak_active: usize,
    /// Total number of permits acquired and released before close.
    pub total_completed: u64,
}

#[derive(Debug)]
struct GateState {
    capacity: usize,
    active: usize,
    peak_active: usize,
    completed: u64,
    closed: bool,
}

#[derive(Debug)]
struct SharedGate {
    state: Mutex<GateState>,
}

/// Thread-safe bounded permit gate demonstrating `Arc<Mutex<...>>`, RAII release guards,
/// explicit fallible `close()`, atomic state reconciliation, and explicit `PoisonError` handling.
///
/// Cloning [`PermitGate`] clones the underlying [`Arc`] shared handle (not an independent gate).
#[derive(Debug, Clone)]
pub struct PermitGate {
    inner: Arc<SharedGate>,
}

/// RAII guard representing one active permit; releases the permit automatically on [`Drop`].
#[derive(Debug)]
pub struct PermitGuard {
    inner: Arc<SharedGate>,
    released: bool,
}

impl PermitGate {
    /// Constructs a new open gate with `capacity >= 1`.
    pub fn new(capacity: usize) -> Result<Self, GateError> {
        if capacity == 0 {
            return Err(GateError::ZeroCapacity);
        }
        Ok(Self {
            inner: Arc::new(SharedGate {
                state: Mutex::new(GateState {
                    capacity,
                    active: 0,
                    peak_active: 0,
                    completed: 0,
                    closed: false,
                }),
            }),
        })
    }

    /// Attempts to acquire one permit immediately without waiting for a permit slot to become free.
    ///
    /// Note: this method briefly acquires the internal state `Mutex`, so it may contend with
    /// concurrent acquire/release/close critical sections rather than being lock-free.
    /// Rejects closed, saturated, or counter-saturated gates without mutating state.
    pub fn try_acquire(&self) -> Result<PermitGuard, GateError> {
        let mut guard = self
            .inner
            .state
            .lock()
            .map_err(|_| GateError::LockPoisoned)?;
        if guard.closed {
            return Err(GateError::AlreadyClosed);
        }
        if guard.active >= guard.capacity {
            return Err(GateError::CapacityExhausted);
        }
        let active_u64 = u64::try_from(guard.active).map_err(|_| GateError::CounterOverflow)?;
        let reserved = guard
            .completed
            .checked_add(active_u64)
            .and_then(|total| total.checked_add(1));
        if reserved.is_none() {
            return Err(GateError::CounterOverflow);
        }
        guard.active += 1;
        if guard.active > guard.peak_active {
            guard.peak_active = guard.active;
        }
        Ok(PermitGuard {
            inner: Arc::clone(&self.inner),
            released: false,
        })
    }

    /// Returns the number of currently checked-out permits.
    pub fn active_permits(&self) -> Result<usize, GateError> {
        let guard = self
            .inner
            .state
            .lock()
            .map_err(|_| GateError::LockPoisoned)?;
        Ok(guard.active)
    }

    /// Returns peak concurrent permits observed so far.
    pub fn peak_active(&self) -> Result<usize, GateError> {
        let guard = self
            .inner
            .state
            .lock()
            .map_err(|_| GateError::LockPoisoned)?;
        Ok(guard.peak_active)
    }

    /// Returns total completed (acquired and released) permit count consistently with `active_permits`.
    pub fn total_completed(&self) -> Result<u64, GateError> {
        let guard = self
            .inner
            .state
            .lock()
            .map_err(|_| GateError::LockPoisoned)?;
        Ok(guard.completed)
    }

    /// Explicitly closes the gate, verifying no permits remain active and returning the exact final summary.
    ///
    /// Because `active`, `completed`, and `closed` are protected by the same mutex, any successful
    /// `close()` is guaranteed to include every permit released before `close()` acquired the lock.
    /// Unlike [`Drop`], `close` reports [`GateError::ActivePermitsRemaining`],
    /// [`GateError::AlreadyClosed`], or [`GateError::LockPoisoned`] without mutating state on failure.
    pub fn close(&self) -> Result<GateSummary, GateError> {
        let mut guard = self
            .inner
            .state
            .lock()
            .map_err(|_| GateError::LockPoisoned)?;
        if guard.closed {
            return Err(GateError::AlreadyClosed);
        }
        if guard.active > 0 {
            return Err(GateError::ActivePermitsRemaining(guard.active));
        }
        guard.closed = true;
        Ok(GateSummary {
            capacity: guard.capacity,
            peak_active: guard.peak_active,
            total_completed: guard.completed,
        })
    }
}

impl PermitGuard {
    /// Explicitly releases the permit early and reports whether the underlying lock was poisoned.
    pub fn release(mut self) -> Result<(), GateError> {
        self.released = true;
        release_inner(&self.inner)
    }
}

impl Drop for PermitGuard {
    fn drop(&mut self) {
        if !self.released {
            self.released = true;
            // Drop cannot return Result; best-effort release ignores poisoned lock rather than
            // triggering a double-panic abort during stack unwinding.
            let _ = release_inner(&self.inner);
        }
    }
}

fn release_inner(shared: &SharedGate) -> Result<(), GateError> {
    let mut guard = shared.state.lock().map_err(|_| GateError::LockPoisoned)?;
    // Update `active` and `completed` atomically under the same mutex so `close()` can never
    // observe `active == 0` with a stale `completed` count.
    if guard.active > 0 {
        guard.active -= 1;
        guard.completed = guard.completed.saturating_add(1);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use std::sync::atomic::{AtomicU64, Ordering};
    use std::sync::{Arc, Barrier, Mutex};
    use std::thread;

    use super::{GateError, GateSummary, PermitGate};

    #[test]
    fn zero_capacity_is_rejected() {
        assert_eq!(PermitGate::new(0).err(), Some(GateError::ZeroCapacity));
    }

    #[test]
    fn raii_guard_releases_permit_and_close_checks_active_permits() {
        let gate = match PermitGate::new(1) {
            Ok(g) => g,
            Err(err) => panic!("unexpected construction error: {err}"),
        };
        let guard = match gate.try_acquire() {
            Ok(g) => g,
            Err(err) => panic!("unexpected acquire error: {err}"),
        };
        assert_eq!(gate.try_acquire().err(), Some(GateError::CapacityExhausted));
        assert_eq!(gate.close(), Err(GateError::ActivePermitsRemaining(1)));
        drop(guard);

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
        assert_eq!(gate.close(), Err(GateError::AlreadyClosed));
        assert_eq!(gate.try_acquire().err(), Some(GateError::AlreadyClosed));
    }

    #[test]
    fn counter_overflow_boundary_rejects_new_acquire_without_mutating_state() {
        let gate = match PermitGate::new(2) {
            Ok(g) => g,
            Err(err) => panic!("unexpected construction error: {err}"),
        };
        {
            let mut state = match gate.inner.state.lock() {
                Ok(s) => s,
                Err(err) => panic!("unexpected poison: {err}"),
            };
            state.completed = u64::MAX - 1;
        }

        let last_ok = match gate.try_acquire() {
            Ok(g) => g,
            Err(err) => panic!("final in-bounds permit should succeed: {err}"),
        };
        // A second concurrent permit would push completed + active past u64::MAX.
        assert_eq!(gate.try_acquire().err(), Some(GateError::CounterOverflow));
        assert_eq!(gate.active_permits(), Ok(1));

        assert_eq!(last_ok.release(), Ok(()));
        assert_eq!(gate.total_completed(), Ok(u64::MAX));
        assert_eq!(gate.try_acquire().err(), Some(GateError::CounterOverflow));
        assert_eq!(
            gate.close(),
            Ok(GateSummary {
                capacity: 2,
                peak_active: 1,
                total_completed: u64::MAX,
            })
        );
    }

    #[test]
    fn poisoned_mutex_is_surfaced_as_typed_lock_poisoned_error_without_public_test_hook() {
        let gate = match PermitGate::new(2) {
            Ok(g) => g,
            Err(err) => panic!("unexpected construction error: {err}"),
        };
        let held_permit = match gate.try_acquire() {
            Ok(p) => p,
            Err(err) => panic!("unexpected acquire error: {err}"),
        };
        let poison_gate = gate.clone();

        let join_res = thread::spawn(move || {
            let _lock = poison_gate.inner.state.lock();
            panic!("simulated panic while holding internal mutex guard");
        })
        .join();

        assert!(join_res.is_err());
        assert_eq!(gate.try_acquire().err(), Some(GateError::LockPoisoned));
        assert_eq!(gate.active_permits(), Err(GateError::LockPoisoned));
        assert_eq!(gate.peak_active(), Err(GateError::LockPoisoned));
        assert_eq!(gate.total_completed(), Err(GateError::LockPoisoned));
        assert_eq!(gate.close(), Err(GateError::LockPoisoned));
        assert_eq!(held_permit.release(), Err(GateError::LockPoisoned));
    }

    #[test]
    fn deterministic_counterexample_proves_old_split_state_race_cannot_happen_under_single_lock() {
        // 1. Old broken split-state model (active inside Mutex, completed in separate AtomicU64
        //    updated AFTER dropping Mutex): a deterministic Barrier proves `close()` slips into
        //    the gap and returns an undercounted summary (0 instead of 1).
        struct BrokenSplitState {
            active: usize,
            closed: bool,
        }
        struct BrokenSplitGate {
            state: Mutex<BrokenSplitState>,
            completed: AtomicU64,
        }

        let broken = Arc::new(BrokenSplitGate {
            state: Mutex::new(BrokenSplitState {
                active: 1,
                closed: false,
            }),
            completed: AtomicU64::new(0),
        });
        let after_unlock = Arc::new(Barrier::new(2));
        let after_close = Arc::new(Barrier::new(2));

        let b_worker = Arc::clone(&broken);
        let b_u = Arc::clone(&after_unlock);
        let b_c = Arc::clone(&after_close);
        let releaser = thread::spawn(move || {
            {
                let mut st = match b_worker.state.lock() {
                    Ok(s) => s,
                    Err(e) => panic!("broken lock poisoned: {e}"),
                };
                st.active -= 1;
            } // Mutex dropped BEFORE completed increment!
            b_u.wait();
            b_c.wait();
            b_worker.completed.fetch_add(1, Ordering::Release);
        });

        after_unlock.wait();
        let broken_close_observed = {
            let mut st = match broken.state.lock() {
                Ok(s) => s,
                Err(e) => panic!("broken lock poisoned: {e}"),
            };
            assert_eq!(st.active, 0);
            st.closed = true;
            broken.completed.load(Ordering::Acquire)
        };
        after_close.wait();
        assert!(releaser.join().is_ok());

        // Old split-state bug deterministically reproduced: close saw 0, final counter became 1!
        assert_eq!(broken_close_observed, 0);
        assert_eq!(broken.completed.load(Ordering::Acquire), 1);

        // 2. Fixed PermitGate updates `active` and `completed` inside the same Mutex critical
        //    section: once `close()` acquires the lock and observes `active == 0`, `completed`
        //    is guaranteed to equal the final committed count with zero window in between.
        let fixed = match PermitGate::new(1) {
            Ok(g) => g,
            Err(err) => panic!("unexpected construction error: {err}"),
        };
        let permit = match fixed.try_acquire() {
            Ok(p) => p,
            Err(err) => panic!("unexpected acquire error: {err}"),
        };
        assert_eq!(permit.release(), Ok(()));
        let summary = fixed.close();
        assert_eq!(
            summary,
            Ok(GateSummary {
                capacity: 1,
                peak_active: 1,
                total_completed: 1,
            })
        );
        assert_eq!(fixed.total_completed(), Ok(1));
    }
}
