//! Staged only in the delimiter scanner round-trip verifier.
use bootstrap_executor::scanner::{self, Error, Scan};

type Scanner = fn(&str, usize) -> Result<Scan, Error>;

macro_rules! program {
    ($module:ident, $name:literal) => {
        mod $module {
            include!(concat!(
                env!("CUESTACEAN_DELIMITER_RUST"),
                "/",
                $name,
                ".rs"
            ));
        }
    };
}
program!(group_open, "group-open");
program!(list_open, "list-open");
program!(list_close, "list-close");
program!(record_open, "record-open");
program!(record_close, "record-close");
program!(altered_group_open, "altered-group-open");

#[derive(Debug, PartialEq, Eq)]
enum Outcome {
    Value(Scan),
    Rejection(usize, String),
    InvalidOffset,
}

fn observation(result: Result<Scan, Error>) -> Outcome {
    match result {
        Ok(scan) => Outcome::Value(scan),
        Err(Error::Rejected { offset, reason }) => Outcome::Rejection(offset, reason),
        Err(Error::Offset) => Outcome::InvalidOffset,
        Err(error) => panic!("unexpected scanner failure: {error}"),
    }
}

#[test]
fn fresh_scanners_and_interpreter_match_independent_cursor_expectations() {
    let path = std::path::Path::new(env!("CUESTACEAN_DELIMITER_PROGRAMS"));
    let cases: [(&str, char, bool, Scanner); 6] = [
        ("group-open", '(', true, group_open::scan),
        ("list-open", '[', true, list_open::scan),
        ("list-close", ']', true, list_close::scan),
        ("record-open", '{', false, record_open::scan),
        ("record-close", '}', true, record_close::scan),
        ("altered-group-open", ')', true, altered_group_open::scan),
    ];
    for (name, matched, flag, compiled) in cases {
        let program = std::fs::read_to_string(path.join(format!("{name}.json")))
            .expect("required native scanner PROGRAM");
        let mismatch = if name == "altered-group-open" {
            '('
        } else {
            '!'
        };
        let invocation = |input: &str, offset, expected| {
            for actual in [
                compiled(input, offset),
                scanner::interpret(&program, input, offset),
            ] {
                assert_eq!(observation(actual), expected, "{name}: {input:?}/{offset}");
            }
        };
        for prefix in ["", "é"] {
            let offset = prefix.len();
            invocation(
                &format!("{prefix}{matched}x"),
                offset,
                Outcome::Value(Scan {
                    offset: offset + 1,
                    flag,
                }),
            );
            let missed = || {
                if name == "record-open" {
                    Outcome::Rejection(offset, "expected opening brace".into())
                } else {
                    Outcome::Value(Scan {
                        offset,
                        flag: false,
                    })
                }
            };
            invocation(&format!("{prefix}{mismatch}"), offset, missed());
            invocation(prefix, offset, missed());
        }
        invocation("é", 1, Outcome::InvalidOffset);
    }
}
