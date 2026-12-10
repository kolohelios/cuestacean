//! Exercise the existing native API at the fixed Pratt guard boundaries.
use cuestacean_spec_export::{Error, export, export_with_limit};
use std::fs;
use std::io::{self, Write};

fn main() {
    let mut args = std::env::args_os().skip(1);
    let mode = args.next().expect("Pratt probe mode");
    let package = fs::read_to_string(args.next().expect("package source")).expect("package bytes");
    let source = fs::read_to_string(args.next().expect("Pratt source")).expect("Pratt bytes");
    assert!(args.next().is_none());
    let receipt = match mode.to_str() {
        Some("work") => {
            assert_eq!(
                export_with_limit(&package, &source, 1),
                Err(Error::Limit("evaluation steps"))
            );
            export(&package, &source).expect("Body recovers at the unchanged allowance")
        }
        Some("combined") => {
            assert_eq!(
                export(&package, &source),
                Err(Error::Unsupported("comprehension document profile"))
            );
            "unsupported: comprehension document profile\n".to_owned()
        }
        Some("malformed") => {
            assert_eq!(
                export(&package, &source),
                Err(Error::Unsupported("one tagged choice required"))
            );
            "unsupported: one tagged choice required\n".to_owned()
        }
        _ => panic!("unknown Pratt probe mode"),
    };
    io::stdout()
        .lock()
        .write_all(receipt.as_bytes())
        .expect("write checked receipt");
}
