#![forbid(unsafe_code)]

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ParseLimitError {
    Empty,
    InvalidNumber,
    MustBePositive,
}

pub fn parse_positive_limit(raw: &str) -> Result<u8, ParseLimitError> {
    if raw.is_empty() {
        return Err(ParseLimitError::Empty);
    }
    let parsed = raw
        .parse::<u8>()
        .map_err(|_| ParseLimitError::InvalidNumber)?;
    if parsed == 0 {
        return Err(ParseLimitError::MustBePositive);
    }
    Ok(parsed)
}
