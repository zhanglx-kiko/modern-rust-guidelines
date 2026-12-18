#![forbid(unsafe_code)]

use std::error::Error;

use quota_ledger::{ByteCount, QuotaError, QuotaLedger, try_byte_count_to_usize};

#[test]
fn infallible_widening_and_valid_boundary_conversions_preserve_exact_values() {
    // Infallible widening via From: u32 -> ByteCount (u64) never loses data on any platform.
    assert_eq!(ByteCount::from(0u32), ByteCount::ZERO);
    assert_eq!(
        ByteCount::from(u32::MAX),
        ByteCount::new(u64::from(u32::MAX))
    );
    assert_eq!(ByteCount::from(u64::MAX), ByteCount::MAX);

    // Valid TryFrom boundary conversions from signed i64 and wide u128.
    assert_eq!(ByteCount::try_from(0i64), Ok(ByteCount::ZERO));
    assert_eq!(
        ByteCount::try_from(i64::MAX),
        Ok(ByteCount::new(9_223_372_036_854_775_807))
    );

    assert_eq!(ByteCount::try_from(0u128), Ok(ByteCount::ZERO));
    assert_eq!(
        ByteCount::try_from(u128::from(u64::MAX)),
        Ok(ByteCount::MAX)
    );
}

#[test]
fn signed_negative_inputs_are_rejected_and_preserve_ledger_state() {
    let mut ledger = QuotaLedger::new(ByteCount::new(1024));
    assert_eq!(ledger.record_usage_i64(256), Ok(ByteCount::new(256)));

    for negative in [-1i64, -1024i64, i64::MIN] {
        assert_eq!(
            ByteCount::try_from(negative),
            Err(QuotaError::NegativeByteCount),
            "negative byte delta {negative} must be rejected"
        );
        assert_eq!(
            ledger.record_usage_i64(negative),
            Err(QuotaError::NegativeByteCount)
        );
        assert_eq!(
            ledger.used(),
            ByteCount::new(256),
            "failed signed conversion must not mutate committed usage"
        );
    }
}

#[test]
fn narrowing_from_u128_rejects_values_above_u64_max_instead_of_truncating() {
    let mut ledger = QuotaLedger::new(ByteCount::new(1024));
    assert_eq!(ledger.record_usage_u128(100), Ok(ByteCount::new(100)));

    // Each value below would silently truncate to a tiny valid u64 (0, 10, u64::MAX) under `as u64`!
    let exact_wrap_to_zero = 1u128 << 64;
    let wrap_to_small_valid = (1u128 << 64) + 10;
    let max_u128 = u128::MAX;

    for out_of_range in [exact_wrap_to_zero, wrap_to_small_valid, max_u128] {
        assert_eq!(
            ByteCount::try_from(out_of_range),
            Err(QuotaError::ByteCountOutOfRange),
            "value {out_of_range} must not silently truncate into ByteCount"
        );
        assert_eq!(
            ledger.record_usage_u128(out_of_range),
            Err(QuotaError::ByteCountOutOfRange)
        );
        assert_eq!(ledger.used(), ByteCount::new(100));
    }
}

#[test]
fn platform_usize_conversion_enforces_exact_upper_bound_even_on_64bit_hosts() {
    // Valid boundary values up to current platform usize::MAX succeed.
    assert_eq!(try_byte_count_to_usize(0), Ok(0usize));
    assert_eq!(try_byte_count_to_usize(65_536), Ok(65_536usize));

    let platform_max_as_u128 = usize::MAX as u128;
    assert_eq!(
        try_byte_count_to_usize(platform_max_as_u128),
        Ok(usize::MAX)
    );

    // Strictly greater than current platform usize::MAX MUST fail even on 64-bit targets.
    // Under a truncating `bytes as usize` cast, `platform_max_as_u128 + 1` would silently become 0!
    let one_past_usize_max = platform_max_as_u128 + 1;
    let ten_past_usize_max = platform_max_as_u128 + 10;
    assert_eq!(
        try_byte_count_to_usize(one_past_usize_max),
        Err(QuotaError::PlatformLengthOverflow)
    );
    assert_eq!(
        try_byte_count_to_usize(ten_past_usize_max),
        Err(QuotaError::PlatformLengthOverflow)
    );
    assert_eq!(
        try_byte_count_to_usize(u128::MAX),
        Err(QuotaError::PlatformLengthOverflow)
    );

    // ByteCount -> usize conversion via TryFrom preserves exact values within platform width.
    assert_eq!(usize::try_from(ByteCount::new(4096)), Ok(4096usize));
    assert_eq!(ByteCount::new(0).try_to_buffer_len(), Ok(0usize));
}

