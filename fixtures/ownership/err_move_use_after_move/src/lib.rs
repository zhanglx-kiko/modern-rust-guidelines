#![forbid(unsafe_code)]

pub fn consume_owned(raw: String) -> usize {
    raw.len()
}

pub fn use_after_move() -> (usize, usize) {
    let raw = String::from("005");
    let first = consume_owned(raw);
    let second = raw.len(); // EXPECTED_DIAG: E0382
    (first, second)
}
