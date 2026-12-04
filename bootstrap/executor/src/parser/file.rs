//! File-profile control bridge. CUE owns recognition, iteration and boundaries;
//! this module owns checked spans, staging, shared budgets and AST builders.
use super::*;

#[path = "../../../generated/file-boundary.rs"]
mod boundary;
#[path = "../../../generated/file-colon.rs"]
mod colon;
#[path = "../../../generated/file-pratt.rs"]
mod expression;
#[path = "../../../generated/file-label.rs"]
mod label;
#[path = "../../../generated/package-disjunction.rs"]
mod package_disjunction;
#[path = "../../../generated/package-label.rs"]
mod package_label;
#[path = "../../../generated/package-preference.rs"]
mod package_preference;
#[path = "../../../generated/package-reference.rs"]
mod package_reference;
#[path = "../../../generated/file-primary.rs"]
mod primary;
#[path = "../../../generated/file-tail.rs"]
mod tail;
#[path = "../../../generated/vet-primary.rs"]
mod vet_primary;
#[cfg(test)]
#[path = "../../../generated/vet-primary-high-minimum.rs"]
mod vet_primary_high_minimum;

macro_rules! program {
    ($name:literal) => {
        include_str!(concat!(
            env!("CUESTACEAN_BOOTSTRAP_JSON"),
            "/",
            $name,
            ".json"
        ))
    };
}
fn interpreted(program: &str) -> Result<Engine, Error> {
    Ok(Engine::Interpreted(Arc::new(
        crate::pratt::parse(program).context(ControlSnafu)?,
    )))
}

/// Parse an explicit file, probing declarations without committing expression input.
pub fn parse_file(source: &str, grammar: &str) -> Result<Value, Error> {
    parse_entry(source, grammar, false, false, None)
}

/// Parse ordinary file declarations only, rejecting standalone expressions.
/// Uses the same generated positive declaration probe as `parse_file`.
pub fn parse_fields_file(source: &str, grammar: &str) -> Result<Value, Error> {
    parse_counted_fields_file(source, grammar).map(|(program, _)| program)
}

/// Parse declarations and return the node charge, including the file root.
pub fn parse_counted_fields_file(source: &str, grammar: &str) -> Result<(Value, usize), Error> {
    parse_counted_entry(source, grammar, false, true, None)
}

/// Parse an import-free entry file: ordinary fields or one literal root embedding.
/// The latter retains its `packageRecord` kind; its fields are not file bindings.
pub fn parse_package_entry_file(
    source: &str,
    grammar: &str,
    reference: bool,
) -> Result<(Value, usize), Error> {
    parse_counted_profile(source, grammar, reference, true, None, None, true)
}

/// Parse package-body fields, including definitions and imported-definition atoms.
/// Offsets are relative to `source`; callers retain ownership of header offsets.
/// Definition names retain their `#` in the ordinary field wrapper.
pub fn parse_package_fields_file(source: &str, grammar: &str) -> Result<(Value, usize), Error> {
    parse_package_fields_with_list(source, grammar, &[], false)
}

/// Reference control and package scanners for the same isolated package profile.
pub fn parse_package_fields_file_interpreted(
    source: &str,
    grammar: &str,
) -> Result<(Value, usize), Error> {
    parse_package_fields_with_list(source, grammar, &[], true)
}

/// Enable the package-only Sum syntax for the caller's file-local list aliases.
pub fn parse_package_fields_with_list(
    source: &str,
    grammar: &str,
    aliases: &[&str],
    reference: bool,
) -> Result<(Value, usize), Error> {
    parse_counted_profile(
        source,
        grammar,
        reference,
        true,
        None,
        Some((aliases, false)),
        false,
    )
}

/// Parse a provider body with the provider-only source allowance.
pub fn parse_provider_fields(
    source: &str,
    grammar: &str,
    aliases: &[&str],
    reference: bool,
) -> Result<(Value, usize), Error> {
    parse_counted_profile(
        source,
        grammar,
        reference,
        true,
        None,
        Some((aliases, true)),
        false,
    )
}

/// Parse vet declarations with the explicitly selected typed-tail primary.
/// This does not change the production vet consumer or ordinary file profile.
pub fn parse_vet_fields_file(source: &str, grammar: &str) -> Result<Value, Error> {
    parse_entry(
        source,
        grammar,
        false,
        true,
        Some((vet_primary::execute, program!("vet-primary"))),
    )
}

