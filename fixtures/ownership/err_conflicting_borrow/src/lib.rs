#![forbid(unsafe_code)]

pub fn mutate_while_shared_borrow_active(label: &mut String) -> usize {
    let preview: &str = label.as_str();
    label.clear(); // EXPECTED_DIAG: E0502
    preview.len()
}
