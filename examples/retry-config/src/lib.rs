#![forbid(unsafe_code)]

//! In-memory retry count configuration sample for Modern Rust Guidelines.
//!
//! # Contract Summary
//!
//! - Default retry count is `3`.
//! - Valid range is `0..=10` inclusive, where `0` explicitly disables retries.
//! - Text inputs must be non-empty ASCII decimal digits (`'0'..='9'`), allowing
//!   arbitrary leading zeros and rejecting signs, whitespace, decimal points,
//!   and non-ASCII digits.
//! - Failed updates return a typed [`RetryConfigError`] and preserve the last
//!   successfully committed value.
//!
//! # Examples
//!
//! ```
//! use retry_config::{RetryConfig, RetryConfigError, RetryCount};
//!
//! let mut config = RetryConfig::new();
//! assert_eq!(config.max_retries(), 3);
//!
//! let updated = config.update_from_str("5");
//! assert_eq!(updated.map(RetryCount::get), Ok(5));
//! assert_eq!(config.max_retries(), 5);
//!
//! let rejected = config.update_from_str("abc");
//! assert_eq!(rejected, Err(RetryConfigError::InvalidFormat));
//! assert_eq!(config.max_retries(), 5);
//!
//! let disabled = config.update_from_str("0");
//! assert_eq!(disabled.map(RetryCount::get), Ok(0));
//! assert!(config.is_retry_disabled());
//! ```

use std::error::Error;
use std::fmt;
use std::str::FromStr;

/// Initial retry count when constructing a fresh [`RetryConfig`].
pub const DEFAULT_RETRIES: u8 = 3;

/// Minimum valid retry count (explicitly disables retries).
pub const MIN_RETRIES: u8 = 0;

/// Maximum valid retry count.
pub const MAX_RETRIES: u8 = 10;

/// Validated retry count guaranteed to lie within `0..=10`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct RetryCount(u8);

impl RetryCount {
    /// Constructs a [`RetryCount`] from a raw `u8` if it is within `0..=10`.
    pub const fn try_from_u8(value: u8) -> Result<Self, RetryConfigError> {
        if value > MAX_RETRIES {
            return Err(RetryConfigError::OutOfRange);
        }
        Ok(Self(value))
    }

    /// Parses a retry count from an ASCII decimal string according to the contract.
    pub fn parse(raw: &str) -> Result<Self, RetryConfigError> {
        parse_retry_count(raw)
    }

    /// Returns the validated numeric value in `0..=10`.
    pub const fn get(self) -> u8 {
        self.0
    }

    /// Returns `true` when retries are explicitly disabled (`0`).
    pub const fn is_disabled(self) -> bool {
        self.0 == 0
    }
}

impl Default for RetryCount {
    fn default() -> Self {
        Self(DEFAULT_RETRIES)
    }
}

impl fmt::Display for RetryCount {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}

impl TryFrom<u8> for RetryCount {
    type Error = RetryConfigError;

    fn try_from(value: u8) -> Result<Self, Self::Error> {
        Self::try_from_u8(value)
    }
}

impl FromStr for RetryCount {
    type Err = RetryConfigError;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        parse_retry_count(s)
    }
}

/// Typed domain errors returned when parsing or updating retry configuration.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RetryConfigError {
    /// Input string was empty.
    Empty,
    /// Input contained non-ASCII-digit characters (such as signs, spaces,
    /// decimal points, letters, or full-width digits).
    InvalidFormat,
    /// Input contained only ASCII digits, but its numeric value exceeded `10`.
    OutOfRange,
}

impl fmt::Display for RetryConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Empty => f.write_str("retry count input must not be empty"),
            Self::InvalidFormat => {
                f.write_str("retry count must contain only ASCII decimal digits")
            }
            Self::OutOfRange => f.write_str("retry count must be within 0..=10"),
        }
    }
}

impl Error for RetryConfigError {}

/// In-memory retry configuration enforcing atomic validation before state commit.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RetryConfig {
    max_retries: RetryCount,
}

impl RetryConfig {
    /// Creates a new configuration initialized to [`DEFAULT_RETRIES`] (`3`).
    pub const fn new() -> Self {
        Self {
            max_retries: RetryCount(DEFAULT_RETRIES),
        }
    }