/// Reference VM counterpart; fields-only admission is shared with compiled mode.
pub fn parse_vet_fields_file_interpreted(source: &str, grammar: &str) -> Result<Value, Error> {
    parse_entry(
        source,
        grammar,
        true,
        true,
        Some((vet_primary::execute, program!("vet-primary"))),
    )
}

/// Real alternate CUE control, available only to unit-test consumers.
#[cfg(test)]
pub fn parse_vet_fields_file_high_minimum(
    source: &str,
    grammar: &str,
    reference: bool,
) -> Result<Value, Error> {
    parse_entry(
        source,
        grammar,
        reference,
        true,
        Some((
            vet_primary_high_minimum::execute,
            program!("vet-primary-high-minimum"),
        )),
    )
}

/// Independent control/scanner VM entry for the same file profile.
pub fn parse_file_interpreted(source: &str, grammar: &str) -> Result<Value, Error> {
    parse_entry(source, grammar, true, false, None)
}
fn parse_entry(
    source: &str,
    grammar: &str,
    reference: bool,
    fields_only: bool,
    selected_primary: Option<(Driver, &str)>,
) -> Result<Value, Error> {
    parse_counted_entry(source, grammar, reference, fields_only, selected_primary)
        .map(|(program, _)| program)
}

fn parse_counted_entry(
    source: &str,
    grammar: &str,
    reference: bool,
    fields_only: bool,
    selected_primary: Option<(Driver, &str)>,
) -> Result<(Value, usize), Error> {
    parse_counted_profile(
        source,
        grammar,
        reference,
        fields_only,
        selected_primary,
        None,
        false,
    )
}

fn parse_counted_profile(
    source: &str,
    grammar: &str,
    reference: bool,
    fields_only: bool,
    selected_primary: Option<(Driver, &str)>,
    package: Option<(&[&str], bool)>,
    allow_root_embedding: bool,
) -> Result<(Value, usize), Error> {
    let mut grammar: Grammar = serde_json::from_str(grammar).context(JsonSnafu)?;
    grammar.validate()?;
    let embedding = if allow_root_embedding {
        let start = if reference {
            crate::scanner::interpret(program!("file-boundary"), source, 0)?.offset
        } else {
            boundary::scan(source, 0)?.offset
        };
        (source.as_bytes().get(start) == Some(&b'{')).then_some(start)
    } else {
        None
    };
    let package_fields = package.is_some() || embedding.is_some();
    grammar.package_fields = package_fields;
    grammar.package_body = package.is_some() || allow_root_embedding;
    let (aliases, provider) = package.unwrap_or_default();
    grammar.provider_fields = provider;
    for alias in aliases {
        grammar.calls.push(super::UnaryCall {
            token: format!("{alias}.Sum"),
            kind: "packageListSum".into(),
            operand_field: "operand".into(),
        });
    }
    let engine = |driver, program| {
        if reference {
            interpreted(program)
        } else {
            Ok(Engine::Compiled(driver))
        }
    };
    let entry_engine = engine(primary::execute as Driver, program!("file-primary"))?;
    let (primary_driver, primary_program) = selected_primary.unwrap_or_else(|| {
        if package_fields && grammar.typed_list.is_some() {
            (vet_primary::execute as Driver, program!("vet-primary"))
        } else {
            (generated_primary::execute as Driver, PRIMARY_PROGRAM)
        }
    });
    let mut parser = Parser {
        source,
        grammar: &grammar,
        offset: 0,
        nodes: 0,
        engine: engine(expression::execute as Driver, program!("file-pratt"))?,
        primary_engine: engine(primary_driver, primary_program)?,
        record_engine: engine(generated_record::execute as Driver, RECORD_PROGRAM)?,
        conjunction_engine: engine(
            generated_conjunction::execute as Driver,
            CONJUNCTION_PROGRAM,
        )?,
    };
    let entry = if let Some(start) = embedding {
        parser.offset = start;
        let engine = parser.engine.clone();
        let root = parser.expression_control(u8::MAX, 0, true, engine)?;
        let mut names = BTreeSet::new();
        if root["kind"] != "packageRecord"
            || root.get("embeddedChoice").is_some()
            || !root["fields"].as_array().is_some_and(|fields| {
                fields.iter().all(|field| {
                    field["name"].as_str().is_some_and(|name| {
                        name.as_bytes().first().is_some_and(u8::is_ascii_alphabetic)
                            && name
                                .bytes()
                                .all(|byte| byte.is_ascii_alphanumeric() || byte == b'_')
                            && !matches!(name, "package" | "import")
                            && names.insert(name)
                    }) && matches!(
                        field["value"]["kind"].as_str(),
                        Some("integer" | "string" | "true" | "false" | "null")
                    )
                })
            })
        {
            return parser.error("root embedding requires unique ordinary scalar literal fields");
        }
        // Keep the parsed root charge and distinguish embedded labels from file binders.
        root
    } else {
        parser.expression_control_fields(0, 0, false, entry_engine, fields_only)?
    };
    parser.whitespace()?;
    if parser.offset != source.len() {
        return parser.error("unexpected or unsupported syntax");
    }
    Ok((ast::program(entry), parser.nodes))
}

