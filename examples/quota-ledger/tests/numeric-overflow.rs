#![forbid(unsafe_code)]

use std::error::Error;

use quota_ledger::{ByteCount, QuotaError, QuotaLedger};

#[test]
fn valid_accumulation_reaches_exact_limit_and_rejects_over_limit_without_mutating_state() {
    let mut ledger = QuotaLedger::new(ByteCount::new(1000));

    assert_eq!(
        ledger.record_usage(ByteCount::new(600)),
        Ok(ByteCount::new(600))
    );
    assert_eq!(ledger.used(), ByteCount::new(600));
    assert_eq!(ledger.remaining(), ByteCount::new(400));

    // Representable sum (1001 <= u64::MAX) that exceeds business limit 1000 must fail
    // with QuotaExceeded and leave committed usage at 600.
    assert_eq!(
        ledger.record_usage(ByteCount::new(401)),
        Err(QuotaError::QuotaExceeded {
            attempted_used: ByteCount::new(1001),
            limit: ByteCount::new(1000),
        })
    );
    assert_eq!(ledger.used(), ByteCount::new(600));
    assert_eq!(ledger.remaining(), ByteCount::new(400));

    // Exact boundary fill to limit succeeds.
    assert_eq!(
        ledger.record_usage(ByteCount::new(400)),
        Ok(ByteCount::new(1000))
    );
    assert_eq!(ledger.used(), ByteCount::new(1000));
    assert_eq!(ledger.remaining(), ByteCount::ZERO);

    // Zero additional bytes at full limit remains valid.
    assert_eq!(
        ledger.record_usage(ByteCount::ZERO),
        Ok(ByteCount::new(1000))
    );
}

#[test]
fn arithmetic_addition_overflow_returns_typed_error_and_preserves_state_in_debug_and_release() {
    // Limit is u64::MAX so a wrapping_add or an implicitly wrapped `+` when overflow checks are
    // disabled would produce a small value (4 <= u64::MAX) and silently pass the limit check unless checked_add is used.
    let mut ledger = QuotaLedger::new(ByteCount::MAX);
    let near_max = u64::MAX - 5;

    assert_eq!(
        ledger.record_usage(ByteCount::new(near_max)),
        Ok(ByteCount::new(near_max))
    );
    assert_eq!(ledger.used(), ByteCount::new(near_max));
    assert_eq!(ledger.remaining(), ByteCount::new(5));

    // Adding 10 bytes overflows u64: MUST return Err(ArithmeticOverflow) in BOTH debug and release,
    // NEVER panic, NEVER wrap to 4, and NEVER silently clamp to u64::MAX.
    assert_eq!(
        ledger.record_usage(ByteCount::new(10)),
        Err(QuotaError::ArithmeticOverflow)
    );
    assert_eq!(ledger.used(), ByteCount::new(near_max));
    assert_eq!(ledger.remaining(), ByteCount::new(5));

    // Adding exact remaining 5 bytes succeeds cleanly up to u64::MAX.
    assert_eq!(ledger.record_usage(ByteCount::new(5)), Ok(ByteCount::MAX));
    assert_eq!(ledger.used(), ByteCount::MAX);
    assert_eq!(ledger.remaining(), ByteCount::ZERO);

    // Adding 1 more byte at u64::MAX still returns ArithmeticOverflow and keeps u64::MAX.
    assert_eq!(
        ledger.record_usage(ByteCount::new(1)),
        Err(QuotaError::ArithmeticOverflow)
    );
    assert_eq!(ledger.used(), ByteCount::MAX);
}

#[test]
fn repeated_chunk_multiplication_and_addition_overflow_preserve_prior_state() {
    let mut ledger = QuotaLedger::new(ByteCount::MAX);
    assert_eq!(
        ledger.record_repeated_chunks(ByteCount::new(1024), 4),
        Ok(ByteCount::new(4096))
    );

    // Multiplication overflow: (u64::MAX / 2 + 1) * 2 overflows u64.
    let half_plus_one = ByteCount::new((u64::MAX / 2) + 1);
    assert_eq!(
        ledger.record_repeated_chunks(half_plus_one, 2),
        Err(QuotaError::ArithmeticOverflow)
    );
    assert_eq!(ledger.used(), ByteCount::new(4096));

    // Multiplication succeeds (u64::MAX - 10), then addition with existing 4096 overflows u64.
    assert_eq!(
        ledger.record_repeated_chunks(ByteCount::new(u64::MAX - 10), 1),
        Err(QuotaError::ArithmeticOverflow)
    );
    assert_eq!(ledger.used(), ByteCount::new(4096));
}