    /// Returns the validated [`RetryCount`].
    pub const fn retry_count(&self) -> RetryCount {
        self.max_retries
    }

    /// Returns the current retry count as `u8`.
    pub const fn max_retries(&self) -> u8 {
        self.max_retries.get()
    }

    /// Returns `true` if retries are currently disabled (`0`).
    pub const fn is_retry_disabled(&self) -> bool {
        self.max_retries.is_disabled()
    }

    /// Validates `raw` and commits the updated retry count only on success.
    ///
    /// On error, the previously committed value remains unchanged.
    ///
    /// # Examples
    ///
    /// ```
    /// use retry_config::{RetryConfig, RetryConfigError, RetryCount};
    ///
    /// let mut config = RetryConfig::new();
    /// assert_eq!(config.update_from_str("00010").map(RetryCount::get), Ok(10));
    /// assert_eq!(config.update_from_str("11"), Err(RetryConfigError::OutOfRange));
    /// assert_eq!(config.max_retries(), 10);
    /// ```
    pub fn update_from_str(&mut self, raw: &str) -> Result<RetryCount, RetryConfigError> {
        let parsed = parse_retry_count(raw)?;
        self.max_retries = parsed;
        Ok(parsed)
    }
}

impl Default for RetryConfig {
    fn default() -> Self {
        Self::new()
    }
}

/// Parses a retry count string according to the `retry-config` business contract.
///
/// Validation order is deliberate:
/// 1. Reject empty input as [`RetryConfigError::Empty`].
/// 2. Verify every byte is an ASCII decimal digit; any invalid byte returns
///    [`RetryConfigError::InvalidFormat`], even after an arbitrarily long digit prefix.
/// 3. Strip leading `'0'` digits and check range `0..=10` without integer overflow.
pub fn parse_retry_count(raw: &str) -> Result<RetryCount, RetryConfigError> {
    if raw.is_empty() {
        return Err(RetryConfigError::Empty);
    }
    if !raw.bytes().all(|byte| byte.is_ascii_digit()) {
        return Err(RetryConfigError::InvalidFormat);
    }

    let trimmed = raw.trim_start_matches('0');
    if trimmed.is_empty() {
        return Ok(RetryCount(0));
    }
    if trimmed.len() > 2 {
        return Err(RetryConfigError::OutOfRange);
    }

    let mut value: u8 = 0;
    for byte in trimmed.bytes() {
        value = value * 10 + (byte - b'0');
    }

    RetryCount::try_from_u8(value)
}

#[cfg(test)]
mod tests {
    use super::{RetryConfig, RetryConfigError, RetryCount, parse_retry_count};

    #[test]
    fn default_config_starts_at_three_and_retries_enabled() {
        let config = RetryConfig::new();
        assert_eq!(config.max_retries(), 3);
        assert_eq!(config.retry_count().get(), 3);
        assert!(!config.is_retry_disabled());
        assert_eq!(RetryConfig::default(), config);
    }

    #[test]
    fn try_from_u8_enforces_upper_bound() {
        assert_eq!(RetryCount::try_from_u8(0).map(RetryCount::get), Ok(0));
        assert_eq!(RetryCount::try_from_u8(10).map(RetryCount::get), Ok(10));
        assert_eq!(
            RetryCount::try_from_u8(11),
            Err(RetryConfigError::OutOfRange)
        );
        assert_eq!(
            RetryCount::try_from(255u8),
            Err(RetryConfigError::OutOfRange)
        );
    }

    #[test]
    fn parse_handles_huge_leading_zeros_and_overflow_without_panicking() {
        let many_zeros_then_ten = format!("{}10", "0".repeat(256));
        assert_eq!(
            parse_retry_count(&many_zeros_then_ten).map(RetryCount::get),
            Ok(10)
        );

        let many_zeros_only = "0".repeat(512);
        assert_eq!(
            parse_retry_count(&many_zeros_only).map(RetryCount::get),
            Ok(0)
        );

        let huge_digits = "9".repeat(128);
        assert_eq!(
            parse_retry_count(&huge_digits),
            Err(RetryConfigError::OutOfRange)
        );

        let huge_digits_then_letter = format!("{}x", "9".repeat(128));
        assert_eq!(
            parse_retry_count(&huge_digits_then_letter),
            Err(RetryConfigError::InvalidFormat)
        );
    }
}