#[derive(Default)]
pub(super) struct Context {
    pub scope: bool,
    pub(super) require_fields: bool,
    boundary: Option<bool>,
    pub state: Option<State>,
}
impl Context {
    pub(super) fn new(scope: bool) -> Self {
        Self {
            scope,
            ..Self::default()
        }
    }
}
#[derive(Clone, Copy, PartialEq, Eq)]
enum Stage {
    Probed,
    Ready,
    Label,
    Colon,
    Value,
    Appended,
    Closed,
}
pub(super) struct State {
    stage: Stage,
    more: bool,
    start: usize,
    fields: Vec<Value>,
    names: BTreeSet<String>,
    key: Option<String>,
    child: Option<Value>,
}
#[cfg(test)]
#[path = "file_tests.rs"]
mod tests;

/// Predeclared names interpreted directly by the bounded source profiles.
pub const SHADOWABLE_PREDECLARED: [(&str, &str); 6] = [
    ("int", "intType"),
    ("bool", "boolType"),
    ("string", "stringType"),
    ("len", "length"),
    ("and", "conjunction"),
    ("close", "recordExpression"),
];

// Ordinary file labels introduce bindings across their whole scope. A built-in
// AST node in one of their values would silently bypass CUE name resolution.
// Quoted record labels inside `close` do not introduce the same bindings.
fn reject_shadowed_builtins(fields: &[Value]) -> Result<(), Error> {
    fn uses_kind(node: &Value, kind: &str) -> bool {
        match node {
            Value::Object(entries) => {
                entries.get("kind").and_then(Value::as_str) == Some(kind)
                    || entries.values().any(|child| uses_kind(child, kind))
            }
            Value::Array(items) => items.iter().any(|item| uses_kind(item, kind)),
            _ => false,
        }
    }

    for (name, kind) in SHADOWABLE_PREDECLARED {
        if fields.iter().any(|field| field["name"] == name)
            && fields.iter().any(|field| uses_kind(&field["value"], kind))
        {
            return Err(Error::Shadowed { name });
        }
    }
    Ok(())
}

enum Scanner {
    Label,
    PackageReference,
    PackagePreference,
    PackageDisjunction,
    Colon,
    Boundary,
    Tail,
}
type ScanDriver = fn(&str, usize) -> Result<crate::scanner::Scan, crate::scanner::Error>;

