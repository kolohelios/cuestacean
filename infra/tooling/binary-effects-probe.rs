//! Check the existing native Binary Tables API's two unsupported inputs.
use cuestacean_spec_export::{Error, export};
use std::fs;

fn main() {
    let mut args = std::env::args_os().skip(1);
    let mode = args.next().expect("unsupported input case");
    let package = fs::read_to_string(args.next().expect("package source")).expect("package bytes");
    let table = fs::read_to_string(args.next().expect("table source")).expect("table bytes");
    assert!(args.next().is_none());
    let reason = match mode.to_str() {
        Some("outer-reference") => "template interpolation slot",
        Some("non-string-method") => "literal table string required",
        _ => panic!("unknown unsupported input case"),
    };
    assert_eq!(export(&package, &table), Err(Error::Unsupported(reason)));
    println!("unsupported: {reason}");
}
