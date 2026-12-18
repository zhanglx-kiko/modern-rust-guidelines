#![forbid(unsafe_code)]

use std::error::Error;
use std::str::FromStr;

use retry_config::{RetryConfig, RetryConfigError, RetryCount, parse_retry_count};

#[test]
fn valid_inputs_parse_to_expected_values() {
    let cases: [(&str, u8, bool); 8] = [
        ("0", 0, true),
        ("1", 1, false),
        ("3", 3, false),
        ("5", 5, false),
        ("10", 10, false),
        ("00", 0, true),
        ("03", 3, false),
        ("00010", 10, false),
    ];

    for (raw, expected_value, expected_disabled) in cases {
        let mut config = RetryConfig::new();
        let updated = config.update_from_str(raw);
        assert_eq!(
            updated.map(RetryCount::get),
            Ok(expected_value),
            "input {raw:?} should parse to {expected_value}"
        );
        assert_eq!(config.max_retries(), expected_value);
        assert_eq!(config.is_retry_disabled(), expected_disabled);
        assert_eq!(
            RetryCount::from_str(raw).map(RetryCount::get),
            Ok(expected_value)
        );
    }
}

#[test]
fn invalid_inputs_return_exact_error_categories_and_preserve_initial_state() {
    let cases: [(&str, RetryConfigError); 12] = [
        ("", RetryConfigError::Empty),
        ("abc", RetryConfigError::InvalidFormat),
        ("-1", RetryConfigError::InvalidFormat),
        ("+3", RetryConfigError::InvalidFormat),
        (" 3 ", RetryConfigError::InvalidFormat),
        ("3 ", RetryConfigError::InvalidFormat),
        ("1.0", RetryConfigError::InvalidFormat),
        ("３", RetryConfigError::InvalidFormat),
        ("11", RetryConfigError::OutOfRange),
        ("255", RetryConfigError::OutOfRange),
        ("256", RetryConfigError::OutOfRange),
        (
            "99999999999999999999999999999999",
            RetryConfigError::OutOfRange,
        ),
    ];

    for (raw, expected_err) in cases {
        let mut config = RetryConfig::new();
        let result = config.update_from_str(raw);
        assert_eq!(
            result,
            Err(expected_err),
            "input {raw:?} should fail with {expected_err:?}"
        );
        assert_eq!(
            config.max_retries(),
            3,
            "failed input {raw:?} must keep original value 3"
        );
    }
}

#[test]
fn long_boundary_inputs_classify_format_before_range() {
    let long_prefix_with_letter = "99999999999999999999999999999999a";
    let long_prefix_with_space = "99999999999999999999999999999999 ";
    let long_prefix_with_dot = "99999999999999999999999999999999.0";
    let long_leading_zeros_valid = format!("{}7", "0".repeat(200));
    let long_leading_zeros_max = format!("{}10", "0".repeat(200));
    let long_leading_zeros_over = format!("{}11", "0".repeat(200));
    let long_all_zeros = "0".repeat(1024);

    assert_eq!(
        parse_retry_count(long_prefix_with_letter),
        Err(RetryConfigError::InvalidFormat)
    );
    assert_eq!(
        parse_retry_count(long_prefix_with_space),
        Err(RetryConfigError::InvalidFormat)
    );
    assert_eq!(
        parse_retry_count(long_prefix_with_dot),
        Err(RetryConfigError::InvalidFormat)
    );
    assert_eq!(
        parse_retry_count(&long_leading_zeros_valid).map(RetryCount::get),
        Ok(7)
    );
    assert_eq!(
        parse_retry_count(&long_leading_zeros_max).map(RetryCount::get),
        Ok(10)
    );
    assert_eq!(
        parse_retry_count(&long_leading_zeros_over),
        Err(RetryConfigError::OutOfRange)
    );
    assert_eq!(
        parse_retry_count(&long_all_zeros).map(RetryCount::get),
        Ok(0)
    );
}

#[test]
fn state_transitions_preserve_last_committed_value_not_initial_default() {
    let mut config = RetryConfig::new();
    assert_eq!(config.max_retries(), 3);

    // 1. Update succeeds, then update succeeds again.
    assert_eq!(config.update_from_str("5").map(RetryCount::get), Ok(5));
    assert_eq!(config.max_retries(), 5);
    assert_eq!(config.update_from_str("8").map(RetryCount::get), Ok(8));
    assert_eq!(config.max_retries(), 8);

    // 2. Errors after a committed update preserve 8 (never revert to default 3 or 0).
    assert_eq!(
        config.update_from_str("abc"),
        Err(RetryConfigError::InvalidFormat)
    );
    assert_eq!(config.max_retries(), 8);

    assert_eq!(config.update_from_str(""), Err(RetryConfigError::Empty));
    assert_eq!(config.max_retries(), 8);

    assert_eq!(
        config.update_from_str("11"),
        Err(RetryConfigError::OutOfRange)
    );
    assert_eq!(config.max_retries(), 8);

    // 3. Subsequent valid updates continue to work, including explicit zero.
    assert_eq!(config.update_from_str("0").map(RetryCount::get), Ok(0));
    assert_eq!(config.max_retries(), 0);
    assert!(config.is_retry_disabled());

    // 4. Alternating failures and valid updates from explicit zero state.
    assert_eq!(
        config.update_from_str("-1"),
        Err(RetryConfigError::InvalidFormat)
    );
    assert_eq!(config.max_retries(), 0);
    assert!(config.is_retry_disabled());

    assert_eq!(config.update_from_str("00010").map(RetryCount::get), Ok(10));
    assert_eq!(config.max_retries(), 10);
    assert!(!config.is_retry_disabled());

    assert_eq!(
        config.update_from_str("99999999999999999999999999999999"),
        Err(RetryConfigError::OutOfRange)
    );
    assert_eq!(config.max_retries(), 10);

    assert_eq!(config.update_from_str("1").map(RetryCount::get), Ok(1));
    assert_eq!(config.max_retries(), 1);
}

#[test]
fn failure_first_then_valid_retry_succeeds() {
    let mut config = RetryConfig::new();
    assert_eq!(
        config.update_from_str(" 3 "),
        Err(RetryConfigError::InvalidFormat)
    );
    assert_eq!(config.max_retries(), 3);

    assert_eq!(config.update_from_str("6").map(RetryCount::get), Ok(6));
    assert_eq!(config.max_retries(), 6);
}

#[test]
fn error_type_implements_display_and_std_error() {
    let errors: [(RetryConfigError, &str); 3] = [
        (
            RetryConfigError::Empty,
            "retry count input must not be empty",
        ),
        (
            RetryConfigError::InvalidFormat,
            "retry count must contain only ASCII decimal digits",
        ),
        (
            RetryConfigError::OutOfRange,
            "retry count must be within 0..=10",
        ),
    ];

    for (err, expected_msg) in errors {
        let dyn_err: &dyn Error = &err;
        assert_eq!(dyn_err.to_string(), expected_msg);
        assert!(dyn_err.source().is_none());
    }
}