#[test]
fn counterexample_demonstrates_why_as_cast_truncates_and_reinterprets_bits() {
    // Explicit runtime contrast documenting exact Rust `as` numeric cast semantics
    // (truncation on narrowing, two's-complement bit reinterpretation on same-width cast).
    let truncated_from_u128: u64 = ((1u128 << 64) + 10) as u64;
    assert_eq!(truncated_from_u128, 10u64);
    assert_eq!(
        ByteCount::try_from((1u128 << 64) + 10),
        Err(QuotaError::ByteCountOutOfRange)
    );

    let reinterpreted_negative: u64 = (-1i64) as u64;
    assert_eq!(reinterpreted_negative, u64::MAX);
    assert_eq!(
        ByteCount::try_from(-1i64),
        Err(QuotaError::NegativeByteCount)
    );

    let truncated_to_u8: u8 = 0x1234_u16 as u8;
    assert_eq!(truncated_to_u8, 0x34_u8);
}

#[test]
fn conversion_error_variants_implement_display_and_std_error() {
    let errors: [(QuotaError, &str); 3] = [
        (
            QuotaError::NegativeByteCount,
            "byte count must not be negative",
        ),
        (
            QuotaError::ByteCountOutOfRange,
            "byte count exceeds u64 range",
        ),
        (
            QuotaError::PlatformLengthOverflow,
            "byte count exceeds target platform usize length",
        ),
    ];

    for (err, expected) in errors {
        let dyn_err: &dyn Error = &err;
        assert_eq!(dyn_err.to_string(), expected);
        assert!(dyn_err.source().is_none());
    }
}

#[test]
fn floating_point_special_values_and_total_cmp_boundaries_are_explicit() {
    // IEEE 754 NaN breaks reflexivity (`NaN != NaN`), while `is_finite()` rejects NaN and infinities.
    assert!(f64::NAN.is_nan());
    assert!(!f64::NAN.is_finite());
    assert!(!f64::INFINITY.is_finite());
    assert!(!f64::NEG_INFINITY.is_finite());
    assert!(0.5_f64.is_finite());
    assert_eq!(f64::NAN.partial_cmp(&1.0), None);

    // Do NOT assume the sign bit of `f64::NAN` is fixed across targets/versions.
    // Construct explicit quiet negative and positive NaNs from exact IEEE 754 bit patterns:
    // total_cmp orders: negative NaN < -inf < -0.0 < +0.0 < +inf < positive NaN.
    let neg_qnan = f64::from_bits(0xFFF8_0000_0000_0001);
    let pos_qnan = f64::from_bits(0x7FF8_0000_0000_0001);
    assert!(neg_qnan.is_nan() && neg_qnan.is_sign_negative());
    assert!(pos_qnan.is_nan() && pos_qnan.is_sign_positive());

    // `f64::total_cmp` (stable since Rust 1.62.0; MSRV 1.85.0 compatible) defines a total order
    // without panicking during sort.
    let mut values = [
        pos_qnan,
        1.5,
        -0.0,
        0.0,
        f64::NEG_INFINITY,
        f64::INFINITY,
        neg_qnan,
    ];
    values.sort_by(f64::total_cmp);
    assert!(values[0].is_nan() && values[0].is_sign_negative());
    assert_eq!(values[1], f64::NEG_INFINITY);
    assert!(values[2].is_sign_negative() && values[2] == 0.0);
    assert!(values[3].is_sign_positive() && values[3] == 0.0);
    assert_eq!(values[4], 1.5);
    assert_eq!(values[5], f64::INFINITY);
    assert!(values[6].is_nan() && values[6].is_sign_positive());
}
