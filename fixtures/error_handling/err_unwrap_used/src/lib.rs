#![forbid(unsafe_code)]

pub fn parse_retries_unchecked(raw: &str) -> u8 {
    raw.parse::<u8>().unwrap() // EXPECTED_DIAG: clippy::unwrap_used
}
