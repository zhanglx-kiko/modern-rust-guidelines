#![forbid(unsafe_code)]

//! In-memory byte quota ledger sample for Modern Rust Guidelines (Numeric Types,
//! Numeric Conversions, and Integer Overflow Strategies).
//!
//! # Domain Units and Invariants
//!
//! - All storage limits and usage quantities are measured in **exact unsigned bytes**
//!   and represented by [`ByteCount`] (backed by fixed-width `u64`, suitable for
//!   cross-platform storage and protocol boundaries).
//! - [`QuotaLedger`] enforces the invariant `0 <= used <= limit` at all times.
//! - Recording usage validates input conversion, checked integer arithmetic (`checked_add`
//!   / `checked_mul`), and quota bounds **before** mutating `used`. Any failure returns a
//!   typed [`QuotaError`] and preserves the previously committed usage unchanged.
//! - Releasing/reclaiming usage via [`QuotaLedger::release_usage_saturating`] explicitly
//!   uses saturating subtraction (`saturating_sub`) to clamp reclaimed usage at `0` bytes.
//! - Converting byte counts into platform-dependent `usize` for in-memory buffer sizing
//!   uses explicit fallible [`TryFrom`] conversions rather than truncating `as` casts.
//!
//! # Examples
//!
//! ```
//! use quota_ledger::{ByteCount, QuotaError, QuotaLedger};
//!
//! let mut ledger = QuotaLedger::new(ByteCount::new(1024));
//! assert_eq!(ledger.used(), ByteCount::new(0));
//! assert_eq!(ledger.remaining(), ByteCount::new(1024));
//!
//! assert_eq!(ledger.record_usage(ByteCount::new(400)), Ok(ByteCount::new(400)));
//! assert_eq!(
//!     ledger.record_usage(ByteCount::new(700)),
//!     Err(QuotaError::QuotaExceeded {
//!         attempted_used: ByteCount::new(1100),
//!         limit: ByteCount::new(1024),
//!     })
//! );
//! // Failed recording preserves the previously committed state.
//! assert_eq!(ledger.used(), ByteCount::new(400));
//! assert_eq!(ledger.remaining(), ByteCount::new(624));
//! ```

use std::error::Error;
use std::fmt;

/// Non-negative quantity of bytes backed by fixed-width `u64`.
///
/// Using a dedicated unit type prevents accidentally mixing raw byte counts with
/// unrelated integer quantities while keeping exact `u64` width independent of
/// target pointer size.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct ByteCount(u64);

impl ByteCount {
    /// Zero bytes.
    pub const ZERO: Self = Self(0);

    /// Maximum representable byte count (`u64::MAX`).
    pub const MAX: Self = Self(u64::MAX);

    /// Wraps a fixed-width `u64` byte quantity.
    pub const fn new(bytes: u64) -> Self {
        Self(bytes)
    }

    /// Returns the underlying fixed-width `u64` byte count.
    pub const fn as_u64(self) -> u64 {
        self.0
    }

    /// Fallibly converts a signed `i64` byte count, rejecting negative values.
    pub fn try_from_i64(bytes: i64) -> Result<Self, QuotaError> {
        u64::try_from(bytes)
            .map(Self)
            .map_err(|_| QuotaError::NegativeByteCount)
    }

    /// Fallibly narrows an external wide `u128` byte count into `u64`, rejecting
    /// values above [`u64::MAX`] instead of silently truncating.
    pub fn try_from_u128(bytes: u128) -> Result<Self, QuotaError> {
        u64::try_from(bytes)
            .map(Self)
            .map_err(|_| QuotaError::ByteCountOutOfRange)
    }

    /// Fallibly converts this fixed-width byte count into platform-dependent `usize`
    /// for in-memory buffer sizing or indexing.
    pub fn try_to_buffer_len(self) -> Result<usize, QuotaError> {
        usize::try_from(self.0).map_err(|_| QuotaError::PlatformLengthOverflow)
    }
}

impl From<u32> for ByteCount {
    fn from(value: u32) -> Self {
        Self(u64::from(value))
    }
}

impl From<u64> for ByteCount {
    fn from(value: u64) -> Self {
        Self(value)
    }
}

impl TryFrom<i64> for ByteCount {
    type Error = QuotaError;

    fn try_from(value: i64) -> Result<Self, Self::Error> {
        Self::try_from_i64(value)
    }
}

impl TryFrom<u128> for ByteCount {
    type Error = QuotaError;

