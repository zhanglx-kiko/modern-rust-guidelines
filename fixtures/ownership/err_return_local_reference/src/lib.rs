#![forbid(unsafe_code)]

pub fn build_dangling_label<'a>(namespace: &str, name: &str) -> &'a str {
    let local = format!("{namespace}:{name}");
    local.as_str() // EXPECTED_DIAG: E0515
}
