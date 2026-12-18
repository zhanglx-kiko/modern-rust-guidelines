#![forbid(unsafe_code)]

//! In-memory label catalog sample for Modern Rust Guidelines (Ownership, Borrowing,
//! Lifetimes, and Clone Semantics).
//!
//! # Business Contract
//!
//! - A newly constructed [`LabelCatalog`] is empty; [`LabelCatalog::lookup`] and
//!   [`LabelCatalog::snapshot`] return `None` for any missing key.
//! - [`LabelCatalog::insert`] accepts owned `String` key and value arguments so the caller
//!   explicitly decides whether to transfer ownership or clone prior to insertion.
//!   Inserting a new key returns `None`; updating an existing key returns `Some(previous_value)`
//!   and never modifies other keys.
//! - Keys and values are stored and compared **verbatim** with no implicit whitespace trimming,
//!   ASCII/Unicode case folding, or Unicode normalization. Empty strings (`""`), surrounding
//!   whitespace (`" env "`), distinct casing (`"Env"` vs `"env"`), and arbitrary valid UTF-8
//!   text (including CJK) are preserved as distinct exact strings.
//! - [`LabelCatalog::lookup`] borrows `key` only for the duration of the lookup and returns a
//!   borrowed view (`Option<&str>`) tied strictly to `&self`, never to `key`. Callers may drop
//!   a temporary `String` key immediately after calling `lookup` and continue reading the view.
//! - [`LabelCatalog::snapshot`] explicitly allocates and returns an owned `Option<String>`
//!   snapshot that remains isolated from subsequent catalog updates and from dropping the catalog.
//!
//! # Examples
//!
//! Decoupled query lifetime, borrow-then-update sequencing, and isolated owned snapshots:
//!
//! ```
//! use label_catalog::LabelCatalog;
//!
//! let mut catalog = LabelCatalog::new();
//! assert_eq!(catalog.insert(String::from("env"), String::from("staging")), None);
//!
//! // Query using a short-lived temporary key; the returned &str borrows from `catalog`, not `key`.
//! let env_view = {
//!     let temp_key = format!("e{}", "nv");
//!     catalog.lookup(&temp_key)
//! };
//! assert_eq!(env_view, Some("staging"));
//!
//! // Capture an independent owned snapshot before updating the catalog.
//! let old_snapshot = catalog.snapshot("env");
//! assert_eq!(old_snapshot.as_deref(), Some("staging"));
//!
//! // Shared borrow `env_view` is no longer used, so mutable update succeeds.
//! assert_eq!(
//!     catalog.insert(String::from("env"), String::from("production")),
//!     Some(String::from("staging"))
//! );
//! assert_eq!(catalog.lookup("env"), Some("production"));
//! assert_eq!(old_snapshot.as_deref(), Some("staging"));
//! ```

use std::collections::BTreeMap;

/// Ordered in-memory key-value catalog demonstrating ownership transfer, independent
/// query lifetimes, and explicit snapshot isolation.
#[derive(Debug, Default, Clone, PartialEq, Eq)]
pub struct LabelCatalog {
    entries: BTreeMap<String, String>,
}

impl LabelCatalog {
    /// Creates an empty [`LabelCatalog`].
    pub fn new() -> Self {
        Self {
            entries: BTreeMap::new(),
        }
    }

    /// Returns the number of stored label entries.
    pub fn len(&self) -> usize {
        self.entries.len()
    }

