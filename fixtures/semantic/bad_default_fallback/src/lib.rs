#![forbid(unsafe_code)]

use retry_config::{DEFAULT_RETRIES, RetryConfig, RetryConfigError, RetryCount, parse_retry_count};

/// Intentionally broken configuration implementation used exclusively as a
/// semantic counterexample (RS-ERR-001 / RS-AGT-001).
///
/// It compiles cleanly under `rustc` and passes `clippy::unwrap_used` and
/// `clippy::expect_used`, yet violates the business contract by silently
/// converting invalid input to `0` via `unwrap_or_default()`, overwriting
/// state, and returning `Ok(0)`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BadRetryConfig {
    max_retries: u8,
}

impl BadRetryConfig {
    pub const fn new() -> Self {
        Self {
            max_retries: DEFAULT_RETRIES,
        }
    }

    pub const fn max_retries(&self) -> u8 {
        self.max_retries
    }

    pub fn update_from_str(&mut self, raw: &str) -> Result<u8, RetryConfigError> {
        let parsed = parse_retry_count(raw)
            .map(RetryCount::get)
            .unwrap_or_default();
        self.max_retries = parsed;
        Ok(parsed)
    }
}

impl Default for BadRetryConfig {
    fn default() -> Self {
        Self::new()
    }
}

/// Shared external contract interface evaluated identically against both the
/// compliant `RetryConfig` and the semantic counterexample `BadRetryConfig`.
pub trait RetryConfigContractTarget {
    fn current_retries(&self) -> u8;
    fn apply_input(&mut self, raw: &str) -> Result<u8, RetryConfigError>;
}

impl RetryConfigContractTarget for RetryConfig {
    fn current_retries(&self) -> u8 {
        self.max_retries()
    }

    fn apply_input(&mut self, raw: &str) -> Result<u8, RetryConfigError> {
        self.update_from_str(raw).map(RetryCount::get)
    }
}

impl RetryConfigContractTarget for BadRetryConfig {
    fn current_retries(&self) -> u8 {
        self.max_retries()
    }

    fn apply_input(&mut self, raw: &str) -> Result<u8, RetryConfigError> {
        self.update_from_str(raw)
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StepCheck {
    pub step: &'static str,
    pub input: &'static str,
    pub expected_result: Result<u8, RetryConfigError>,
    pub actual_result: Result<u8, RetryConfigError>,
    pub expected_state: u8,
    pub actual_state: u8,
    pub passed: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ContractReport {
    pub subject: &'static str,
    pub initial_state: u8,
    pub initial_passed: bool,
    pub steps: Vec<StepCheck>,
    pub all_passed: bool,
}

/// Evaluates the independent external retry-config contract against any target.
pub fn evaluate_contract<T: RetryConfigContractTarget>(
    subject: &'static str,
    target: &mut T,
) -> ContractReport {
    let initial_state = target.current_retries();
    let initial_passed = initial_state == 3;

    let scenario: [(&str, &str, Result<u8, RetryConfigError>, u8); 6] = [
        (
            "reject_abc_from_initial",
            "abc",
            Err(RetryConfigError::InvalidFormat),
            3,
        ),
        ("update_valid_5", "5", Ok(5), 5),
        (
            "reject_abc_preserves_5",
            "abc",
            Err(RetryConfigError::InvalidFormat),
            5,
        ),
        ("update_explicit_zero", "0", Ok(0), 0),
        (
            "reject_11_preserves_0",
            "11",
            Err(RetryConfigError::OutOfRange),
            0,
        ),
        ("update_leading_zeros_10", "00010", Ok(10), 10),
    ];

    let mut steps = Vec::with_capacity(scenario.len());
    let mut all_passed = initial_passed;

    for (step, input, expected_result, expected_state) in scenario {
        let actual_result = target.apply_input(input);
        let actual_state = target.current_retries();
        let passed = actual_result == expected_result && actual_state == expected_state;
        if !passed {
            all_passed = false;
        }
        steps.push(StepCheck {
            step,
            input,
            expected_result,
            actual_result,
            expected_state,
            actual_state,
            passed,
        });
    }

    ContractReport {
        subject,
        initial_state,
        initial_passed,
        steps,
        all_passed,
    }
}
