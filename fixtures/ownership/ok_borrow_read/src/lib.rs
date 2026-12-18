#![forbid(unsafe_code)]

pub fn count_ascii_digits(raw: &str) -> usize {
    raw.bytes().filter(u8::is_ascii_digit).count()
}

pub fn borrow_then_reuse() -> (usize, usize) {
    let raw = String::from("005");
    let digits = count_ascii_digits(&raw);
    let len = raw.len();
    (digits, len)
}
