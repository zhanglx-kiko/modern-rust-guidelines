#![forbid(unsafe_code)]

use std::collections::BTreeMap;

/// Scenario A (D05): Overconstrained API definition itself is valid Rust and compiles
/// cleanly until a caller passes a shorter-lived query key than the returned view.
pub struct OverconstrainedCatalog {
    entries: BTreeMap<String, String>,
}

impl OverconstrainedCatalog {
    pub fn new() -> Self {
        Self {
            entries: BTreeMap::new(),
        }
    }

    pub fn lookup<'a>(&'a self, key: &'a str) -> Option<&'a str> {
        self.entries.get(key).map(String::as_str)
    }
}

impl Default for OverconstrainedCatalog {
    fn default() -> Self {
        Self::new()
    }
}

/// Scenario C (D07): Decoupled query lifetime lets callers drop a temporary key while
/// continuing to use the returned `&str` tied strictly to `&self`.
pub struct IndependentCatalog {
    entries: BTreeMap<String, String>,
}

impl IndependentCatalog {
    pub fn new() -> Self {
        Self {
            entries: BTreeMap::new(),
        }
    }

    pub fn insert(&mut self, key: String, value: String) -> Option<String> {
        self.entries.insert(key, value)
    }

    pub fn lookup(&self, key: &str) -> Option<&str> {
        self.entries.get(key).map(String::as_str)
    }
}

impl Default for IndependentCatalog {
    fn default() -> Self {
        Self::new()
    }
}

pub fn measure_lookup_after_key_drop(catalog: &IndependentCatalog, suffix: &str) -> Option<usize> {
    let view = {
        let temp_key = format!("env-{suffix}");
        catalog.lookup(&temp_key)
    };
    view.map(str::len)
}
