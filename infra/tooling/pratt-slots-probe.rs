//! Check the typed Pratt Body refusal and whole native recovery.
use cuestacean_spec_export::{Error, export};
use std::fs;
use std::io::{self, Write};

fn main() {
    let mut args = std::env::args_os().skip(1);
    let phase = args.next().expect("Pratt slot phase");
    let package = fs::read_to_string(args.next().expect("package operand")).expect("package bytes");
    let owner = fs::read_to_string(args.next().expect("owner operand")).expect("owner bytes");
    assert!(args.next().is_none(), "exactly two source operands");
    let receipt = match phase.to_str() {
        Some("unbound-body") => {
            assert_eq!(
                export(&package, &owner),
                Err(Error::Unknown("#PrattLoweringBody".to_owned()))
            );
            "Error::Unknown(\"#PrattLoweringBody\")\n".to_owned()
        }
        Some("export") => export(&package, &owner).expect("whole owner output"),
        _ => panic!("unknown Pratt slot phase"),
    };
    io::stdout()
        .lock()
        .write_all(receipt.as_bytes())
        .expect("write checked receipt");
}
