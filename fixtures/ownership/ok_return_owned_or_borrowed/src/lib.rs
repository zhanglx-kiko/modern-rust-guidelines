#![forbid(unsafe_code)]

pub struct LabelEntry {
    value: String,
}

impl LabelEntry {
    pub fn new(value: String) -> Self {
        Self { value }
    }

    pub fn value(&self) -> &str {
        &self.value
    }
}

pub fn forward_borrowed_view(raw: &str) -> &str {
    let local_view: &str = raw.trim();
    local_view
}

pub fn build_owned_label(namespace: &str, name: &str) -> String {
    format!("{namespace}:{name}")
}
