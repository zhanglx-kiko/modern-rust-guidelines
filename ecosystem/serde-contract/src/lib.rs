#![forbid(unsafe_code)]

//! Isolated Serde protocol & configuration contract sample adapting `retry-config`.
//!
//! # Ecosystem Scope
//!
//! This crate lives in the isolated `ecosystem/` Cargo workspace so the root `examples/`
//! workspace remains pure-stdlib with zero third-party dependencies. Serialization attributes
//! (`deny_unknown_fields`, `default`, `try_from`, custom `PatchField` deserialization) reflect
//! **Serde 1.x ecosystem behavior** (`ECOSYSTEM`) over self-describing formats such as JSON.
//!
//! # Examples
//!
//! ```
//! use serde_contract::{PatchField, RetryPolicyPatch, RetryPolicyState, parse_strict_file_config};
//!
//! let strict = parse_strict_file_config(r#"{"max_retries": 5}"#);
//! assert!(strict.is_ok());
//!
//! let mut state = RetryPolicyState::default();
//! let patch: Result<RetryPolicyPatch, _> = serde_json::from_str(r#"{"label": null}"#);
//! assert!(patch.is_ok());
//! if let Ok(patch) = patch {
//!     assert_eq!(patch.max_retries, PatchField::Absent);
//!     assert_eq!(patch.label, PatchField::Null);
//!     assert!(state.apply_patch(patch).is_ok());
//!     assert_eq!(state.max_retries(), 3);
//!     assert_eq!(state.label(), None);
//! }
//! ```

use std::error::Error;
use std::fmt;

use retry_config::{DEFAULT_RETRIES, RetryConfigError, RetryCount};
use serde::{Deserialize, Deserializer, Serialize};

/// Three-state PATCH field distinguishing omitted field, explicit JSON `null`, and explicit value.
///
/// Ordinary `Option<T>` cannot distinguish `{}` (field omitted) from `{"field": null}` (explicitly
/// cleared) in JSON. Combining `#[serde(default, deserialize_with = "deserialize_patch_field")]`
/// with [`PatchField`] makes all three states unambiguous:
/// - Field omitted -> `Default::default()` produces [`PatchField::Absent`].
/// - Field present as `null` -> `Option::<T>::deserialize` yields `None` -> [`PatchField::Null`].
/// - Field present with value `v` -> `Option::<T>::deserialize` yields `Some(v)` -> [`PatchField::Value(v)`].
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum PatchField<T> {
    #[default]
    Absent,
    Null,
    Value(T),
}

/// Custom Serde deserializer turning present `null` into [`PatchField::Null`] and present values
/// into [`PatchField::Value`]. Must be paired with `#[serde(default)]` on the struct field so
/// absent fields yield [`PatchField::Absent`].
pub fn deserialize_patch_field<'de, D, T>(deserializer: D) -> Result<PatchField<T>, D::Error>
where
    D: Deserializer<'de>,
    T: Deserialize<'de>,
{
    match Option::<T>::deserialize(deserializer)? {
        Some(value) => Ok(PatchField::Value(value)),
        None => Ok(PatchField::Null),
    }
}

/// Raw strict configuration file DTO: rejects unknown/misspelled fields and requires `max_retries`.
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct RawStrictRetryFileConfig {
    max_retries: u8,
    #[serde(default)]
    label: Option<String>,
}

/// Domain-validated strict file configuration constructed exclusively through `TryFrom`.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "RawStrictRetryFileConfig")]
pub struct StrictRetryFileConfig {
    #[serde(serialize_with = "serialize_retry_count")]
    max_retries: RetryCount,
    label: Option<String>,
}

fn serialize_retry_count<S>(count: &RetryCount, serializer: S) -> Result<S::Ok, S::Error>
where
    S: serde::Serializer,
{
    serializer.serialize_u8(count.get())
}

impl TryFrom<RawStrictRetryFileConfig> for StrictRetryFileConfig {
    type Error = RetryConfigError;

    fn try_from(raw: RawStrictRetryFileConfig) -> Result<Self, Self::Error> {
        let max_retries = RetryCount::try_from_u8(raw.max_retries)?;
        Ok(Self {
            max_retries,
            label: raw.label,
        })
    }
}

impl StrictRetryFileConfig {
    /// Returns the validated retry count (`0..=10`).
    pub const fn max_retries(&self) -> RetryCount {
        self.max_retries
    }

    /// Returns the optional descriptive label.
    pub fn label(&self) -> Option<&str> {
        self.label.as_deref()
    }
}

/// Forward-compatible API request DTO: unknown extra fields are ignored to allow additive evolution,
/// while required `max_retries` still validates strictly via `TryFrom`.
#[derive(Debug, Deserialize)]
struct RawCompatibleApiRequest {
    max_retries: u8,
    #[serde(default)]
    note: Option<String>,
}

