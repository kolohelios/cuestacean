//! Exercise the same two-source library entry point as the standalone Pratt owner test.
use cuestacean_spec_export::export;
use std::fs;
use std::io::{self, Write};

fn main() {
    let mut args = std::env::args_os().skip(1);
    let left = fs::read_to_string(args.next().expect("left operand")).expect("left source bytes");
    let right =
        fs::read_to_string(args.next().expect("right operand")).expect("right source bytes");
    assert!(args.next().is_none(), "exactly two source operands");
    let data = export(&left, &right).expect("standalone Pratt owner export");
    io::stdout()
        .lock()
        .write_all(data.as_bytes())
        .expect("write native export");
}