#[test]
fn alternating_failures_never_corrupt_last_committed_usage() {
    let mut ledger = QuotaLedger::new(ByteCount::new(500));
    assert_eq!(
        ledger.record_usage(ByteCount::new(200)),
        Ok(ByteCount::new(200))
    );

    assert_eq!(
        ledger.record_usage_i64(-50),
        Err(QuotaError::NegativeByteCount)
    );
    assert_eq!(ledger.used(), ByteCount::new(200));

    assert_eq!(
        ledger.record_usage_u128(u128::from(u64::MAX) + 5),
        Err(QuotaError::ByteCountOutOfRange)
    );
    assert_eq!(ledger.used(), ByteCount::new(200));

    assert_eq!(
        ledger.record_usage(ByteCount::new(u64::MAX)),
        Err(QuotaError::ArithmeticOverflow)
    );
    assert_eq!(ledger.used(), ByteCount::new(200));

    assert_eq!(
        ledger.record_usage(ByteCount::new(301)),
        Err(QuotaError::QuotaExceeded {
            attempted_used: ByteCount::new(501),
            limit: ByteCount::new(500),
        })
    );
    assert_eq!(ledger.used(), ByteCount::new(200));

    // Subsequent valid update continues cleanly from preserved state 200.
    assert_eq!(
        ledger.record_usage(ByteCount::new(150)),
        Ok(ByteCount::new(350))
    );
    assert_eq!(ledger.used(), ByteCount::new(350));
    assert_eq!(ledger.remaining(), ByteCount::new(150));
}

#[test]
fn division_by_zero_and_signed_min_div_neg_one_boundaries_are_handled_explicitly() {
    let mut ledger = QuotaLedger::new(ByteCount::new(1024));
    assert_eq!(
        ledger.record_usage(ByteCount::new(24)),
        Ok(ByteCount::new(24))
    );

    assert_eq!(ledger.whole_chunks_remaining(ByteCount::new(256)), Ok(3));
    assert_eq!(
        ledger.whole_chunks_remaining(ByteCount::ZERO),
        Err(QuotaError::ZeroChunkSize)
    );
    // State remains unaffected after ZeroChunkSize error.
    assert_eq!(ledger.used(), ByteCount::new(24));

    // Signed integer division & remainder special boundaries:
    // Per Rust Reference, both division by zero AND `iN::MIN / -1` (or `% -1`) panic even when
    // `-C overflow-checks` is disabled (including default `--release` builds), whereas
    // `checked_div` / `checked_rem` surface `None`.
    assert_eq!(10i64.checked_div(0), None);
    assert_eq!(10i64.checked_rem(0), None);
    assert_eq!(i64::MIN.checked_div(-1), None);
    assert_eq!(i64::MIN.checked_rem(-1), None);
    assert_eq!(i64::MIN.checked_div(2), Some(i64::MIN / 2));
}

#[test]
fn explicit_overflow_strategies_match_distinct_domain_contracts() {
    // 1. Saturating strategy: explicitly justified when domain clamps reclaimed bytes at 0.
    let mut ledger = QuotaLedger::new(ByteCount::new(1000));
    assert_eq!(
        ledger.record_usage(ByteCount::new(120)),
        Ok(ByteCount::new(120))
    );
    assert_eq!(
        ledger.release_usage_saturating(ByteCount::new(50)),
        ByteCount::new(70)
    );
    assert_eq!(
        ledger.release_usage_saturating(ByteCount::new(500)),
        ByteCount::ZERO
    );
    assert_eq!(ledger.used(), ByteCount::ZERO);
    assert_eq!(ledger.remaining(), ByteCount::new(1000));

    // 2. Wrapping strategy: explicitly justified only for modular arithmetic (e.g. cyclic 8-bit sequence).
    let seq: u8 = u8::MAX;
    assert_eq!(seq.wrapping_add(1), 0u8);
    assert_eq!(0u8.wrapping_sub(1), u8::MAX);

    // 3. Overflowing strategy: justified when both the wrapped result and the boolean overflow
    // flag are needed (for unsigned addition specifically, that boolean also indicates an arithmetic carry).
    let (wrapped_sum, overflowed) = u64::MAX.overflowing_add(5);
    assert_eq!(wrapped_sum, 4u64);
    assert!(overflowed);

    let (exact_sum, no_overflow) = 100u64.overflowing_add(5);
    assert_eq!(exact_sum, 105u64);
    assert!(!no_overflow);
}

