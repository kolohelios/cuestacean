use std::{
    error::Error,
    io::{Read, Write},
    path::Path,
    process::ExitCode,
};

fn source(path: &Path) -> Result<String, Box<dyn Error>> {
    let mut text = String::new();
    std::fs::File::open(path)?
        .take(65537)
        .read_to_string(&mut text)?;
    if text.len() > 65536 {
        return Err(cuestacean_spec_export::Error::Limit("source bytes").into());
    }
    Ok(text)
}
fn run() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let (schema, program, delimiter) = match args.as_slice() {
        [profile, schema, program] if profile == "--scanner-delimiter" => (schema, program, true),
        [schema, program] if schema != "--scanner-delimiter" => (schema, program, false),
        _ => return Err("usage: cuestacean-spec-export <schema.cue> <program.cue>".into()),
    };
    let schema = source(Path::new(schema))?;
    let program = source(Path::new(program))?;
    let output = if delimiter {
        cuestacean_spec_export::export_delimiter(&schema, &program)?
    } else {
        cuestacean_spec_export::export(&schema, &program)?
    };
    std::io::stdout().lock().write_all(output.as_bytes())?;
    Ok(())
}
fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("{error}");
            ExitCode::from(2)
        }
    }
}