    fn try_from(value: u128) -> Result<Self, Self::Error> {
        Self::try_from_u128(value)
    }
}

impl TryFrom<ByteCount> for usize {
    type Error = QuotaError;

    fn try_from(value: ByteCount) -> Result<Self, Self::Error> {
        value.try_to_buffer_len()
    }
}

impl fmt::Display for ByteCount {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{} B", self.0)
    }
}

/// Fallibly converts an external unsigned byte count (`u128`) into a platform-sized
/// memory buffer length (`usize`).
///
/// Accepting `u128` allows callers and tests on both 32-bit and 64-bit targets to
/// exercise out-of-range platform length checks without silent `as usize` truncation.
///
/// # Examples
///
/// ```
/// use quota_ledger::{QuotaError, try_byte_count_to_usize};
///
/// assert_eq!(try_byte_count_to_usize(4096), Ok(4096usize));
/// let too_large = u128::from(u64::MAX) + 1;
/// assert_eq!(
///     try_byte_count_to_usize(too_large),
///     Err(QuotaError::PlatformLengthOverflow)
/// );
/// ```
pub fn try_byte_count_to_usize(bytes: u128) -> Result<usize, QuotaError> {
    usize::try_from(bytes).map_err(|_| QuotaError::PlatformLengthOverflow)
}

/// Typed domain errors returned by numeric conversions and quota operations.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum QuotaError {
    /// A signed input was negative and cannot represent a byte quantity.
    NegativeByteCount,
    /// An unsigned input exceeded the fixed-width `u64` byte range.
    ByteCountOutOfRange,
    /// A byte count could not fit in the target platform's `usize` memory width.
    PlatformLengthOverflow,
    /// Integer addition or multiplication overflowed `u64`.
    ArithmeticOverflow,
    /// Resulting usage is representable in `u64` but exceeds the configured quota limit.
    QuotaExceeded {
        /// Total usage that would have resulted if committed.
        attempted_used: ByteCount,
        /// Configured upper quota limit.
        limit: ByteCount,
    },
    /// Chunk size divisor was zero.
    ZeroChunkSize,
}

impl fmt::Display for QuotaError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NegativeByteCount => f.write_str("byte count must not be negative"),
            Self::ByteCountOutOfRange => f.write_str("byte count exceeds u64 range"),
            Self::PlatformLengthOverflow => {
                f.write_str("byte count exceeds target platform usize length")
            }
            Self::ArithmeticOverflow => f.write_str("byte usage calculation overflowed u64"),
            Self::QuotaExceeded {
                attempted_used,
                limit,
            } => write!(
                f,
                "quota exceeded: attempted usage {attempted_used} exceeds limit {limit}"
            ),
            Self::ZeroChunkSize => f.write_str("chunk size must be greater than zero"),
        }
    }
}

impl Error for QuotaError {}

/// Stateful byte quota tracker preserving `0 <= used <= limit` across all operations.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct QuotaLedger {
    limit: ByteCount,
    used: ByteCount,
}

impl QuotaLedger {
    /// Creates a fresh ledger with `used == 0` and the given `limit`.
    pub const fn new(limit: ByteCount) -> Self {
        Self {
            limit,
            used: ByteCount::ZERO,
        }
    }

    /// Returns the configured quota limit.
    pub const fn limit(&self) -> ByteCount {
        self.limit
    }

    /// Returns the currently committed byte usage.
    pub const fn used(&self) -> ByteCount {
        self.used
    }

    /// Returns remaining available bytes (`limit - used`).
    pub const fn remaining(&self) -> ByteCount {
        ByteCount(self.limit.0.saturating_sub(self.used.0))
    }

    /// Atomically records additional `delta` bytes of usage.
    ///
    /// Performs checked addition and quota bound validation before updating state.
    /// On [`QuotaError::ArithmeticOverflow`] or [`QuotaError::QuotaExceeded`], the
    /// committed `used` value remains unchanged.
    ///
    /// # Examples
    ///
    /// ```
    /// use quota_ledger::{ByteCount, QuotaError, QuotaLedger};
    ///
    /// let mut ledger = QuotaLedger::new(ByteCount::MAX);
    /// assert_eq!(
    ///     ledger.record_usage(ByteCount::new(u64::MAX - 5)),
    ///     Ok(ByteCount::new(u64::MAX - 5))
    /// );
    /// assert_eq!(
    ///     ledger.record_usage(ByteCount::new(10)),
    ///     Err(QuotaError::ArithmeticOverflow)
    /// );
    /// assert_eq!(ledger.used(), ByteCount::new(u64::MAX - 5));
    /// ```
    pub fn record_usage(&mut self, delta: ByteCount) -> Result<ByteCount, QuotaError> {
        let next_used = self
            .used
            .0
            .checked_add(delta.0)
            .ok_or(QuotaError::ArithmeticOverflow)?;
        if next_used > self.limit.0 {
            return Err(QuotaError::QuotaExceeded {
                attempted_used: ByteCount(next_used),
                limit: self.limit,
            });
        }
        self.used = ByteCount(next_used);
        Ok(self.used)
    }