/// Domain-validated forward-compatible API request.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "RawCompatibleApiRequest")]
pub struct CompatibleApiRequest {
    #[serde(serialize_with = "serialize_retry_count")]
    max_retries: RetryCount,
    #[serde(skip_serializing_if = "Option::is_none")]
    note: Option<String>,
}

impl TryFrom<RawCompatibleApiRequest> for CompatibleApiRequest {
    type Error = RetryConfigError;

    fn try_from(raw: RawCompatibleApiRequest) -> Result<Self, Self::Error> {
        let max_retries = RetryCount::try_from_u8(raw.max_retries)?;
        Ok(Self {
            max_retries,
            note: raw.note,
        })
    }
}

impl CompatibleApiRequest {
    /// Returns the validated retry count (`0..=10`).
    pub const fn max_retries(&self) -> RetryCount {
        self.max_retries
    }

    /// Returns the optional request note.
    pub fn note(&self) -> Option<&str> {
        self.note.as_deref()
    }
}

/// Partial update (PATCH) payload accurately separating absent, explicit `null`, and explicit value.
#[derive(Debug, Clone, PartialEq, Eq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RetryPolicyPatch {
    #[serde(default, deserialize_with = "deserialize_patch_field")]
    pub max_retries: PatchField<u8>,
    #[serde(default, deserialize_with = "deserialize_patch_field")]
    pub label: PatchField<String>,
}

/// Domain errors returned when applying a [`RetryPolicyPatch`].
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum PatchError {
    /// A non-nullable field (`max_retries`) received explicit JSON `null`.
    NullNotAllowed(&'static str),
    /// A provided label was empty or whitespace-only.
    EmptyLabel,
    /// Underlying `retry-config` domain validation error (e.g. out-of-range retry count).
    Domain(RetryConfigError),
}

impl fmt::Display for PatchError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NullNotAllowed(field) => write!(f, "field '{field}' cannot be explicitly null"),
            Self::EmptyLabel => f.write_str("label must not be empty when explicitly set"),
            Self::Domain(err) => write!(f, "invalid retry configuration value: {err}"),
        }
    }
}

impl Error for PatchError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            Self::Domain(err) => Some(err),
            Self::NullNotAllowed(_) | Self::EmptyLabel => None,
        }
    }
}

/// Mutable retry policy state enforcing atomic validate-before-commit on PATCH updates.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RetryPolicyState {
    max_retries: RetryCount,
    label: Option<String>,
}

impl Default for RetryPolicyState {
    fn default() -> Self {
        Self {
            max_retries: RetryCount::default(),
            label: Some(String::from("default-policy")),
        }
    }
}

impl RetryPolicyState {
    /// Returns current validated retry count.
    pub const fn max_retries(&self) -> u8 {
        self.max_retries.get()
    }

    /// Returns current optional label.
    pub fn label(&self) -> Option<&str> {
        self.label.as_deref()
    }

    /// Validates ALL fields in `patch` before mutating `self`; any error leaves state untouched.
    pub fn apply_patch(&mut self, patch: RetryPolicyPatch) -> Result<(), PatchError> {
        let next_retries = match patch.max_retries {
            PatchField::Absent => self.max_retries,
            PatchField::Null => return Err(PatchError::NullNotAllowed("max_retries")),
            PatchField::Value(raw) => RetryCount::try_from_u8(raw).map_err(PatchError::Domain)?,
        };

        let next_label = match patch.label {
            PatchField::Absent => self.label.clone(),
            PatchField::Null => None,
            PatchField::Value(text) => {
                if text.trim().is_empty() {
                    return Err(PatchError::EmptyLabel);
                }
                Some(text)
            }
        };

        // Atomic commit only after every field passes validation.
        self.max_retries = next_retries;
        self.label = next_label;
        Ok(())
    }
}

/// Parses a strict JSON configuration file enforcing `deny_unknown_fields` and domain range `0..=10`.
pub fn parse_strict_file_config(json: &str) -> Result<StrictRetryFileConfig, serde_json::Error> {
    serde_json::from_str(json)
}

/// Parses a forward-compatible JSON API payload allowing unknown extra fields while validating range.
pub fn parse_compatible_api_request(json: &str) -> Result<CompatibleApiRequest, serde_json::Error> {
    serde_json::from_str(json)
}

/// Re-export initial default constant for consumer visibility.
pub const INITIAL_DEFAULT_RETRIES: u8 = DEFAULT_RETRIES;

#[cfg(test)]
mod tests {
    use super::{INITIAL_DEFAULT_RETRIES, RetryPolicyState};

    #[test]
    fn default_policy_starts_at_retry_config_initial_default() {
        let state = RetryPolicyState::default();
        assert_eq!(state.max_retries(), INITIAL_DEFAULT_RETRIES);
        assert_eq!(state.label(), Some("default-policy"));
    }
}