impl Frame<'_, '_> {
    fn file_scan(&self, scanner: Scanner, offset: usize) -> Result<crate::scanner::Scan, Error> {
        let (driver, program): (ScanDriver, &str) = match scanner {
            Scanner::Label if self.parser.grammar.package_fields => {
                (package_label::scan, program!("package-label"))
            }
            Scanner::Label => (label::scan, program!("file-label")),
            Scanner::PackagePreference => {
                (package_preference::scan, program!("package-preference"))
            }
            Scanner::PackageReference => (package_reference::scan, program!("package-reference")),
            Scanner::PackageDisjunction => {
                (package_disjunction::scan, program!("package-disjunction"))
            }
            Scanner::Colon => (colon::scan, program!("file-colon")),
            Scanner::Boundary => (boundary::scan, program!("file-boundary")),
            Scanner::Tail => (tail::scan, program!("file-tail")),
        };
        Ok(match self.parser.engine {
            Engine::Interpreted(_) => {
                crate::scanner::interpret(program, self.parser.source, offset)?
            }
            Engine::Compiled(_) => driver(self.parser.source, offset)?,
        })
    }
    pub(super) fn package_string_start(&self) -> Result<usize, Error> {
        let offset = self.parser.offset;
        if self.parser.grammar.package_fields {
            Ok(self.file_scan(Scanner::PackagePreference, offset)?.offset)
        } else {
            Ok(offset)
        }
    }
    pub(super) fn ordinary_label_scan(&self) -> Result<crate::scanner::Scan, Error> {
        let offset = self.parser.offset;
        Ok(match self.parser.engine {
            Engine::Interpreted(_) => {
                crate::scanner::interpret(program!("file-label"), self.parser.source, offset)?
            }
            Engine::Compiled(_) => label::scan(self.parser.source, offset)?,
        })
    }
    pub(super) fn record_line_boundary(&self) -> Result<bool, Error> {
        Ok(self.file_scan(Scanner::Boundary, self.parser.offset)?.flag)
    }
    pub(super) fn local_definition_scan(&self) -> Result<crate::scanner::Scan, Error> {
        self.file_scan(Scanner::Label, self.parser.offset)
    }
    pub(super) fn package_reference_scan(&self) -> Result<crate::scanner::Scan, Error> {
        self.file_scan(Scanner::PackageReference, self.parser.offset)
    }
    pub(super) fn package_disjunction_scan(&self) -> Result<crate::scanner::Scan, Error> {
        self.file_scan(Scanner::PackageDisjunction, self.parser.offset)
    }
    fn file_stage(&self, stage: Stage) -> Result<(), Error> {
        if self.in_primary
            || self.left.is_some()
            || self.consumed
            || !self
                .file
                .state
                .as_ref()
                .is_some_and(|state| state.stage == stage)
        {
            return Err(Error::ControlState {
                reason: "invalid file stage",
            });
        }
        Ok(())
    }
    fn file_state(&mut self) -> Result<&mut State, Error> {
        self.file.state.as_mut().ok_or(Error::ControlState {
            reason: "missing file state",
        })
    }
    fn file_advance(&mut self, end: usize) -> Result<(), Error> {
        if end <= self.parser.offset || !self.parser.source.is_char_boundary(end) {
            return Err(Error::ControlState {
                reason: "invalid file progress",
            });
        }
        self.parser.offset = end;
        Ok(())
    }
    pub fn probe_file(&mut self) -> Result<(), Error> {
        if self.file.state.is_some()
            || self.left.is_some()
            || self.depth != 0
            || self.parser.offset != 0
        {
            return Err(Error::ControlState {
                reason: "file probe out of order",
            });
        }
        let start = self.file_scan(Scanner::Boundary, 0)?.offset;
        let label = self.file_scan(Scanner::Label, start)?;
        let more = label.flag && self.file_scan(Scanner::Colon, label.offset)?.flag;
        self.file.state = Some(State {
            stage: Stage::Probed,
            more,
            start,
            fields: Vec::new(),
            names: BTreeSet::new(),
            key: None,
            child: None,
        });
        Ok(())
    }
    pub fn has_file_field(&self) -> Result<bool, Error> {
        let state = self.file.state.as_ref().ok_or(Error::ControlState {
            reason: "missing file probe",
        })?;
        if !matches!(state.stage, Stage::Probed | Stage::Ready | Stage::Closed) {
            return Err(Error::ControlState {
                reason: "file field test out of order",
            });
        }
        self.file_stage(state.stage)?;
        Ok(state.more)
    }
    pub fn start_file(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Probed)?;
        if !self.has_file_field()? {
            return Err(Error::ControlState {
                reason: "file not recognized",
            });
        }
        if self.parser.grammar.record.is_none() {
            return self.parser.error("file record constructor required");
        }
        self.parser.node()?;
        self.parser.offset = self.file_state()?.start;
        self.file_state()?.stage = Stage::Ready;
        Ok(())
    }
    pub fn parse_file_label(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Ready)?;
        let start = self.parser.offset;
        let scan = self.file_scan(Scanner::Label, start)?;
        if !scan.flag {
            return self.parser.error("expected file label");
        }
        let key = self
            .parser
            .source
            .get(start..scan.offset)
            .ok_or(Error::ControlState {
                reason: "invalid file label span",
            })?
            .to_owned();
        self.file_advance(scan.offset)?;
        if matches!(key.as_str(), "package" | "import") {
            return self.parser.error("unsupported file label");
        }
        if !self.file_state()?.names.insert(key.clone()) {
            return self.parser.error("duplicate file field");
        }
        self.file_state()?.key = Some(key);
        self.file_state()?.stage = Stage::Label;
        Ok(())
    }
    pub fn parse_file_colon(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Label)?;
        let scan = self.file_scan(Scanner::Colon, self.parser.offset)?;
        if !scan.flag {
            self.parser.offset = scan.offset;
            return self.parser.error("expected file colon");
        }
        self.file_advance(scan.offset)?;
        self.file_state()?.stage = Stage::Colon;
        Ok(())
    }
    pub fn parse_file_value(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Colon)?;
        let original = self.parser.offset;
        let mut start = original;
        let shorthand =
            if self.parser.grammar.package_fields && !self.parser.grammar.provider_fields {
                self.parser.whitespace()?;
                start = self.parser.offset;
                let label = self.ordinary_label_scan()?;
                if label.flag {
                    let colon = self.file_scan(Scanner::Colon, label.offset)?;
                    colon.flag.then_some((label.offset, colon.offset))
                } else {
                    None
                }
            } else {
                None
            };
        let depth = self.depth + 1 + usize::from(shorthand.is_some());
        self.parser.offset = shorthand.map_or(original, |(_, end)| end);
        let mut child =
            self.parser
                .expression_control(0, depth, true, self.parser.engine.clone())?;
        if let Some((end, _)) = shorthand {
            self.parser.node()?;
            child = serde_json::json!({"kind": "packageSiblingField",
                "field": ast::record_field(self.parser.source[start..end].into(), child)});
        }
        self.file_state()?.child = Some(child);
        self.file_state()?.stage = Stage::Value;
        Ok(())
    }
    pub fn append_file_field(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Value)?;
        let state = self.file_state()?;
        if state.fields.len() >= 64 {
            return self.parser.error("record exceeds 64 fields");
        }
        let key = state.key.take().ok_or(Error::ControlState {
            reason: "missing file key",
        })?;
        let child = state.child.take().ok_or(Error::ControlState {
            reason: "missing file child",
        })?;
        state.fields.push(ast::record_field(key, child));
        state.stage = Stage::Appended;
        Ok(())
    }
    pub fn advance_file_tail(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Appended)?;
        let scan = self.file_scan(Scanner::Tail, self.parser.offset)?;
        if scan.offset < self.parser.offset || !self.parser.source.is_char_boundary(scan.offset) {
            return Err(Error::ControlState {
                reason: "invalid file tail span",
            });
        }
        self.parser.offset = scan.offset;
        let state = self.file_state()?;
        state.more = scan.flag;
        state.stage = if scan.flag {
            Stage::Ready
        } else {
            Stage::Closed
        };
        Ok(())
    }
    pub fn build_file(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Closed)?;
        let state = self.file.state.take().ok_or(Error::ControlState {
            reason: "missing file result",
        })?;
        if state.fields.is_empty()
            || state.key.is_some()
            || state.child.is_some()
            || self.parser.offset != self.parser.source.len()
        {
            return Err(Error::ControlState {
                reason: "unfinished file result",
            });
        }
        if !self.parser.grammar.package_body {
            reject_shadowed_builtins(&state.fields)?;
        }
        let constructor = self
            .parser
            .grammar
            .record
            .as_ref()
            .ok_or(Error::ControlState {
                reason: "missing file constructor",
            })?;
        self.left = Some(ast::unary(
            constructor.kind.clone(),
            constructor.fields_field.clone(),
            Value::Array(state.fields),
        ));
        Ok(())
    }
    pub fn parse_file_expression(&mut self) -> Result<(), Error> {
        self.file_stage(Stage::Probed)?;
        if self.has_file_field()? {
            return Err(Error::ControlState {
                reason: "cannot retry recognized file",
            });
        }
        if self.file.require_fields {
            return self.parser.error("ordinary file fields required");
        }
        self.file.state = None;
        let old = match self.parser.engine {
            Engine::Compiled(_) => Engine::Compiled(generated::execute),
            Engine::Interpreted(_) => interpreted(program!("pratt"))?,
        };
        let selected = std::mem::replace(&mut self.parser.engine, old);
        let result = self.parser.expression(0, 0);
        self.parser.engine = selected;
        self.left = Some(result?);
        Ok(())
    }
    pub fn file_after_operand(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        if self.left.is_none() {
            return Err(Error::ControlState {
                reason: "operand not parsed",
            });
        }
        self.file.boundary = Some(false);
        if !self.file.scope {
            return self.parser.after_operand();
        }
        let scan = self.file_scan(Scanner::Boundary, self.parser.offset)?;
        let stop = scan.flag && scan.offset < self.parser.source.len();
        self.file.boundary = Some(stop);
        // Preserve the trivia offset across every recursive RHS return, so a
        // parent cannot consume an operator-named declaration as an infix.
        if !stop {
            self.parser.after_operand()?;
        }
        Ok(())
    }
    pub fn file_boundary(&self) -> Result<bool, Error> {
        self.expression_phase()?;
        self.file.boundary.ok_or(Error::ControlState {
            reason: "file boundary not scanned",
        })
    }
}