    /// Converts a signed `i64` byte delta fallibly, then atomically records usage.
    pub fn record_usage_i64(&mut self, delta_bytes: i64) -> Result<ByteCount, QuotaError> {
        let delta = ByteCount::try_from(delta_bytes)?;
        self.record_usage(delta)
    }

    /// Narrows a wide unsigned `u128` byte delta fallibly, then atomically records usage.
    pub fn record_usage_u128(&mut self, delta_bytes: u128) -> Result<ByteCount, QuotaError> {
        let delta = ByteCount::try_from(delta_bytes)?;
        self.record_usage(delta)
    }

    /// Records `count` chunks of `chunk_bytes` each using checked multiplication and addition.
    pub fn record_repeated_chunks(
        &mut self,
        chunk_bytes: ByteCount,
        count: u64,
    ) -> Result<ByteCount, QuotaError> {
        let total = chunk_bytes
            .0
            .checked_mul(count)
            .ok_or(QuotaError::ArithmeticOverflow)?;
        self.record_usage(ByteCount(total))
    }

    /// Releases reclaimed bytes using explicit saturating subtraction, clamping at `0 B`.
    ///
    /// Unlike [`Self::record_usage`], clamping reclaimed usage to zero is an intentional
    /// domain rule and is therefore named explicitly after its saturating behavior.
    pub fn release_usage_saturating(&mut self, freed: ByteCount) -> ByteCount {
        self.used = ByteCount(self.used.0.saturating_sub(freed.0));
        self.used
    }

    /// Computes how many whole chunks of `chunk_size` fit in remaining quota.
    ///
    /// Rejects `0 B` with [`QuotaError::ZeroChunkSize`] instead of panicking on division by zero.
    pub fn whole_chunks_remaining(&self, chunk_size: ByteCount) -> Result<u64, QuotaError> {
        self.remaining()
            .0
            .checked_div(chunk_size.0)
            .ok_or(QuotaError::ZeroChunkSize)
    }
}

#[cfg(test)]
mod tests {
    use super::{ByteCount, QuotaError, QuotaLedger, try_byte_count_to_usize};

    #[test]
    fn fresh_ledger_starts_at_zero_and_matches_limit() {
        let ledger = QuotaLedger::new(ByteCount::new(4096));
        assert_eq!(ledger.limit(), ByteCount::new(4096));
        assert_eq!(ledger.used(), ByteCount::ZERO);
        assert_eq!(ledger.remaining(), ByteCount::new(4096));
        assert_eq!(ledger.limit().to_string(), "4096 B");
    }

    #[test]
    fn infallible_and_fallible_byte_count_conversions_enforce_bounds() {
        assert_eq!(ByteCount::from(u32::MAX), ByteCount::new(4_294_967_295));
        assert_eq!(ByteCount::try_from(0i64), Ok(ByteCount::ZERO));
        assert_eq!(
            ByteCount::try_from(-1i64),
            Err(QuotaError::NegativeByteCount)
        );
        assert_eq!(
            ByteCount::try_from(u128::from(u64::MAX) + 1),
            Err(QuotaError::ByteCountOutOfRange)
        );
        assert_eq!(try_byte_count_to_usize(0), Ok(0));
    }

    #[test]
    fn whole_chunks_remaining_handles_valid_and_zero_divisors() {
        let mut ledger = QuotaLedger::new(ByteCount::new(1000));
        assert_eq!(
            ledger.record_usage(ByteCount::new(250)),
            Ok(ByteCount::new(250))
        );
        assert_eq!(ledger.whole_chunks_remaining(ByteCount::new(200)), Ok(3));
        assert_eq!(
            ledger.whole_chunks_remaining(ByteCount::ZERO),
            Err(QuotaError::ZeroChunkSize)
        );
    }
}
