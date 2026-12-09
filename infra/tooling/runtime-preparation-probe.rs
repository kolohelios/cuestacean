//! Fixed, opt-in probes of the native exporter's existing API.
use cuestacean_spec_export::{Error, export, export_with_limit};
use std::fs;
use std::io::{self, Write};

fn main() {
    let mut args = std::env::args_os().skip(1);
    let mode = args.next().expect("probe mode");
    let first = fs::read_to_string(args.next().expect("first source")).expect("first source bytes");
    let second =
        fs::read_to_string(args.next().expect("second source")).expect("second source bytes");
    assert!(args.next().is_none());
    let data = match mode.to_str() {
        Some("work") => {
            assert_eq!(
                export_with_limit(&first, &second, 646),
                Err(Error::Limit("evaluation steps"))
            );
            export_with_limit(&first, &second, 4096).expect("unchanged allowance recovery")
        }
        Some("combined-source") => {
            assert!(first.len() <= 65536 && second.len() <= 65536);
            assert_eq!(first.len() + second.len(), 65537);
            assert_eq!(export(&first, &second), Err(Error::Limit("source bytes")));
            "source bytes\n".to_owned()
        }
        Some("export") => export(&first, &second).expect("whole native DATA"),
        _ => panic!("unknown probe mode"),
    };
    assert!(data.len() <= 65536);
    io::stdout()
        .lock()
        .write_all(data.as_bytes())
        .expect("write checked probe result");
}