#[test]
fn overflow_error_variants_implement_display_and_std_error() {
    let errors: [(QuotaError, &str); 3] = [
        (
            QuotaError::ArithmeticOverflow,
            "byte usage calculation overflowed u64",
        ),
        (
            QuotaError::QuotaExceeded {
                attempted_used: ByteCount::new(110),
                limit: ByteCount::new(100),
            },
            "quota exceeded: attempted usage 110 B exceeds limit 100 B",
        ),
        (
            QuotaError::ZeroChunkSize,
            "chunk size must be greater than zero",
        ),
    ];

    for (err, expected) in errors {
        let dyn_err: &dyn Error = &err;
        assert_eq!(dyn_err.to_string(), expected);
        assert!(dyn_err.source().is_none());
    }
}

#[test]
fn explicit_shift_apis_handle_bit_width_boundaries_distinctly_from_arithmetic_wrapping() {
    // 1. Checked shifts (stable since Rust 1.7.0, const since 1.47.0; MSRV 1.85.0 compatible):
    // return None whenever rhs >= bit width of lhs.
    assert_eq!(1u32.checked_shl(0), Some(1));
    assert_eq!(1u32.checked_shl(31), Some(1u32 << 31));
    assert_eq!(1u32.checked_shl(32), None);
    assert_eq!(1u32.checked_shr(32), None);
    assert_eq!(0x8000_0000_u32.checked_shr(31), Some(1));
    assert_eq!(1u64.checked_shl(64), None);
    assert_eq!(1u64.checked_shr(64), None);
    assert_eq!((-8i32).checked_shr(1), Some(-4));
    assert_eq!((-8i32).checked_shl(32), None);
    assert_eq!((-8i32).checked_shr(32), None);

    // Signed external shift counts must reject negatives before calling checked_shl/checked_shr (which take u32).
    let negative_shift: Result<u32, _> = u32::try_from(-1i32);
    assert!(negative_shift.is_err());

    // 2. Wrapping shifts (1.2.0) and overflowing shifts (1.7.0) mask the SHIFT COUNT modulo bit width
    // (`rhs & (BITS - 1)`), which is fundamentally different from infinite-precision arithmetic wrapping.
    // Specifically, `1u32.wrapping_shl(32)` masks 32 -> 0 and yields 1 (not 0).
    assert_eq!(1u32.wrapping_shl(32), 1);
    assert_eq!(1u32.wrapping_shl(33), 2);
    assert_eq!(0x10_u32.wrapping_shr(32), 0x10);

    // Overflowing shifts return `(shifted_after_masked_count, overflow_flag)`.
    assert_eq!(1u32.overflowing_shl(4), (16, false));
    assert_eq!(1u32.overflowing_shl(32), (1, true));
    assert_eq!(0x10_u32.overflowing_shr(36), (0x1, true));
    assert_eq!((-8i32).overflowing_shr(33), (-4, true));
}

/// Probes whether runtime integer overflow checks (`-C overflow-checks`, defaulting to
/// `-C debug-assertions` only when unset) are effectively active in this compiled test binary.
///
/// Stable Rust 1.85.0 and 1.100.1 do not expose a stable `cfg(overflow_checks)` predicate, so
/// gating shift-overflow checks on `#[cfg(debug_assertions)]` alone would misbehave whenever
/// Cargo profiles or rustc flags override `debug-assertions` and `overflow-checks` independently.
fn effective_overflow_checks_enabled() -> bool {
    use std::hint::black_box;
    use std::panic::catch_unwind;

    catch_unwind(|| black_box(black_box(u8::MAX) + black_box(1u8))).is_err()
}

