#![forbid(unsafe_code)]

pub fn parse_retries_with_expect(raw: &str) -> u8 {
    raw.parse::<u8>().expect("retry count must be a valid u8") // EXPECTED_DIAG: clippy::expect_used
}
