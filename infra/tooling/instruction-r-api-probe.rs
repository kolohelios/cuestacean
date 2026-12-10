//! Check the Right Operand library directly, including its typed refusals.
use cuestacean_spec_export::{Error, export};
use std::fs;
use std::io::{self, Write};

fn main() {
    let mut args = std::env::args_os().skip(1);
    let phase = args.next().expect("Right Operand phase");
    let owner = fs::read_to_string(args.next().expect("first operand")).expect("source bytes");
    let root = fs::read_to_string(args.next().expect("second operand")).expect("source bytes");
    assert!(args.next().is_none(), "exactly two source operands");
    let result = export(&owner, &root);
    let receipt = match phase.to_str() {
        Some("export") => result.expect("whole native result"),
        Some("missing-dependency") => {
            assert_eq!(result, Err(Error::Unknown("#IndependentInput".into())));
            "Error::Unknown(\"#IndependentInput\")\n".to_owned()
        }
        Some("marked-profile") => {
            assert_eq!(
                result,
                Err(Error::Unsupported("scalar projection document profile"))
            );
            "Error::Unsupported(\"scalar projection document profile\")\n".to_owned()
        }
        _ => panic!("unknown Right Operand phase"),
    };
    io::stdout()
        .lock()
        .write_all(receipt.as_bytes())
        .expect("write checked receipt");
}