#[test]
fn plain_shift_overflow_follows_effective_overflow_checks_without_assuming_debug_assertions() {
    // Valid in-range shift boundaries succeed deterministically regardless of overflow-checks.
    use std::hint::black_box;
    use std::panic::catch_unwind;

    assert_eq!(black_box(1u32) << black_box(0u32), 1);
    assert_eq!(black_box(1u32) << black_box(31u32), 0x8000_0000);
    assert_eq!(black_box(0x8000_0000_u32) >> black_box(31u32), 1);

    if effective_overflow_checks_enabled() {
        // Per Rust Reference, when runtime overflow checks are active, plain `<<` and `>>`
        // must panic if rhs >= bit width of lhs or rhs is negative. Each closure executes a
        // single runtime shift expression (via `black_box` to prevent compile-time folding)
        // and asserts that it panics without relying on compiler-private panic message wording.
        struct ShiftOverflowCase {
            label: &'static str,
            op: fn() -> u32,
        }

        let cases = [
            ShiftOverflowCase {
                label: "left_shift_ge_bit_width",
                op: || black_box(black_box(1u32) << black_box(32u32)),
            },
            ShiftOverflowCase {
                label: "right_shift_ge_bit_width",
                op: || black_box(black_box(1u32) >> black_box(32u32)),
            },
            ShiftOverflowCase {
                label: "left_shift_negative_count",
                op: || black_box(black_box(1u32) << black_box(-1i32)),
            },
            ShiftOverflowCase {
                label: "right_shift_negative_count",
                op: || black_box(black_box(8u32) >> black_box(-1i32)),
            },
        ];

        for case in cases {
            let outcome = catch_unwind(case.op);
            assert!(
                outcome.is_err(),
                "case '{}' unexpectedly succeeded instead of panicking while overflow-checks are active",
                case.label
            );
        }
    } else {
        // When effective overflow-checks are disabled (default `--release` or explicit
        // `overflow-checks = false` override), do NOT assert a specific unchecked shift result
        // as a cross-toolchain language guarantee; verify explicit checked APIs still reject
        // every out-of-range and negative shift deterministically.
        assert_eq!(black_box(1u32).checked_shl(black_box(32u32)), None);
        assert_eq!(black_box(1u32).checked_shr(black_box(32u32)), None);
        assert!(u32::try_from(black_box(-1i32)).is_err());
    }
}

/// Private counterexample functions aligned with the real `ByteCount` / `QuotaError` / `QuotaLedger`
/// types from `examples/quota-ledger/src/lib.rs` (kept strictly inside tests, never exposed as
/// compliant library public API — P3-FIX-02).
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

#[test]
fn counterexample_plain_wrapping_and_saturating_add_diverge_from_checked_quota_contract() {
    // 1. Explicit `wrapping_add` ALWAYS wraps modulo 2^64 (even when runtime overflow-checks
    // are enabled!), turning near-full usage `u64::MAX - 5` + `10` into `4 B` and corrupting state.
    let mut wrapped_used = ByteCount::new(u64::MAX - 5);
    assert_eq!(
        bad_record_wrapping_add(&mut wrapped_used, ByteCount::MAX, ByteCount::new(10)),
        Ok(ByteCount::new(4))
    );
    assert_eq!(wrapped_used, ByteCount::new(4));

    // 2. Explicit `saturating_add` silently clamps to `u64::MAX` and fabricates `Ok(MAX)`
    // instead of reporting `Err(QuotaError::ArithmeticOverflow)`.
    let mut saturated_used = ByteCount::new(u64::MAX - 5);
    assert_eq!(
        bad_record_saturating_add(&mut saturated_used, ByteCount::MAX, ByteCount::new(10)),
        Ok(ByteCount::MAX)
    );
    assert_eq!(saturated_used, ByteCount::MAX);

    // 3. Plain `+` compiles against real `ByteCount`/`QuotaError` types, works on normal inputs,
    // and violates the recoverable-error contract on overflow: panics when effective
    // overflow-checks are active (without asserting a release-specific wrapped value as universal).
    let mut normal_used = ByteCount::new(100);
    assert_eq!(
        bad_record_plain_add(&mut normal_used, ByteCount::new(500), ByteCount::new(50)),
        Ok(ByteCount::new(150))
    );
    assert_eq!(
        bad_record_plain_add(&mut normal_used, ByteCount::new(500), ByteCount::new(400)),
        Err(QuotaError::QuotaExceeded {
            attempted_used: ByteCount::new(550),
            limit: ByteCount::new(500),
        })
    );
    assert_eq!(normal_used, ByteCount::new(150));

    if effective_overflow_checks_enabled() {
        let outcome = std::panic::catch_unwind(|| {
            let mut near_max = ByteCount::new(std::hint::black_box(u64::MAX - 5));
            bad_record_plain_add(
                &mut near_max,
                ByteCount::MAX,
                ByteCount::new(std::hint::black_box(10)),
            )
        });
        assert!(
            outcome.is_err(),
            "plain `+` counterexample must panic on overflow when effective overflow-checks are active"
        );
    }

    // 4. By contrast, compliant `QuotaLedger::record_usage` rejects overflow with a typed error
    // and preserves state identically across every build profile.
    let mut compliant = QuotaLedger::new(ByteCount::MAX);
    assert_eq!(
        compliant.record_usage(ByteCount::new(u64::MAX - 5)),
        Ok(ByteCount::new(u64::MAX - 5))
    );
    assert_eq!(
        compliant.record_usage(ByteCount::new(10)),
        Err(QuotaError::ArithmeticOverflow)
    );
    assert_eq!(compliant.used(), ByteCount::new(u64::MAX - 5));
}
