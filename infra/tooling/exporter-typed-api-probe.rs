//! Verifier wrapper: only a typed export error can produce exit 3.
use cuestacean_spec_export::export;
use std::fs;
use std::io::{self, Write};
use std::process::ExitCode;

fn main() -> ExitCode {
    let mut args = std::env::args_os().skip(1);
    let first = fs::read_to_string(args.next().expect("first source")).expect("first bytes");
    let second = fs::read_to_string(args.next().expect("second source")).expect("second bytes");
    assert!(args.next().is_none(), "exactly two sources");
    match export(&first, &second) {
        Ok(data) => {
            io::stdout()
                .lock()
                .write_all(data.as_bytes())
                .expect("write library bytes");
            ExitCode::SUCCESS
        }
        Err(error) => {
            eprintln!("{error:?}");
            ExitCode::from(3)
        }
    }
}
