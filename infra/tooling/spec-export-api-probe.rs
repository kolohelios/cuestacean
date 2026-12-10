//! Invoke the native two-source library entry point without the production CLI.
use cuestacean_spec_export::export;
use std::fs;
use std::io::{self, Write};

fn main() {
    let mut args = std::env::args_os().skip(1);
    let owner = fs::read_to_string(args.next().expect("owner operand")).expect("owner bytes");
    let adapter = fs::read_to_string(args.next().expect("adapter operand")).expect("adapter bytes");
    assert!(args.next().is_none(), "exactly two source operands");
    let data = export(&owner, &adapter).expect("native library export");
    io::stdout()
        .lock()
        .write_all(data.as_bytes())
        .expect("write library bytes");
}
