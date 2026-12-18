#![forbid(unsafe_code)]

pub fn inspect_then_replace(label: &mut String, replacement: &str) -> usize {
    let preview: &str = label.as_str();
    let previous_len = preview.len();
    label.clear();
    label.push_str(replacement);
    previous_len
}
