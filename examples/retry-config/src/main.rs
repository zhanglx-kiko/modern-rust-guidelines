#![forbid(unsafe_code)]

use std::env;
use std::ffi::OsString;
use std::io::{self, Write};
use std::process::ExitCode;

use retry_config::RetryConfig;

const EXIT_VALIDATION_ERROR: u8 = 2;
const EXIT_USAGE_ERROR: u8 = 64;
const USAGE_LINE: &str = "usage: retry-config <retries (0..=10)>";

fn run<I, WOut, WErr>(mut args: I, stdout: &mut WOut, stderr: &mut WErr) -> ExitCode
where
    I: Iterator<Item = OsString>,
    WOut: Write,
    WErr: Write,
{
    let Some(first) = args.next() else {
        let _ = writeln!(stderr, "error: missing retry count argument");
        let _ = writeln!(stderr, "{USAGE_LINE}");
        return ExitCode::from(EXIT_USAGE_ERROR);
    };

    if args.next().is_some() {
        let _ = writeln!(stderr, "error: expected exactly 1 argument");
        let _ = writeln!(stderr, "{USAGE_LINE}");
        return ExitCode::from(EXIT_USAGE_ERROR);
    }

    let Some(raw) = first.to_str() else {
        let _ = writeln!(
            stderr,
            "error: InvalidFormat: retry count argument is not valid UTF-8"
        );
        return ExitCode::from(EXIT_VALIDATION_ERROR);
    };

    let mut config = RetryConfig::new();
    match config.update_from_str(raw) {
        Ok(count) => {
            let _ = writeln!(stdout, "retries={count}");
            ExitCode::SUCCESS
        }
        Err(err) => {
            let _ = writeln!(stderr, "error: {err:?}: {err}");
            ExitCode::from(EXIT_VALIDATION_ERROR)
        }
    }
}

fn main() -> ExitCode {
    let mut stdout = io::stdout();
    let mut stderr = io::stderr();
    run(env::args_os().skip(1), &mut stdout, &mut stderr)
}
