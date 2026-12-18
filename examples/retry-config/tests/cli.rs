#![forbid(unsafe_code)]

use std::error::Error;
use std::ffi::OsString;
use std::process::Command;

const BIN_PATH: &str = env!("CARGO_BIN_EXE_retry-config");

fn run_bin(args: &[OsString]) -> Result<(Option<i32>, String, String), Box<dyn Error>> {
    let output = Command::new(BIN_PATH).args(args).output()?;
    let stdout = String::from_utf8(output.stdout)?;
    let stderr = String::from_utf8(output.stderr)?;
    Ok((output.status.code(), stdout, stderr))
}

#[test]
fn cli_accepts_valid_inputs_and_outputs_retries() -> Result<(), Box<dyn Error>> {
    let cases = [
        ("5", "retries=5"),
        ("0", "retries=0"),
        ("00010", "retries=10"),
    ];

    for (arg, expected_line) in cases {
        let (code, stdout, stderr) = run_bin(&[OsString::from(arg)])?;
        assert_eq!(code, Some(0), "arg {arg:?} should exit with code 0");
        assert_eq!(stdout.trim_end_matches(['\r', '\n']), expected_line);
        assert!(
            stderr.is_empty(),
            "arg {arg:?} should not write stderr, got: {stderr:?}"
        );
    }
    Ok(())
}

#[test]
fn cli_rejects_invalid_inputs_with_exit_code_2_and_no_panic() -> Result<(), Box<dyn Error>> {
    let cases = [
        ("abc", "InvalidFormat"),
        ("", "Empty"),
        ("-1", "InvalidFormat"),
        (" 3 ", "InvalidFormat"),
        ("11", "OutOfRange"),
        ("99999999999999999999999999999999", "OutOfRange"),
    ];

    for (arg, expected_category) in cases {
        let (code, stdout, stderr) = run_bin(&[OsString::from(arg)])?;
        assert_eq!(code, Some(2), "arg {arg:?} should exit with code 2");
        assert!(
            stdout.is_empty(),
            "failed arg {arg:?} must not emit stdout, got: {stdout:?}"
        );
        assert!(
            stderr.contains(expected_category),
            "stderr for {arg:?} should mention {expected_category}, got: {stderr:?}"
        );
        assert!(
            !stderr.contains("panicked"),
            "CLI must not panic on {arg:?}, got: {stderr:?}"
        );
        assert!(
            !stderr.contains("retries="),
            "stderr must not contain success payload, got: {stderr:?}"
        );
    }
    Ok(())
}

#[test]
fn cli_reports_usage_error_for_missing_or_extra_arguments() -> Result<(), Box<dyn Error>> {
    let missing_args: Vec<OsString> = Vec::new();
    let (code, stdout, stderr) = run_bin(&missing_args)?;
    assert_eq!(code, Some(64));
    assert!(stdout.is_empty());
    assert!(stderr.contains("usage: retry-config <retries (0..=10)>"));
    assert!(!stderr.contains("panicked"));

    let extra_args = vec![OsString::from("5"), OsString::from("6")];
    let (code, stdout, stderr) = run_bin(&extra_args)?;
    assert_eq!(code, Some(64));
    assert!(stdout.is_empty());
    assert!(stderr.contains("usage: retry-config <retries (0..=10)>"));
    assert!(!stderr.contains("panicked"));
    Ok(())
}

#[test]
fn cli_handles_non_unicode_os_argument_without_panicking() -> Result<(), Box<dyn Error>> {
    #[cfg(windows)]
    let invalid_arg = {
        use std::os::windows::ffi::OsStringExt;
        OsString::from_wide(&[0x0061, 0xD800])
    };

    #[cfg(unix)]
    let invalid_arg = {
        use std::os::unix::ffi::OsStringExt;
        OsString::from_vec(vec![b'a', 0xFF])
    };

    #[cfg(not(any(windows, unix)))]
    let invalid_arg = OsString::from("abc");

    let (code, stdout, stderr) = run_bin(&[invalid_arg])?;
    assert_eq!(code, Some(2));
    assert!(stdout.is_empty());
    assert!(
        stderr.contains("InvalidFormat"),
        "expected InvalidFormat for non-Unicode argument, got: {stderr:?}"
    );
    assert!(!stderr.contains("panicked"));
    Ok(())
}
