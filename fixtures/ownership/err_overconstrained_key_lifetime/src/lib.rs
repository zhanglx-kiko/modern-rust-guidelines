#![forbid(unsafe_code)]

use std::collections::BTreeMap;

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

pub fn measure_lookup_after_key_drop(
    catalog: &OverconstrainedCatalog,
    suffix: &str,
) -> Option<usize> {
    let view = {
        let temp_key = format!("env-{suffix}");
        catalog.lookup(&temp_key) // EXPECTED_DIAG: E0597
    };
    view.map(str::len)
}