    /// Returns `true` when the catalog stores no label entries.
    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }

    /// Inserts or updates a label entry using owned `key` and `value`.
    ///
    /// Returns `None` if `key` was not previously present, or `Some(previous_value)`
    /// when replacing an existing label. Other keys remain untouched.
    pub fn insert(&mut self, key: String, value: String) -> Option<String> {
        self.entries.insert(key, value)
    }

    /// Looks up a label value by borrowed `key`, returning a view tied strictly to `&self`.
    ///
    /// By Rust's method lifetime elision rules, the return lifetime is tied to `&self`
    /// rather than `key` (`fn lookup<'a, 'b>(&'a self, key: &'b str) -> Option<&'a str>`),
    /// allowing callers to drop temporary query keys while keeping the returned slice.
    ///
    /// # Examples
    ///
    /// ```
    /// use label_catalog::LabelCatalog;
    ///
    /// let mut catalog = LabelCatalog::new();
    /// catalog.insert(String::from("region"), String::from("cn-east-1"));
    ///
    /// let view = {
    ///     let key = String::from("region");
    ///     catalog.lookup(&key)
    /// };
    /// assert_eq!(view, Some("cn-east-1"));
    /// ```
    pub fn lookup(&self, key: &str) -> Option<&str> {
        self.entries.get(key).map(String::as_str)
    }

    /// Returns an independent owned `String` snapshot of the current value for `key`.
    ///
    /// Unlike [`LabelCatalog::lookup`], the returned `String` owns its buffer and stays
    /// unchanged after subsequent [`LabelCatalog::insert`] calls or after dropping `self`.
    ///
    /// # Examples
    ///
    /// ```
    /// use label_catalog::LabelCatalog;
    ///
    /// let mut catalog = LabelCatalog::new();
    /// catalog.insert(String::from("tier"), String::from("canary"));
    ///
    /// let saved = catalog.snapshot("tier");
    /// catalog.insert(String::from("tier"), String::from("stable"));
    /// drop(catalog);
    ///
    /// assert_eq!(saved.as_deref(), Some("canary"));
    /// ```
    pub fn snapshot(&self, key: &str) -> Option<String> {
        self.entries.get(key).cloned()
    }

    /// Borrows all entries in deterministic lexicographic key order without allocating.
    pub fn iter(&self) -> impl Iterator<Item = (&str, &str)> {
        self.entries
            .iter()
            .map(|(key, value)| (key.as_str(), value.as_str()))
    }
}

/// Returns the longest valid UTF-8 prefix of `raw` whose byte length is at most `max_bytes`.
///
/// Uses [`str::is_char_boundary`] (stable since Rust 1.9.0; MSRV 1.85.0 compatible) instead of
/// `str::floor_char_boundary` (stabilized later in Rust 1.91.0) so multi-byte UTF-8 text such as
/// Chinese characters or emoji never panics on invalid byte-index slicing.
///
/// # Examples
///
/// ```
/// use label_catalog::safe_utf8_prefix;
///
/// assert_eq!(safe_utf8_prefix("凌霄规范", 6), "凌霄");
/// assert_eq!(safe_utf8_prefix("凌霄规范", 7), "凌霄");
/// assert_eq!(safe_utf8_prefix("凌霄规范", 0), "");
/// ```
pub fn safe_utf8_prefix(raw: &str, max_bytes: usize) -> &str {
    if max_bytes >= raw.len() {
        return raw;
    }
    let mut end = max_bytes;
    while end > 0 && !raw.is_char_boundary(end) {
        end -= 1;
    }
    raw.get(..end).unwrap_or_default()
}

#[cfg(test)]
mod tests {
    use super::LabelCatalog;

    #[test]
    fn empty_catalog_starts_empty_and_returns_none() {
        let catalog = LabelCatalog::new();
        assert!(catalog.is_empty());
        assert_eq!(catalog.len(), 0);
        assert_eq!(catalog.lookup("env"), None);
        assert_eq!(catalog.snapshot("env"), None);
        assert_eq!(LabelCatalog::default(), catalog);
    }

    #[test]
    fn insert_and_update_preserve_previous_value_and_other_entries() {
        let mut catalog = LabelCatalog::new();
        assert_eq!(
            catalog.insert(String::from("service"), String::from("billing")),
            None
        );
        assert_eq!(
            catalog.insert(String::from("region"), String::from("cn-north-1")),
            None
        );
        assert_eq!(catalog.len(), 2);
        assert!(!catalog.is_empty());

        let prev = catalog.insert(String::from("service"), String::from("ledger"));
        assert_eq!(prev, Some(String::from("billing")));
        assert_eq!(catalog.len(), 2);
        assert_eq!(catalog.lookup("service"), Some("ledger"));
        assert_eq!(catalog.lookup("region"), Some("cn-north-1"));
    }

    #[test]
    fn verbatim_keys_distinguish_empty_case_and_whitespace() {
        let mut catalog = LabelCatalog::new();
        catalog.insert(String::new(), String::from("empty-key"));
        catalog.insert(String::from("env"), String::from("lower"));
        catalog.insert(String::from("Env"), String::from("capitalized"));
        catalog.insert(String::from(" env "), String::from("padded"));

        assert_eq!(catalog.len(), 4);
        assert_eq!(catalog.lookup(""), Some("empty-key"));
        assert_eq!(catalog.lookup("env"), Some("lower"));
        assert_eq!(catalog.lookup("Env"), Some("capitalized"));
        assert_eq!(catalog.lookup(" env "), Some("padded"));
        assert_eq!(catalog.lookup("ENV"), None);
    }
}
