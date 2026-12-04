//! Narrow bootstrap Pratt parser. Token scanning and lexical policies are
//! CUE-generated, as are AST construction and the Pratt expression loop.
//! Primary dispatch and grouping policy also come from CUE. Grammar lookup,
//! conversion, scanner/builder calls and frame safety remain native.

use std::collections::BTreeSet;
use std::sync::Arc;

mod conjunction;
mod file;
#[cfg(test)]
pub use file::parse_vet_fields_file_high_minimum;
pub use file::{
    SHADOWABLE_PREDECLARED, parse_counted_fields_file, parse_fields_file, parse_file,
    parse_file_interpreted, parse_package_entry_file, parse_package_fields_file,
    parse_package_fields_file_interpreted, parse_package_fields_with_list, parse_provider_fields,
    parse_vet_fields_file, parse_vet_fields_file_interpreted,
};
#[cfg(test)]
mod conjunction_tests;
#[path = "../../generated/pratt.rs"]
mod generated;
#[path = "../../generated/conjunction-primary.rs"]
mod generated_conjunction;
#[path = "../../generated/primary.rs"]
mod generated_primary;
#[path = "../../generated/record-primary.rs"]
mod generated_record;
mod record;
mod selector;
#[cfg(test)]
mod selector_tests;
mod slice;
#[cfg(test)]
mod slice_tests;
mod typed_list;
use record::SourceRecordState;
use selector::SelectorState;

/// Provider syntax and expansion share this cap; executable ASTs keep their own cap.
pub const PROVIDER_NODE_LIMIT: usize = 128;

const PRIMARY_PROGRAM: &str =
    include_str!(concat!(env!("CUESTACEAN_BOOTSTRAP_JSON"), "/primary.json"));
const RECORD_PROGRAM: &str = include_str!(concat!(
    env!("CUESTACEAN_BOOTSTRAP_JSON"),
    "/record-primary.json"
));

const CONJUNCTION_PROGRAM: &str = include_str!(concat!(
    env!("CUESTACEAN_BOOTSTRAP_JSON"),
    "/conjunction-primary.json"
));

use serde::Deserialize;
use serde_json::Value;

use crate::ast;
use snafu::{ResultExt, Snafu};

#[derive(Debug, Snafu)]
pub enum Error {
    #[snafu(display("{source}"))]
    Control { source: crate::pratt::Error },
    #[snafu(display("invalid parser control state: {reason}"))]
    ControlState { reason: &'static str },
    #[snafu(display("parser control execution budget exhausted"))]
    ControlBudget,
    #[snafu(display("parser binding-power arithmetic overflow"))]
    BindingPower,
    #[snafu(display("scanner failed: {source}"))]
    Scanner { source: crate::scanner::Error },
    #[snafu(display("invalid grammar JSON: {source}"))]
    Json { source: serde_json::Error },
    #[snafu(display("invalid bootstrap grammar: {reason}"))]
    Grammar { reason: &'static str },
    #[snafu(display("source byte {offset}: {reason}"))]
    Source { offset: usize, reason: String },
    #[snafu(display("unsupported use of shadowed predeclared name {name}"))]
    Shadowed { name: &'static str },
    #[snafu(display("source byte {offset}: signed 64-bit integer required: {source}"))]
    Integer {
        offset: usize,
        source: std::num::ParseIntError,
    },
}

impl From<crate::scanner::Error> for Error {
    fn from(source: crate::scanner::Error) -> Self {
        match source {
            crate::scanner::Error::Rejected { offset, reason } => Self::Source { offset, reason },
            source => Self::Scanner { source },
        }
    }
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Grammar {
    // Entry-selected capability; grammar JSON cannot enable package syntax.
    #[serde(skip)]
    package_fields: bool,
    #[serde(skip)]
    provider_fields: bool,
    // The loader checks the complete set of siblings before linking.
    #[serde(skip)]
    package_body: bool,
    format_version: u32,
    integer: Integer,
    #[serde(default)]
    text: Option<Integer>,
    #[serde(default)]
    list: Option<List>,
    #[serde(default)]
    typed_list: Option<TypedList>,
    #[serde(default)]
    record: Option<Record>,
    #[serde(default)]
    conjunction: Option<Conjunction>,
    #[serde(default)]
    index: Option<Index>,
    #[serde(default)]
    slice: Option<Slice>,
    #[serde(default)]
    selector: Option<Selector>,
    #[serde(default)]
    atoms: Vec<Atom>,
    #[serde(default)]
    calls: Vec<UnaryCall>,
    #[serde(default)]
    bounds: Vec<BoundPrefix>,
    #[serde(default)]
    negation: Option<Negation>,
    #[serde(default)]
    logical_not: Option<Negation>,
    group: Group,
    operators: Vec<Operator>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Integer {
    kind: String,
    value_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct List {
    kind: String,
    elements_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct TypedList {
    kind: String,
    elements_field: String,
    tail_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Record {
    token: String,
    kind: String,
    fields_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Conjunction {
    token: String,
    kind: String,
    operands_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Index {
    kind: String,
    left_field: String,
    right_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Slice {
    kind: String,
    operand_field: String,
    lower_field: String,
    upper_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Selector {
    kind: String,
    operand_field: String,
    label_field: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Atom {
    token: String,
    kind: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct UnaryCall {
    token: String,
    kind: String,
    operand_field: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct BoundPrefix {
    token: String,
    kind: String,
    value_field: String,
    #[serde(default)]
    expression: Option<BoundExpression>,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct BoundExpression {
    kind: String,
    operand_field: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Negation {
    token: String,
    kind: String,
    operand_field: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Group {
    open: String,
    close: String,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Operator {
    token: String,
    kind: String,
    left_field: String,
    right_field: String,
    precedence: u8,
    associativity: Associativity,
}

#[derive(Clone, Deserialize)]
#[serde(rename_all = "lowercase")]
enum Associativity {
    Left,
    Right,
}

impl Grammar {
    fn validate(&self) -> Result<(), Error> {
        let field = |name: &str| !name.is_empty() && name != "kind";
        if self.format_version != 1 || self.group.open != "(" || self.group.close != ")" {
            return GrammarSnafu {
                reason: "version 1 and parentheses required",
            }
            .fail();
        }
        if self.integer.kind.is_empty()
            || !field(&self.integer.value_field)
            || self.operators.is_empty()
        {
            return GrammarSnafu {
                reason: "integer constructor and operators required",
            }
            .fail();
        }
        if let Some(text) = &self.text
            && (text.kind.is_empty() || !field(&text.value_field))
        {
            return GrammarSnafu {
                reason: "invalid string constructor",
            }
            .fail();
        }
        if let Some(list) = &self.list
            && (list.kind.is_empty() || !field(&list.elements_field))
        {
            return GrammarSnafu {
                reason: "invalid list constructor",
            }
            .fail();
        }
        if let Some(list) = &self.typed_list
            && (self.list.is_none()
                || list.kind.is_empty()
                || !field(&list.elements_field)
                || !field(&list.tail_field)
                || list.elements_field == list.tail_field)
        {
            return GrammarSnafu {
                reason: "invalid typed list constructor",
            }
            .fail();
        }
        if let Some(index) = &self.index
            && (index.kind.is_empty()
                || !field(&index.left_field)
                || !field(&index.right_field)
                || index.left_field == index.right_field)
        {
            return GrammarSnafu {
                reason: "invalid index constructor",
            }
            .fail();
        }
        if let Some(slice) = &self.slice
            && (self.index.is_none()
                || slice.kind.is_empty()
                || !field(&slice.operand_field)
                || !field(&slice.lower_field)
                || !field(&slice.upper_field)
                || slice.operand_field == slice.lower_field
                || slice.operand_field == slice.upper_field
                || slice.lower_field == slice.upper_field)
        {
            return GrammarSnafu {
                reason: "invalid slice constructor or missing index constructor",
            }
            .fail();
        }
        if let Some(selector) = &self.selector
            && (selector.kind.is_empty()
                || !field(&selector.operand_field)
                || !field(&selector.label_field)
                || selector.operand_field == selector.label_field)
        {
            return GrammarSnafu {
                reason: "invalid selector constructor",
            }
            .fail();
        }
        if let Some(negation) = &self.negation
            && (negation.token != "-"
                || negation.kind.is_empty()
                || !field(&negation.operand_field))
        {
            return GrammarSnafu {
                reason: "invalid negation configuration",
            }
            .fail();
        }
        if let Some(logical_not) = &self.logical_not
            && (logical_not.token != "!"
                || logical_not.kind.is_empty()
                || !field(&logical_not.operand_field))
        {
            return GrammarSnafu {
                reason: "invalid logical not configuration",
            }
            .fail();
        }
        let identifier = |token: &str| {
            !token.is_empty()
                && token.bytes().enumerate().all(|(index, byte)| {
                    byte == b'_'
                        || if index == 0 {
                            byte.is_ascii_alphabetic()
                        } else {
                            byte.is_ascii_alphanumeric()
                        }
                })
        };
        let mut atoms = BTreeSet::new();
        for atom in &self.atoms {
            if !identifier(&atom.token) || atom.kind.is_empty() || !atoms.insert(&atom.token) {
                return GrammarSnafu {
                    reason: "invalid or ambiguous atom configuration",
                }
                .fail();
            }
        }
        if let Some(record) = &self.record
            && (!identifier(&record.token)
                || record.kind.is_empty()
                || !field(&record.fields_field)
                || atoms.contains(&record.token)
                || self.calls.iter().any(|call| call.token == record.token))
        {
            return GrammarSnafu {
                reason: "invalid or ambiguous record configuration",
            }
            .fail();
        }
        if let Some(conjunction) = &self.conjunction
            && (!identifier(&conjunction.token)
                || conjunction.kind.is_empty()
                || !field(&conjunction.operands_field)
                || atoms.contains(&conjunction.token)
                || self
                    .calls
                    .iter()
                    .any(|call| call.token == conjunction.token)
                || self
                    .record
                    .as_ref()
                    .is_some_and(|record| record.token == conjunction.token))
        {
            return GrammarSnafu {
                reason: "invalid or ambiguous conjunction configuration",
            }
            .fail();
        }
        let mut calls = BTreeSet::new();
        for call in &self.calls {
            if !identifier(&call.token)
                || call.kind.is_empty()
                || !field(&call.operand_field)
                || atoms.contains(&call.token)
                || !calls.insert(&call.token)
            {
                return GrammarSnafu {
                    reason: "invalid or ambiguous call configuration",
                }
                .fail();
            }
        }
        let mut bounds = BTreeSet::new();
        for bound in &self.bounds {
            if !matches!(bound.token.as_str(), ">=" | "<=" | ">" | "<")
                || !bounds.insert(&bound.token)
                || bound.kind.is_empty()
                || !field(&bound.value_field)
                || bound.expression.as_ref().is_some_and(|expression| {
                    expression.kind.is_empty() || !field(&expression.operand_field)
                })
            {
                return GrammarSnafu {
                    reason: "invalid or ambiguous bound configuration",
                }
                .fail();
            }
        }
        let mut tokens = BTreeSet::new();
        for op in &self.operators {
            if !matches!(
                op.token.as_str(),
                "+" | "-"
                    | "*"
                    | "/"
                    | "&"
                    | "&&"
                    | "||"
                    | "=="
                    | "!="
                    | "<"
                    | "<="
                    | ">"
                    | ">="
                    | "div"
                    | "mod"
                    | "quo"
                    | "rem"
            ) || !tokens.insert(&op.token)
                || op.kind.is_empty()
                || !field(&op.left_field)
                || !field(&op.right_field)
                || op.left_field == op.right_field
                || !(1..=100).contains(&op.precedence)
            {
                return GrammarSnafu {
                    reason: "invalid or ambiguous operator configuration",
                }
                .fail();
            }
        }
        Ok(())
    }
}

/// Parse the documented integer-literal subset into a version-1 expression tree.
/// Limits: at most 64 AST nodes and 32 recursive parsing levels.
pub fn parse(source: &str, grammar: &str) -> Result<Value, Error> {
    parse_with_drivers(
        source,
        grammar,
        generated::execute,
        generated_primary::execute,
    )
}

/// Trusted native driver hook for comparing compiled CUE control programs.
pub type Driver = for<'p, 's> fn(&mut Frame<'p, 's>) -> Result<(), Error>;

#[derive(Clone)]
enum Engine {
    Compiled(Driver),
    Interpreted(Arc<crate::pratt::Program>),
}

pub fn parse_with_driver(source: &str, grammar: &str, driver: Driver) -> Result<Value, Error> {
    parse_with_drivers(source, grammar, driver, generated_primary::execute)
}

/// Trusted native hooks for expression and primary control programs.
pub fn parse_with_drivers(
    source: &str,
    grammar: &str,
    expression: Driver,
    primary: Driver,
) -> Result<Value, Error> {
    parse_with_three_drivers(
        source,
        grammar,
        expression,
        primary,
        generated_record::execute,
    )
}

/// Trusted native hooks for all three parser control programs.
pub fn parse_with_three_drivers(
    source: &str,
    grammar: &str,
    expression: Driver,
    primary: Driver,
    record: Driver,
) -> Result<Value, Error> {
    parse_with_four_drivers(
        source,
        grammar,
        expression,
        primary,
        record,
        generated_conjunction::execute,
    )
}

/// Trusted native hooks for all four parser control programs.
pub fn parse_with_four_drivers(
    source: &str,
    grammar: &str,
    expression: Driver,
    primary: Driver,
    record: Driver,
    conjunction: Driver,
) -> Result<Value, Error> {
    parse_engine(
        source,
        grammar,
        Engine::Compiled(expression),
        Engine::Compiled(primary),
        Engine::Compiled(record),
        Engine::Compiled(conjunction),
    )
}

pub fn parse_interpreted(source: &str, grammar: &str, program: &str) -> Result<Value, Error> {
    parse_interpreted_with_primary(source, grammar, program, PRIMARY_PROGRAM)
}

pub fn parse_interpreted_with_primary(
    source: &str,
    grammar: &str,
    expression: &str,
    primary: &str,
) -> Result<Value, Error> {
    parse_interpreted_with_three_drivers(source, grammar, expression, primary, RECORD_PROGRAM)
}

pub fn parse_interpreted_with_three_drivers(
    source: &str,
    grammar: &str,
    expression: &str,
    primary: &str,
    record: &str,
) -> Result<Value, Error> {
    parse_interpreted_with_four_drivers(
        source,
        grammar,
        expression,
        primary,
        record,
        CONJUNCTION_PROGRAM,
    )
}

pub fn parse_interpreted_with_four_drivers(
    source: &str,
    grammar: &str,
    expression: &str,
    primary: &str,
    record: &str,
    conjunction: &str,
) -> Result<Value, Error> {
    let conjunction = crate::pratt::parse(conjunction).context(ControlSnafu)?;
    let expression = crate::pratt::parse(expression).context(ControlSnafu)?;
    let primary = crate::pratt::parse(primary).context(ControlSnafu)?;
    let record = crate::pratt::parse(record).context(ControlSnafu)?;
    parse_engine(
        source,
        grammar,
        Engine::Interpreted(Arc::new(expression)),
        Engine::Interpreted(Arc::new(primary)),
        Engine::Interpreted(Arc::new(record)),
        Engine::Interpreted(Arc::new(conjunction)),
    )
}

fn parse_engine(
    source: &str,
    grammar: &str,
    engine: Engine,
    primary_engine: Engine,
    record_engine: Engine,
    conjunction_engine: Engine,
) -> Result<Value, Error> {
    let grammar: Grammar = serde_json::from_str(grammar).context(JsonSnafu)?;
    grammar.validate()?;
    let mut parser = Parser {
        source,
        grammar: &grammar,
        offset: 0,
        nodes: 0,
        engine,
        primary_engine,
        record_engine,
        conjunction_engine,
    };
    let entry = parser.expression(0, 0)?;
    parser.whitespace()?;
    if parser.offset != source.len() {
        return parser.error("unexpected or unsupported syntax");
    }
    Ok(ast::program(entry))
}

struct Parser<'a> {
    source: &'a str,
    grammar: &'a Grammar,
    offset: usize,
    nodes: usize,
    engine: Engine,
    primary_engine: Engine,
    record_engine: Engine,
    conjunction_engine: Engine,
}

impl Parser<'_> {
    fn error<T>(&self, reason: &'static str) -> Result<T, Error> {
        SourceSnafu {
            offset: self.offset,
            reason,
        }
        .fail()
    }

    fn whitespace(&mut self) -> Result<(), Error> {
        let scan = crate::scanner::whitespace(self.source, self.offset)?;
        self.offset = scan.offset;
        Ok(())
    }

    fn after_operand(&mut self) -> Result<(), Error> {
        let scan = crate::scanner::after_operand(self.source, self.offset)?;
        self.offset = scan.offset;
        Ok(())
    }

    fn node(&mut self) -> Result<(), Error> {
        self.nodes += 1;
        if self.grammar.provider_fields {
            if self.nodes > PROVIDER_NODE_LIMIT {
                return self.error("provider expression exceeds 128 nodes");
            }
        } else if self.nodes > 64 {
            return self.error("expression exceeds 64 nodes");
        }
        Ok(())
    }

    fn expression(&mut self, minimum: u8, depth: usize) -> Result<Value, Error> {
        self.expression_control(minimum, depth, false, self.engine.clone())
    }

    fn expression_control(
        &mut self,
        minimum: u8,
        depth: usize,
        scope: bool,
        engine: Engine,
    ) -> Result<Value, Error> {
        self.expression_control_fields(minimum, depth, scope, engine, false)
    }

    fn expression_control_fields(
        &mut self,
        minimum: u8,
        depth: usize,
        scope: bool,
        engine: Engine,
        require_fields: bool,
    ) -> Result<Value, Error> {
        if depth > 32 {
            return self.error("expression exceeds 32 parsing levels");
        }
        let mut frame = Frame {
            file: file::Context::new(scope),
            parser: self,
            minimum,
            depth,
            left: None,
            right: None,
            operator: None,
            token_end: 0,
            consumed: false,
            binding: None,
            fuel: 4096,
            list_elements: Vec::new(),
            primary_state: None,
            in_primary: false,
            record_state: None,
            index_state: None,
            selector_state: None,
            slice_upper: None,
        };
        frame.file.require_fields = require_fields;
        match engine {
            Engine::Compiled(driver) => driver(&mut frame)?,
            Engine::Interpreted(program) => crate::pratt::interpret(&program, &mut frame)?,
        }
        if frame.file.state.is_some() {
            return Err(Error::ControlState {
                reason: "unfinished file at frame return",
            });
        }
        if frame.slice_upper.is_some()
            || !matches!(frame.index_state, None | Some(IndexState::Scanned(None)))
        {
            return Err(Error::ControlState {
                reason: "unfinished index at frame return",
            });
        }
        if frame.selector_pending() {
            return Err(Error::ControlState {
                reason: "unfinished selector at frame return",
            });
        }
        if frame.consumed || frame.right.is_some() {
            return Err(Error::ControlState {
                reason: "unfinished operator at frame return",
            });
        }
        frame.left.ok_or(Error::ControlState {
            reason: "missing expression result",
        })
    }

    fn atom(&mut self, end: usize) -> Result<Value, Error> {
        let start = self.offset;
        self.offset = end;
        let token = &self.source[start..self.offset];
        if self.grammar.package_fields
            && let Some((alias, name)) = token.split_once(".#")
        {
            let alias = alias.to_owned();
            let name = format!("#{name}");
            self.node()?;
            return Ok(ast::binary(
                "importedDefinition".into(),
                "alias".into(),
                "name".into(),
                Value::String(alias),
                Value::String(name),
            ));
        }
        if self.grammar.package_fields && token.starts_with('#') {
            self.node()?;
            return Ok(ast::text(
                "localDefinition".into(),
                "name".into(),
                token.into(),
            ));
        }
        if let Some(kind) = self
            .grammar
            .atoms
            .iter()
            .find(|atom| atom.token == token)
            .map(|atom| atom.kind.clone())
        {
            self.node()?;
            return Ok(ast::atom(kind));
        }
        if self.grammar.provider_fields && token.len() <= 64 {
            self.node()?;
            return Ok(ast::text(
                "packageFieldReference".into(),
                "name".into(),
                token.into(),
            ));
        }
        Err(Error::Source {
            offset: start,
            reason: "unknown atom".into(),
        })
    }

    fn integer_literal(&mut self) -> Result<i64, Error> {
        let start = self.offset;
        let scan = crate::scanner::integer_literal(self.source, start)?;
        self.offset = scan.offset;
        decode_integer_literal(&self.source[start..self.offset])
            .context(IntegerSnafu { offset: start })
    }

    fn integer(&mut self) -> Result<Value, Error> {
        let value = self.integer_literal()?;
        self.node()?;
        Ok(ast::integer(
            self.grammar.integer.kind.clone(),
            self.grammar.integer.value_field.clone(),
            value,
        ))
    }
}

/// Convert a CUE-selected spelling; lexical admission belongs to the scanner.
fn decode_integer_literal(text: &str) -> Result<i64, std::num::ParseIntError> {
    let (negative, unsigned) = match text.strip_prefix('-') {
        Some(unsigned) => (true, unsigned),
        None => (false, text),
    };
    let prefixed = unsigned
        .strip_prefix("0x")
        .or_else(|| unsigned.strip_prefix("0X"))
        .map(|digits| (digits, 16))
        .or_else(|| unsigned.strip_prefix("0b").map(|digits| (digits, 2)))
        .or_else(|| unsigned.strip_prefix("0o").map(|digits| (digits, 8)));
    let Some((digits, radix)) = prefixed else {
        return text.parse::<i64>();
    };
    if negative {
        // Parse the signed digits directly so MIN never needs a positive i64.
        i64::from_str_radix(&format!("-{digits}"), radix)
    } else {
        i64::from_str_radix(digits, radix)
    }
}

#[derive(Clone, Copy)]
enum IndexState {
    Scanned(Option<usize>),
    Advanced,
    Parsed,
    SliceScanned(Option<usize>),
    SliceAdvanced,
    SliceParsed,
}

#[derive(Clone, Copy)]
enum PrimaryState {
    Start,
    GroupScanned(Option<usize>),
    GroupAdvanced,
    GroupParsed,
    NotScanned(Option<usize>),
    NotAdvanced,
    StringExclusionAdvanced,
    StringExclusionParsed,
    NotParsed,
    NegationScanned(Option<usize>),
    NegationAdvanced,
    NegationParsed,
    BoundScanned(Option<(usize, usize)>),
    BoundAdvanced(usize),
    BoundGroupScanned(usize, Option<usize>),
    BoundGroupAdvanced(usize),
    BoundGroupParsed(usize),
    StringScanned(Option<usize>),
    ListScanned(Option<usize>),
    ListReady,
    ListParsed,
    ListAppended,
    ListClosed,
    ListEllipsisScanned(Option<usize>),
    ListEllipsisAdvanced,
    ListEllipsisParsed,
    ListEllipsisClosed,
    ConjunctionSelected(usize),
    ConjunctionNamed,
    ConjunctionCallOpened,
    ConjunctionListReady,
    ConjunctionListParsed,
    ConjunctionListAppended,
    ConjunctionListClosed,
    ConjunctionCallClosed,
    IdentifierScanned(Option<usize>),
    CallAdvanced(usize),
    CallGroupScanned(usize, Option<usize>),
    CallGroupAdvanced(usize),
    CallGroupParsed(usize),
    Done,
}

/// Native intrinsics for generated/interpreted control programs, not a Pratt loop.
/// Fields are private: control code can only use checked state transitions.
pub struct Frame<'p, 's> {
    file: file::Context,
    parser: &'p mut Parser<'s>,
    minimum: u8,
    depth: usize,
    left: Option<Value>,
    right: Option<Value>,
    operator: Option<Operator>,
    token_end: usize,
    consumed: bool,
    binding: Option<u8>,
    fuel: usize,
    list_elements: Vec<Value>,
    primary_state: Option<PrimaryState>,
    in_primary: bool,
    record_state: Option<SourceRecordState>,
    index_state: Option<IndexState>,
    selector_state: Option<SelectorState>,
    slice_upper: Option<Box<Value>>,
}

impl Frame<'_, '_> {
    pub fn step(&mut self) -> Result<(), Error> {
        self.fuel = self.fuel.checked_sub(1).ok_or(Error::ControlBudget)?;
        Ok(())
    }
    pub fn minimum(&self) -> u8 {
        self.minimum
    }
    pub fn has_operator(&self) -> bool {
        self.operator.is_some()
    }
    fn operator(&self) -> Result<&Operator, Error> {
        self.operator.as_ref().ok_or(Error::ControlState {
            reason: "no current operator",
        })
    }
    pub fn token_length(&self) -> Result<u8, Error> {
        u8::try_from(self.operator()?.token.len()).map_err(|_| Error::ControlState {
            reason: "operator token too long",
        })
    }
    pub fn precedence(&self) -> Result<u8, Error> {
        Ok(self.operator()?.precedence)
    }
    pub fn left_associative(&self) -> Result<bool, Error> {
        Ok(matches!(
            self.operator()?.associativity,
            Associativity::Left
        ))
    }
    pub fn binding_add(&self, left: u8, right: u8) -> Result<u8, Error> {
        left.checked_add(right).ok_or(Error::BindingPower)
    }
    fn expression_phase(&self) -> Result<(), Error> {
        if self.in_primary {
            return Err(Error::ControlState {
                reason: "expression operation during primary dispatch",
            });
        }
        if self.slice_upper.is_some()
            || !matches!(self.index_state, None | Some(IndexState::Scanned(None)))
        {
            return self.index_state_error();
        }
        if self.selector_pending() {
            return Self::selector_error();
        }
        Ok(())
    }
    pub fn set_binding_power(&mut self, value: u8) -> Result<(), Error> {
        self.expression_phase()?;
        self.binding = Some(value);
        Ok(())
    }
    pub fn primary(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        if self.left.is_some() || self.primary_state.is_some() {
            return Err(Error::ControlState {
                reason: "primary already started or parsed",
            });
        }
        self.primary_state = Some(PrimaryState::Start);
        self.in_primary = true;
        let result = match self.parser.primary_engine.clone() {
            Engine::Compiled(driver) => driver(self),
            Engine::Interpreted(program) => crate::pratt::interpret(&program, self),
        };
        self.in_primary = false;
        result?;
        if !matches!(self.primary_state, Some(PrimaryState::Done))
            || self.left.is_none()
            || self.index_state.is_some()
            || self.selector_state.is_some()
            || self.record_state.is_some()
            || self.slice_upper.is_some()
        {
            return Err(Error::ControlState {
                reason: "unfinished primary at return",
            });
        }
        Ok(())
    }
    fn index_state_error<T>(&self) -> Result<T, Error> {
        Err(Error::ControlState {
            reason: "invalid index stage",
        })
    }
    pub fn scan_index(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        if self.left.is_none() || self.right.is_some() || self.consumed || self.operator.is_some() {
            return self.index_state_error();
        }
        let scan = crate::scanner::list_open(self.parser.source, self.parser.offset)?;
        self.selector_state = None;
        self.index_state = Some(IndexState::Scanned(
            (scan.flag && self.parser.grammar.index.is_some()).then_some(scan.offset),
        ));
        Ok(())
    }
    pub fn has_index(&self) -> Result<bool, Error> {
        if self.in_primary {
            return self.index_state_error();
        }
        match self.index_state {
            Some(IndexState::Scanned(candidate)) => Ok(candidate.is_some()),
            _ => self.index_state_error(),
        }
    }
    fn index_phase(&self) -> Result<(), Error> {
        if self.in_primary
            || self.left.is_none()
            || self.consumed
            || self.operator.is_some()
            || self.selector_pending()
        {
            return self.index_state_error();
        }
        Ok(())
    }
    fn advance_index_cursor(&mut self, end: usize) -> Result<(), Error> {
        if end <= self.parser.offset
            || end > self.parser.source.len()
            || !self.parser.source.is_char_boundary(end)
        {
            return self.index_state_error();
        }
        self.parser.offset = end;
        Ok(())
    }
    pub fn advance_index(&mut self) -> Result<(), Error> {
        self.index_phase()?;
        let Some(IndexState::Scanned(Some(end))) = self.index_state else {
            return self.index_state_error();
        };
        if self.right.is_some() || self.slice_upper.is_some() {
            return self.index_state_error();
        }
        self.advance_index_cursor(end)?;
        self.index_state = Some(IndexState::Advanced);
        Ok(())
    }
    pub fn parse_index(&mut self, minimum: u8) -> Result<(), Error> {
        self.index_phase()?;
        if !matches!(self.index_state, Some(IndexState::Advanced))
            || self.right.is_some()
            || self.slice_upper.is_some()
        {
            return self.index_state_error();
        }
        self.right = Some(self.parser.expression(minimum, self.depth + 1)?);
        self.index_state = Some(IndexState::Parsed);
        Ok(())
    }
    pub fn close_index(&mut self) -> Result<(), Error> {
        self.index_phase()?;
        if !matches!(
            self.index_state,
            Some(IndexState::Parsed | IndexState::SliceScanned(None))
        ) || self.right.is_none()
            || self.slice_upper.is_some()
        {
            return self.index_state_error();
        }
        let constructor = self
            .parser
            .grammar
            .index
            .clone()
            .ok_or(Error::ControlState {
                reason: "index constructor disabled",
            })?;
        let scan = crate::scanner::index_close(self.parser.source, self.parser.offset)?;
        self.advance_index_cursor(scan.offset)?;
        self.parser.node()?;
        let left = self.left.take().ok_or(Error::ControlState {
            reason: "missing index left operand",
        })?;
        let right = self.right.take().ok_or(Error::ControlState {
            reason: "missing index right operand",
        })?;
        self.left = Some(ast::binary(
            constructor.kind,
            constructor.left_field,
            constructor.right_field,
            left,
            right,
        ));
        self.index_state = None;
        self.selector_state = None;
        Ok(())
    }
    fn primary_state_error<T>(&self) -> Result<T, Error> {
        Err(Error::ControlState {
            reason: "invalid primary stage",
        })
    }
    fn advance_primary(&mut self, end: usize) -> Result<(), Error> {
        if end <= self.parser.offset
            || end > self.parser.source.len()
            || !self.parser.source.is_char_boundary(end)
        {
            return self.primary_state_error();
        }
        self.parser.offset = end;
        Ok(())
    }
    pub fn whitespace(&mut self) -> Result<(), Error> {
        if !matches!(
            self.primary_state,
            Some(
                PrimaryState::Start
                    | PrimaryState::BoundAdvanced(_)
                    | PrimaryState::ListReady
                    | PrimaryState::ListEllipsisAdvanced
                    | PrimaryState::ConjunctionCallOpened
                    | PrimaryState::ConjunctionListReady
            )
        ) {
            return self.primary_state_error();
        }
        self.parser.whitespace()
    }
    pub fn scan_group(&mut self) -> Result<(), Error> {
        if let Some(PrimaryState::CallAdvanced(index)) = self.primary_state {
            let scan = crate::scanner::call_open(self.parser.source, self.parser.offset)?;
            self.primary_state = Some(PrimaryState::CallGroupScanned(
                index,
                scan.flag.then_some(scan.offset),
            ));
            return Ok(());
        }
        let bound = match self.primary_state {
            Some(PrimaryState::Start) => None,
            Some(PrimaryState::BoundAdvanced(index)) => Some(index),
            _ => return self.primary_state_error(),
        };
        let scan = crate::scanner::group_open(self.parser.source, self.parser.offset)?;
        self.primary_state = Some(match bound {
            Some(index) => PrimaryState::BoundGroupScanned(
                index,
                (scan.flag && self.parser.grammar.bounds[index].expression.is_some())
                    .then_some(scan.offset),
            ),
            None => PrimaryState::GroupScanned(scan.flag.then_some(scan.offset)),
        });
        Ok(())
    }
    pub fn group_open(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(
                PrimaryState::GroupScanned(end)
                | PrimaryState::BoundGroupScanned(_, end)
                | PrimaryState::CallGroupScanned(_, end),
            ) => Ok(end.is_some()),
            _ => self.primary_state_error(),
        }
    }
    pub fn advance_group(&mut self) -> Result<(), Error> {
        let (end, next) = match self.primary_state {
            Some(PrimaryState::GroupScanned(Some(end))) => (end, PrimaryState::GroupAdvanced),
            Some(PrimaryState::BoundGroupScanned(index, Some(end))) => {
                (end, PrimaryState::BoundGroupAdvanced(index))
            }
            Some(PrimaryState::CallGroupScanned(index, Some(end))) => {
                (end, PrimaryState::CallGroupAdvanced(index))
            }
            _ => return self.primary_state_error(),
        };
        self.advance_primary(end)?;
        self.primary_state = Some(next);
        Ok(())
    }
    pub fn parse_group(&mut self, minimum: u8) -> Result<(), Error> {
        let next = match self.primary_state {
            Some(PrimaryState::GroupAdvanced) => PrimaryState::GroupParsed,
            Some(PrimaryState::BoundGroupAdvanced(index)) => PrimaryState::BoundGroupParsed(index),
            Some(PrimaryState::CallGroupAdvanced(index)) => PrimaryState::CallGroupParsed(index),
            _ => return self.primary_state_error(),
        };
        let projection = if let PrimaryState::CallGroupParsed(index) = next
            && self.parser.grammar.provider_fields
            && self.parser.grammar.calls[index].kind == "packageListSum"
        {
            self.sum_projection()?
        } else {
            None
        };
        self.left = Some(match projection {
            Some(projection) => projection,
            None => self.parser.expression(minimum, self.depth + 1)?,
        });
        self.primary_state = Some(next);
        Ok(())
    }

    // One projection, only as the entire provider Sum operand. No filters,
    // nested clauses, computed sources or arbitrary loop bodies.
    fn sum_projection(&mut self) -> Result<Option<Value>, Error> {
        let start = self.parser.offset;
        if !self.parser.source[start..].starts_with('[') {
            return Ok(None);
        }
        self.parser.offset += 1;
        self.parser.whitespace()?;
        let after_list = self.parser.offset;
        if !self.parser.source[after_list..]
            .strip_prefix("for")
            .is_some_and(|rest| rest.starts_with([' ', '\t', '\n', '\r']))
        {
            self.parser.offset = start;
            return Ok(None);
        }
        self.parser.offset += 3;
        let binding = self.projection_identifier()?;
        if self.projection_identifier()? != "in" {
            return self.parser.error("expected in after projection binding");
        }
        let source = self.projection_identifier()?;
        self.projection_punctuation(b'{')?;
        if self.projection_identifier()? != binding {
            return self
                .parser
                .error("projection must select from its loop binding");
        }
        self.projection_punctuation(b'.')?;
        let member = self.projection_identifier()?;
        self.projection_punctuation(b'}')?;
        self.projection_punctuation(b']')?;
        if self.depth >= 30 {
            return self.parser.error("expression exceeds 32 parsing levels");
        }
        // Projection, source reference, loop binding and body selector.
        for _ in 0..4 {
            self.parser.node()?;
        }
        Ok(Some(ast::binary(
            "packageProjection".into(),
            "source".into(),
            "member".into(),
            source.into(),
            member.into(),
        )))
    }

    fn projection_identifier(&mut self) -> Result<String, Error> {
        self.parser.whitespace()?;
        let start = self.parser.offset;
        let scan = self.ordinary_label_scan()?;
        if !scan.flag || scan.offset <= start || scan.offset - start > 64 {
            return self.parser.error("expected projection identifier");
        }
        self.parser.offset = scan.offset;
        Ok(self.parser.source[start..scan.offset].to_owned())
    }

    fn projection_punctuation(&mut self, token: u8) -> Result<(), Error> {
        self.parser.whitespace()?;
        if self.parser.source.as_bytes().get(self.parser.offset) != Some(&token) {
            return self.parser.error("invalid list projection syntax");
        }
        self.parser.offset += 1;
        Ok(())
    }

    pub fn close_group(&mut self) -> Result<(), Error> {
        let constructor = match self.primary_state {
            Some(PrimaryState::GroupParsed) => None,
            Some(PrimaryState::BoundGroupParsed(index)) => {
                let expression = self.parser.grammar.bounds[index]
                    .expression
                    .as_ref()
                    .ok_or(Error::ControlState {
                        reason: "missing bound expression constructor",
                    })?;
                Some((expression.kind.clone(), expression.operand_field.clone()))
            }
            Some(PrimaryState::CallGroupParsed(index)) => {
                let call = &self.parser.grammar.calls[index];
                Some((call.kind.clone(), call.operand_field.clone()))
            }
            _ => return self.primary_state_error(),
        };
        let scan = crate::scanner::group_close(self.parser.source, self.parser.offset)?;
        self.parser.offset = scan.offset;
        if let Some((kind, field)) = constructor {
            self.parser.node()?;
            let operand = self.left.take().ok_or(Error::ControlState {
                reason: "missing unary group operand",
            })?;
            let mut value = ast::unary(kind, field, operand);
            if let Some(PrimaryState::CallGroupParsed(index)) = self.primary_state {
                let call = &self.parser.grammar.calls[index];
                if call.kind == "packageListSum" && self.parser.grammar.package_fields {
                    value["alias"] = Value::String(call.token.trim_end_matches(".Sum").into());
                }
            }
            self.left = Some(value);
        }
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    pub fn scan_not(&mut self) -> Result<(), Error> {
        if !matches!(self.primary_state, Some(PrimaryState::GroupScanned(_))) {
            return self.primary_state_error();
        }
        let scan = crate::scanner::not_prefix(self.parser.source, self.parser.offset)?;
        let candidate = if let Some(end) = self.package_not_equal()? {
            Some(end)
        } else {
            (scan.flag && self.parser.grammar.logical_not.is_some()).then_some(scan.offset)
        };
        self.primary_state = Some(PrimaryState::NotScanned(candidate));
        Ok(())
    }
    pub fn has_not(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(PrimaryState::NotScanned(end)) => Ok(end.is_some()),
            _ => self.primary_state_error(),
        }
    }
    pub fn advance_not(&mut self) -> Result<(), Error> {
        let Some(PrimaryState::NotScanned(Some(end))) = self.primary_state else {
            return self.primary_state_error();
        };
        let exclusion = self.package_not_equal()? == Some(end);
        self.advance_primary(end)?;
        self.primary_state = Some(if exclusion {
            PrimaryState::StringExclusionAdvanced
        } else {
            PrimaryState::NotAdvanced
        });
        Ok(())
    }
    fn package_not_equal(&self) -> Result<Option<usize>, Error> {
        let start = self.parser.offset;
        if !self.parser.grammar.package_fields
            || self.parser.source.as_bytes().get(start) != Some(&b'!')
        {
            return Ok(None);
        }
        let scan = crate::scanner::infix(self.parser.source, start)?;
        Ok(
            (scan.flag && self.parser.source.get(start..scan.offset) == Some("!="))
                .then_some(scan.offset),
        )
    }
    pub fn parse_not(&mut self, minimum: u8) -> Result<(), Error> {
        if matches!(
            self.primary_state,
            Some(PrimaryState::StringExclusionAdvanced)
        ) {
            self.parser.whitespace()?;
            let start = self.parser.offset;
            let scan = crate::scanner::string_literal(self.parser.source, start)?;
            let value = self
                .parser
                .source
                .get(start..scan.offset)
                .and_then(decode_string_literal)
                .ok_or_else(|| Error::Source {
                    offset: start,
                    reason: "expected literal string exclusion".into(),
                })?;
            self.advance_primary(scan.offset)?;
            self.left = Some(ast::text(
                "packageStringExclusion".into(),
                "value".into(),
                value,
            ));
            self.primary_state = Some(PrimaryState::StringExclusionParsed);
            return Ok(());
        }
        if !matches!(self.primary_state, Some(PrimaryState::NotAdvanced)) {
            return self.primary_state_error();
        }
        self.left = Some(self.parser.expression_control(
            minimum,
            self.depth + 1,
            self.file.scope,
            self.parser.engine.clone(),
        )?);
        self.primary_state = Some(PrimaryState::NotParsed);
        Ok(())
    }
    pub fn build_not(&mut self) -> Result<(), Error> {
        if matches!(
            self.primary_state,
            Some(PrimaryState::StringExclusionParsed)
        ) {
            self.parser.node()?;
            self.primary_state = Some(PrimaryState::Done);
            return Ok(());
        }
        if !matches!(self.primary_state, Some(PrimaryState::NotParsed)) {
            return self.primary_state_error();
        }
        self.parser.node()?;
        let operand = self.left.take().ok_or(Error::ControlState {
            reason: "missing logical not operand",
        })?;
        let constructor = self
            .parser
            .grammar
            .logical_not
            .as_ref()
            .ok_or(Error::ControlState {
                reason: "missing logical not constructor",
            })?;
        self.left = Some(ast::unary(
            constructor.kind.clone(),
            constructor.operand_field.clone(),
            operand,
        ));
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    pub fn scan_negation(&mut self) -> Result<(), Error> {
        if !matches!(
            self.primary_state,
            Some(PrimaryState::GroupScanned(_) | PrimaryState::NotScanned(_))
        ) {
            return self.primary_state_error();
        }
        let scan = crate::scanner::negation_prefix(self.parser.source, self.parser.offset)?;
        let candidate =
            (scan.flag && self.parser.grammar.negation.is_some()).then_some(scan.offset);
        self.primary_state = Some(PrimaryState::NegationScanned(candidate));
        Ok(())
    }
    pub fn has_negation(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(PrimaryState::NegationScanned(end)) => Ok(end.is_some()),
            _ => self.primary_state_error(),
        }
    }
    pub fn advance_negation(&mut self) -> Result<(), Error> {
        let Some(PrimaryState::NegationScanned(Some(end))) = self.primary_state else {
            return self.primary_state_error();
        };
        self.advance_primary(end)?;
        self.primary_state = Some(PrimaryState::NegationAdvanced);
        Ok(())
    }
    pub fn parse_negation(&mut self, minimum: u8) -> Result<(), Error> {
        if !matches!(self.primary_state, Some(PrimaryState::NegationAdvanced)) {
            return self.primary_state_error();
        }
        self.left = Some(self.parser.expression_control(
            minimum,
            self.depth + 1,
            self.file.scope,
            self.parser.engine.clone(),
        )?);
        self.primary_state = Some(PrimaryState::NegationParsed);
        Ok(())
    }
    pub fn build_negation(&mut self) -> Result<(), Error> {
        if !matches!(self.primary_state, Some(PrimaryState::NegationParsed)) {
            return self.primary_state_error();
        }
        self.parser.node()?;
        let operand = self.left.take().ok_or(Error::ControlState {
            reason: "missing negation operand",
        })?;
        let negation = self
            .parser
            .grammar
            .negation
            .as_ref()
            .ok_or(Error::ControlState {
                reason: "missing negation constructor",
            })?;
        self.left = Some(ast::unary(
            negation.kind.clone(),
            negation.operand_field.clone(),
            operand,
        ));
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    pub fn scan_bound(&mut self) -> Result<(), Error> {
        if !matches!(
            self.primary_state,
            Some(
                PrimaryState::GroupScanned(_)
                    | PrimaryState::NotScanned(_)
                    | PrimaryState::NegationScanned(_)
            )
        ) {
            return self.primary_state_error();
        }
        let scan = crate::scanner::bound_prefix(self.parser.source, self.parser.offset)?;
        let spelling = &self.parser.source[self.parser.offset..scan.offset];
        let candidate = self
            .parser
            .grammar
            .bounds
            .iter()
            .position(|bound| scan.flag && bound.token == spelling)
            .map(|index| (index, scan.offset));
        self.primary_state = Some(PrimaryState::BoundScanned(candidate));
        Ok(())
    }
    pub fn has_bound(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(PrimaryState::BoundScanned(candidate)) => Ok(candidate.is_some()),
            _ => self.primary_state_error(),
        }
    }
    pub fn advance_bound(&mut self) -> Result<(), Error> {
        let Some(PrimaryState::BoundScanned(Some((index, end)))) = self.primary_state else {
            return self.primary_state_error();
        };
        self.advance_primary(end)?;
        self.primary_state = Some(PrimaryState::BoundAdvanced(index));
        Ok(())
    }
    pub fn parse_bound(&mut self) -> Result<(), Error> {
        let index = match self.primary_state {
            Some(
                PrimaryState::BoundAdvanced(index) | PrimaryState::BoundGroupScanned(index, None),
            ) => index,
            _ => return self.primary_state_error(),
        };
        let bound = self.parser.grammar.bounds[index].clone();
        if self.parser.grammar.package_fields {
            let start = self.parser.offset;
            let scan = self.ordinary_label_scan()?;
            if scan.flag {
                let name = self.parser.source[start..scan.offset].to_owned();
                self.advance_primary(scan.offset)?;
                self.parser.node()?;
                self.left = Some(ast::binary(
                    "packageFieldBound".into(),
                    "operator".into(),
                    "name".into(),
                    bound.kind.into(),
                    name.into(),
                ));
                self.primary_state = Some(PrimaryState::Done);
                return Ok(());
            }
        }
        let value = self.parser.integer_literal()?;
        self.parser.node()?;
        self.left = Some(ast::integer(bound.kind, bound.value_field, value));
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    pub fn scan_string(&mut self) -> Result<(), Error> {
        if !matches!(self.primary_state, Some(PrimaryState::BoundScanned(_))) {
            return self.primary_state_error();
        }
        let start = self.package_string_start()?;
        let scan = crate::scanner::string_literal(self.parser.source, start)?;
        let candidate = (scan.flag && self.parser.grammar.text.is_some()).then_some(scan.offset);
        self.primary_state = Some(PrimaryState::StringScanned(candidate));
        Ok(())
    }
    pub fn has_string(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(PrimaryState::StringScanned(end)) => Ok(end.is_some()),
            _ => self.primary_state_error(),
        }
    }
    pub fn parse_string(&mut self) -> Result<(), Error> {
        let Some(PrimaryState::StringScanned(Some(end))) = self.primary_state else {
            return self.primary_state_error();
        };
        let start = self.package_string_start()?;
        let preferred = start != self.parser.offset;
        let Some(slice) = self.parser.source.get(start..end).filter(|_| end > start) else {
            return self.primary_state_error();
        };
        let value = decode_string_literal(slice).ok_or_else(|| Error::Source {
            offset: start,
            reason: "invalid string literal".to_owned(),
        })?;
        let text = self
            .parser
            .grammar
            .text
            .as_ref()
            .ok_or(Error::ControlState {
                reason: "missing string constructor",
            })?;
        let kind = if preferred {
            "packagePreferredString".into()
        } else {
            text.kind.clone()
        };
        let field = text.value_field.clone();
        self.parser.node()?;
        self.advance_primary(end)?;
        self.left = Some(ast::text(kind, field, value));
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    /// Probe a CUE-selected opening span without consuming it.
    pub fn scan_list(&mut self) -> Result<(), Error> {
        if !matches!(self.primary_state, Some(PrimaryState::StringScanned(None))) {
            return self.primary_state_error();
        }
        let scan = crate::scanner::list_open(self.parser.source, self.parser.offset)?;
        let candidate = (scan.flag && self.parser.grammar.list.is_some()).then_some(scan.offset);
        self.primary_state = Some(PrimaryState::ListScanned(candidate));
        Ok(())
    }
    pub fn has_list(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(PrimaryState::ListScanned(end)) => Ok(end.is_some()),
            _ => self.primary_state_error(),
        }
    }
    pub fn advance_list(&mut self) -> Result<(), Error> {
        let Some(PrimaryState::ListScanned(Some(end))) = self.primary_state else {
            return self.primary_state_error();
        };
        self.advance_primary(end)?;
        self.list_elements.clear();
        self.primary_state = Some(PrimaryState::ListReady);
        Ok(())
    }
    pub fn probe_list_end(&mut self) -> Result<(), Error> {
        let closed = match self.primary_state {
            Some(PrimaryState::ListReady) => PrimaryState::ListClosed,
            Some(PrimaryState::ConjunctionListReady) => PrimaryState::ConjunctionListClosed,
            _ => return self.primary_state_error(),
        };
        let scan = crate::scanner::list_close(self.parser.source, self.parser.offset)?;
        if scan.flag {
            self.advance_primary(scan.offset)?;
            self.primary_state = Some(closed);
        }
        Ok(())
    }
    pub fn has_list_element(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(PrimaryState::ListReady | PrimaryState::ConjunctionListReady) => Ok(true),
            Some(PrimaryState::ListClosed | PrimaryState::ConjunctionListClosed) => Ok(false),
            _ => self.primary_state_error(),
        }
    }
    pub fn parse_list_element(&mut self, minimum: u8) -> Result<(), Error> {
        let next = match self.primary_state {
            Some(PrimaryState::ListReady | PrimaryState::ListEllipsisScanned(None)) => {
                PrimaryState::ListParsed
            }
            Some(PrimaryState::ListEllipsisAdvanced) => PrimaryState::ListEllipsisParsed,
            Some(PrimaryState::ConjunctionListReady) => PrimaryState::ConjunctionListParsed,
            _ => return self.primary_state_error(),
        };
        if self.left.is_some() {
            return self.primary_state_error();
        }
        self.left = Some(self.parser.expression(minimum, self.depth + 1)?);
        self.primary_state = Some(next);
        Ok(())
    }
    pub fn append_list_element(&mut self) -> Result<(), Error> {
        let next = match self.primary_state {
            Some(PrimaryState::ListParsed) => PrimaryState::ListAppended,
            Some(PrimaryState::ConjunctionListParsed) => PrimaryState::ConjunctionListAppended,
            _ => return self.primary_state_error(),
        };
        if self.list_elements.len() >= 64 {
            return self.parser.error("list exceeds 64 elements");
        }
        let element = self.left.take().ok_or(Error::ControlState {
            reason: "missing list element",
        })?;
        self.list_elements.push(element);
        self.primary_state = Some(next);
        Ok(())
    }
    pub fn advance_list_tail(&mut self) -> Result<(), Error> {
        let (closed, ready) = match self.primary_state {
            Some(PrimaryState::ListAppended) => (PrimaryState::ListClosed, PrimaryState::ListReady),
            Some(PrimaryState::ConjunctionListAppended) => (
                PrimaryState::ConjunctionListClosed,
                PrimaryState::ConjunctionListReady,
            ),
            _ => return self.primary_state_error(),
        };
        let scan = crate::scanner::list_tail(self.parser.source, self.parser.offset)?;
        self.advance_primary(scan.offset)?;
        self.primary_state = Some(if scan.flag { closed } else { ready });
        Ok(())
    }
    pub fn build_list(&mut self) -> Result<(), Error> {
        if !matches!(self.primary_state, Some(PrimaryState::ListClosed)) || self.left.is_some() {
            return self.primary_state_error();
        }
        let constructor = self
            .parser
            .grammar
            .list
            .clone()
            .ok_or(Error::ControlState {
                reason: "missing list constructor",
            })?;
        self.parser.node()?;
        self.left = Some(ast::unary(
            constructor.kind,
            constructor.elements_field,
            Value::Array(std::mem::take(&mut self.list_elements)),
        ));
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    pub fn scan_identifier(&mut self) -> Result<(), Error> {
        if !matches!(
            self.primary_state,
            Some(
                PrimaryState::BoundScanned(_)
                    | PrimaryState::StringScanned(_)
                    | PrimaryState::ListScanned(_)
            )
        ) {
            return self.primary_state_error();
        }
        if self.parser.grammar.package_fields {
            let suffix = &self.parser.source[self.parser.offset..];
            if let Some(call) = self.parser.grammar.calls.iter().find(|call| {
                call.kind == "packageListSum"
                    && suffix.strip_prefix(&call.token).is_some_and(|rest| {
                        matches!(
                            rest.as_bytes().first(),
                            None | Some(b'(' | b' ' | b'\t' | b'\n' | b'\r')
                        )
                    })
            }) {
                self.primary_state = Some(PrimaryState::IdentifierScanned(Some(
                    self.parser.offset + call.token.len(),
                )));
                return Ok(());
            }
        }
        let package = if self.parser.grammar.package_fields {
            Some(
                if self.parser.source.as_bytes().get(self.parser.offset) == Some(&b'#') {
                    self.local_definition_scan()?
                } else {
                    self.package_reference_scan()?
                },
            )
        } else {
            None
        };
        let scan = match package {
            Some(scan) if scan.flag => scan,
            _ => crate::scanner::identifier(self.parser.source, self.parser.offset)?,
        };
        self.primary_state = Some(PrimaryState::IdentifierScanned(
            scan.flag.then_some(scan.offset),
        ));
        Ok(())
    }
    pub fn has_identifier(&self) -> Result<bool, Error> {
        match self.primary_state {
            Some(PrimaryState::IdentifierScanned(end)) => Ok(end.is_some()),
            _ => self.primary_state_error(),
        }
    }
    fn call_candidate(&self) -> Result<Option<(usize, usize)>, Error> {
        if self.record_state.is_some() {
            return self.primary_state_error();
        }
        let Some(PrimaryState::IdentifierScanned(end)) = self.primary_state else {
            return self.primary_state_error();
        };
        let Some(end) = end else {
            return Ok(None);
        };
        let start = self.parser.offset;
        let Some(token) = self.parser.source.get(start..end).filter(|_| end > start) else {
            return self.primary_state_error();
        };
        Ok(self
            .parser
            .grammar
            .calls
            .iter()
            .position(|call| call.token == token)
            .map(|index| (index, end)))
    }
    pub fn has_call(&self) -> Result<bool, Error> {
        Ok(self.call_candidate()?.is_some())
    }
    pub fn advance_call(&mut self) -> Result<(), Error> {
        let Some((index, end)) = self.call_candidate()? else {
            return self.primary_state_error();
        };
        self.advance_primary(end)?;
        self.primary_state = Some(PrimaryState::CallAdvanced(index));
        Ok(())
    }
    pub fn parse_atom(&mut self) -> Result<(), Error> {
        if self.record_state.is_some() {
            return self.primary_state_error();
        }
        let Some(PrimaryState::IdentifierScanned(Some(end))) = self.primary_state else {
            return self.primary_state_error();
        };
        self.left = Some(self.parser.atom(end)?);
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    pub fn parse_integer(&mut self) -> Result<(), Error> {
        if self.record_state.is_some()
            || !matches!(self.primary_state, Some(PrimaryState::IdentifierScanned(_)))
        {
            return self.primary_state_error();
        }
        self.left = Some(self.parser.integer()?);
        self.primary_state = Some(PrimaryState::Done);
        Ok(())
    }
    pub fn after_operand(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        if self.left.is_none() {
            return Err(Error::ControlState {
                reason: "operand not parsed",
            });
        }
        self.parser.after_operand()
    }
    pub fn lookup_operator(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        if self.left.is_none() || self.consumed {
            return Err(Error::ControlState {
                reason: "operator lookup out of order",
            });
        }
        let token = crate::scanner::infix(self.parser.source, self.parser.offset)?;
        if !token.flag && self.parser.grammar.package_fields {
            let pipe = self.package_disjunction_scan()?;
            if pipe.flag {
                self.operator = Some(Operator {
                    token: "|".into(),
                    kind: "packageDisjunction".into(),
                    left_field: "left".into(),
                    right_field: "right".into(),
                    precedence: 4,
                    associativity: Associativity::Left,
                });
                self.token_end = pipe.offset;
                self.binding = None;
                return Ok(());
            }
        }
        let spelling = &self.parser.source[self.parser.offset..token.offset];
        self.operator = self
            .parser
            .grammar
            .operators
            .iter()
            .find(|op| token.flag && op.token == spelling)
            .cloned();
        self.token_end = token.offset;
        self.binding = None;
        Ok(())
    }
    pub fn advance_operator(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        self.operator()?;
        if self.consumed || self.token_end <= self.parser.offset {
            return Err(Error::ControlState {
                reason: "operator already consumed or not advancing",
            });
        }
        self.parser.offset = self.token_end;
        self.consumed = true;
        Ok(())
    }
    pub fn after_word_operator(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        if !self.consumed || self.right.is_some() {
            return Err(Error::ControlState {
                reason: "operator trivia out of order",
            });
        }
        let scan = crate::scanner::after_word_operator(self.parser.source, self.parser.offset)?;
        self.parser.offset = scan.offset;
        Ok(())
    }
    pub fn parse_right(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        if !self.consumed || self.right.is_some() {
            return Err(Error::ControlState {
                reason: "right parse out of order",
            });
        }
        let minimum = self.binding.ok_or(Error::ControlState {
            reason: "binding power not set",
        })?;
        self.right = Some(self.parser.expression_control(
            minimum,
            self.depth + 1,
            self.file.scope,
            self.parser.engine.clone(),
        )?);
        Ok(())
    }
    pub fn build_binary(&mut self) -> Result<(), Error> {
        self.expression_phase()?;
        let op = self.operator.take().ok_or(Error::ControlState {
            reason: "no current operator",
        })?;
        let left = self.left.take().ok_or(Error::ControlState {
            reason: "missing left operand",
        })?;
        let right = self.right.take().ok_or(Error::ControlState {
            reason: "missing right operand",
        })?;
        self.parser.node()?;
        self.left = Some(ast::binary(
            op.kind,
            op.left_field,
            op.right_field,
            left,
            right,
        ));
        self.consumed = false;
        self.binding = None;
        Ok(())
    }
}

#[cfg(test)]
#[path = "parser/index_tests.rs"]
mod index_tests;

/// Checked conversion after CUE admission, not source lexical policy. Allocate a
/// JSON-compatible spelling so quote, backslash and control scalars stay escaped;
/// the JSON decoder still validates the complete literal and existing escapes.
fn decode_string_literal(slice: &str) -> Option<String> {
    use std::fmt::Write;

    if !slice.contains("\\U") {
        return serde_json::from_str(slice).ok();
    }
    let mut json = String::new();
    let mut offset = 0usize;
    while offset < slice.len() {
        let ch = slice.get(offset..)?.chars().next()?;
        offset = offset.checked_add(ch.len_utf8())?;
        if ch != '\\' {
            json.push(ch);
            continue;
        }
        // Consume ordinary escapes together, including a literal backslash, so
        // an escaped backslash cannot introduce a wide Unicode conversion.
        let escaped = slice.get(offset..)?.chars().next()?;
        offset = offset.checked_add(escaped.len_utf8())?;
        if escaped != 'U' {
            json.push('\\');
            json.push(escaped);
            continue;
        }
        let end = offset.checked_add(8)?;
        let digits = slice.get(offset..end)?;
        let mut value = 0u32;
        for digit in digits.bytes() {
            if !digit.is_ascii_hexdigit() {
                return None;
            }
            value = value
                .checked_mul(16)?
                .checked_add((digit as char).to_digit(16)?)?;
        }
        let scalar = char::from_u32(value)?;
        let mut units = [0u16; 2];
        for unit in scalar.encode_utf16(&mut units) {
            write!(json, "\\u{unit:04X}").ok()?;
        }
        offset = end;
    }
    serde_json::from_str(&json).ok()
}

#[cfg(test)]
mod bound_group_state_tests {
    use super::*;

    const GRAMMAR: &str = r#"{
        "formatVersion":1,"integer":{"kind":"integer","valueField":"value"},
        "calls":[{"token":"len","kind":"length","operandField":"child"}],
        "bounds":[{"token":">=","kind":"lowerBound","valueField":"value",
            "expression":{"kind":"threshold","operandField":"child"}}],
        "group":{"open":"(","close":")"},
        "operators":[{"token":"+","kind":"add","leftField":"left",
            "rightField":"right","precedence":10,"associativity":"left"}]
    }"#;

    #[test]
    fn bound_group_stages_and_checked_commit() -> Result<(), Box<dyn std::error::Error>> {
        let grammar: Grammar = serde_json::from_str(GRAMMAR)?;
        grammar.validate()?;
        let mut parser = Parser {
            source: "(λ)",
            conjunction_engine: Engine::Compiled(generated_conjunction::execute),
            grammar: &grammar,
            offset: 0,
            nodes: 0,
            engine: Engine::Compiled(generated::execute),
            primary_engine: Engine::Compiled(generated_primary::execute),
            record_engine: Engine::Compiled(generated_record::execute),
        };
        let mut frame = Frame {
            record_state: None,
            parser: &mut parser,
            minimum: 0,
            depth: 0,
            left: None,
            right: None,
            operator: None,
            token_end: 0,
            consumed: false,
            binding: None,
            fuel: 4096,
            list_elements: Vec::new(),
            primary_state: Some(PrimaryState::BoundAdvanced(0)),
            in_primary: true,
            index_state: None,
            selector_state: None,
            slice_upper: None,
            file: Default::default(),
        };
        frame.scan_group()?;
        assert!(frame.group_open()?);
        assert!(frame.parse_bound().is_err());
        assert!(frame.parse_group(0).is_err());
        assert!(frame.close_group().is_err());
        assert!(frame.whitespace().is_err());
        assert!(frame.scan_bound().is_err());
        for end in [0, 2, 5] {
            frame.primary_state = Some(PrimaryState::BoundGroupScanned(0, Some(end)));
            assert!(frame.advance_group().is_err());
            assert_eq!(frame.parser.offset, 0);
        }
        frame.primary_state = Some(PrimaryState::BoundGroupScanned(0, Some(1)));
        frame.advance_group()?;
        assert!(matches!(
            frame.primary_state,
            Some(PrimaryState::BoundGroupAdvanced(0))
        ));
        assert!(frame.close_group().is_err());
        assert!(frame.scan_group().is_err());
        frame.left = Some(serde_json::json!({"kind":"integer","value":3}));
        frame.primary_state = Some(PrimaryState::BoundGroupParsed(0));
        assert!(frame.lookup_operator().is_err());
        assert!(frame.primary().is_err());
        assert!(frame.close_group().is_err()); // Missing close never builds a wrapper.
        assert_eq!(frame.parser.nodes, 0);
        frame.parser.offset = 3;
        frame.close_group()?;
        assert_eq!(
            frame.left,
            Some(serde_json::json!({
                "kind":"threshold","child":{"kind":"integer","value":3}
            }))
        );
        assert_eq!(frame.parser.nodes, 1);
        assert!(frame.close_group().is_err());
        Ok(())
    }

    #[test]
    fn call_stages_and_checked_name_commit() -> Result<(), Box<dyn std::error::Error>> {
        let grammar: Grammar = serde_json::from_str(GRAMMAR)?;
        let mut parser = Parser {
            source: "len(λ)",
            conjunction_engine: Engine::Compiled(generated_conjunction::execute),
            grammar: &grammar,
            offset: 0,
            nodes: 0,
            engine: Engine::Compiled(generated::execute),
            primary_engine: Engine::Compiled(generated_primary::execute),
            record_engine: Engine::Compiled(generated_record::execute),
        };
        let mut frame = Frame {
            record_state: None,
            parser: &mut parser,
            minimum: 0,
            depth: 0,
            left: None,
            right: None,
            operator: None,
            token_end: 0,
            consumed: false,
            binding: None,
            fuel: 4096,
            list_elements: Vec::new(),
            primary_state: Some(PrimaryState::Start),
            in_primary: true,
            index_state: None,
            selector_state: None,
            slice_upper: None,
            file: Default::default(),
        };
        assert!(frame.has_call().is_err());
        assert!(frame.advance_call().is_err());
        for end in [0, 5, 8] {
            // No progress, split scalar, out of bounds.
            frame.primary_state = Some(PrimaryState::IdentifierScanned(Some(end)));
            assert!(frame.has_call().is_err());
            assert!(frame.advance_call().is_err());
            assert_eq!(frame.parser.offset, 0);
        }
        frame.primary_state = Some(PrimaryState::IdentifierScanned(Some(2)));
        assert!(!frame.has_call()?); // Partial names never fall back.
        assert!(frame.advance_call().is_err());
        frame.primary_state = Some(PrimaryState::IdentifierScanned(None));
        assert!(!frame.has_call()?);
        frame.primary_state = Some(PrimaryState::IdentifierScanned(Some(3)));
        assert!(frame.has_call()?);
        frame.advance_call()?;
        assert_eq!(frame.parser.offset, 3);
        assert!(frame.whitespace().is_err());
        assert!(frame.advance_call().is_err());
        assert!(frame.parse_atom().is_err());
        assert!(frame.advance_group().is_err());
        frame.scan_group()?;
        assert!(frame.group_open()?);
        assert!(frame.parse_group(0).is_err());
        assert!(frame.close_group().is_err());
        frame.advance_group()?;
        assert!(frame.scan_group().is_err());
        assert!(frame.close_group().is_err());
        frame.left = Some(serde_json::json!({"kind":"integer","value":1}));
        frame.primary_state = Some(PrimaryState::CallGroupParsed(0));
        assert!(frame.lookup_operator().is_err());
        assert!(frame.primary().is_err());
        assert!(frame.close_group().is_err());
        assert_eq!(frame.parser.nodes, 0);
        frame.parser.offset = 6;
        frame.close_group()?;
        assert_eq!(
            frame.left,
            Some(serde_json::json!({
                "kind":"length","child":{"kind":"integer","value":1}
            }))
        );
        assert_eq!(frame.parser.nodes, 1);
        assert!(frame.close_group().is_err());
        Ok(())
    }

    #[test]
    fn unfinished_call_is_not_an_expression_result() {
        fn unfinished_call(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
            if frame.depth > 0 {
                return generated_primary::execute(frame);
            }
            frame.scan_group()?;
            frame.scan_bound()?;
            frame.scan_identifier()?;
            frame.advance_call()?;
            frame.scan_group()?;
            frame.advance_group()?;
            frame.parse_group(0)
        }
        let error = parse_with_drivers("len(1)", GRAMMAR, generated::execute, unfinished_call)
            .expect_err("unfinished call must fail");
        assert!(matches!(
            error,
            Error::ControlState {
                reason: "unfinished primary at return"
            }
        ));
    }

    fn unfinished(frame: &mut Frame<'_, '_>) -> Result<(), Error> {
        if frame.depth > 0 {
            return generated_primary::execute(frame);
        }
        frame.scan_group()?;
        frame.scan_bound()?;
        frame.advance_bound()?;
        frame.scan_group()?;
        frame.advance_group()?;
        frame.parse_group(0)
    }

    #[test]
    fn unfinished_bound_group_is_not_an_expression_result() {
        let error = parse_with_drivers(">=(1)", GRAMMAR, generated::execute, unfinished)
            .expect_err("unfinished bound group must fail");
        assert!(matches!(
            error,
            Error::ControlState {
                reason: "unfinished primary at return"
            }
        ));
    }
}

#[cfg(test)]
mod list_state_tests {
    use super::*;

    #[test]
    fn list_stages_and_checked_opening() -> Result<(), Box<dyn std::error::Error>> {
        let grammar: Grammar = serde_json::from_str(
            r#"{
            "formatVersion":1,"integer":{"kind":"integer","valueField":"value"},
            "list":{"kind":"items","elementsField":"children"},
            "group":{"open":"(","close":")"},
            "operators":[{"token":"+","kind":"add","leftField":"left",
                "rightField":"right","precedence":10,"associativity":"left"}]
        }"#,
        )?;
        grammar.validate()?;
        let mut parser = Parser {
            source: "[λ]",
            conjunction_engine: Engine::Compiled(generated_conjunction::execute),
            grammar: &grammar,
            offset: 0,
            nodes: 0,
            engine: Engine::Compiled(generated::execute),
            primary_engine: Engine::Compiled(generated_primary::execute),
            record_engine: Engine::Compiled(generated_record::execute),
        };
        let mut frame = Frame {
            record_state: None,
            parser: &mut parser,
            minimum: 0,
            depth: 0,
            left: None,
            right: None,
            operator: None,
            token_end: 0,
            consumed: false,
            binding: None,
            fuel: 4096,
            list_elements: Vec::new(),
            primary_state: Some(PrimaryState::Start),
            in_primary: true,
            index_state: None,
            selector_state: None,
            slice_upper: None,
            file: Default::default(),
        };
        assert!(frame.scan_list().is_err());
        assert!(frame.has_list().is_err());
        assert!(frame.advance_list().is_err());
        assert!(frame.probe_list_end().is_err());
        assert!(frame.has_list_element().is_err());
        assert!(frame.parse_list_element(0).is_err());
        assert!(frame.append_list_element().is_err());
        assert!(frame.advance_list_tail().is_err());
        assert!(frame.build_list().is_err());
        // Tail operations cannot enter from ordinary or conjunction stages.
        for state in [
            PrimaryState::Start,
            PrimaryState::ListClosed,
            PrimaryState::ListParsed,
            PrimaryState::ListAppended,
            PrimaryState::ConjunctionListReady,
            PrimaryState::ConjunctionListParsed,
            PrimaryState::ConjunctionListClosed,
        ] {
            frame.primary_state = Some(state);
            assert!(frame.probe_list_ellipsis().is_err());
            assert!(frame.has_list_ellipsis().is_err());
            assert!(frame.advance_list_ellipsis().is_err());
            assert!(frame.close_list_ellipsis().is_err());
            assert!(frame.build_typed_list().is_err());
            assert_eq!(frame.parser.offset, 0);
        }
        frame.primary_state = Some(PrimaryState::ListReady);
        frame.probe_list_ellipsis()?;
        assert!(!frame.has_list_ellipsis()?);
        assert!(frame.probe_list_ellipsis().is_err());
        assert!(frame.advance_list_ellipsis().is_err());
        assert!(frame.close_list_ellipsis().is_err());
        assert!(frame.build_typed_list().is_err());
        // A recognized marker cannot commit without constructor metadata.
        frame.parser.source = "...int]";
        frame.primary_state = Some(PrimaryState::ListReady);
        frame.probe_list_ellipsis()?;
        assert!(frame.has_list_ellipsis()?);
        assert!(frame.advance_list_ellipsis().is_err());
        assert_eq!(frame.parser.offset, 0);
        frame.parser.source = "[λ]";
        for end in [0, 2, 5] {
            frame.primary_state = Some(PrimaryState::ListScanned(Some(end)));
            assert!(frame.advance_list().is_err());
            assert_eq!(frame.parser.offset, 0);
        }
        frame.primary_state = Some(PrimaryState::StringScanned(None));
        frame.scan_list()?;
        assert!(frame.has_list()?);
        frame.advance_list()?;
        assert_eq!(frame.parser.offset, 1);
        assert!(frame.has_list_element()?);
        frame.whitespace()?;
        frame.probe_list_end()?;
        assert!(frame.has_list_element()?);
        assert!(frame.advance_list_tail().is_err());
        assert!(frame.build_list().is_err());
        assert!(frame.lookup_operator().is_err());
        assert!(frame.primary().is_err());
        // Seed the child result to isolate buffer ownership from lexical policy.
        frame.left = Some(serde_json::json!({"kind":"integer","value":1}));
        frame.primary_state = Some(PrimaryState::ListParsed);
        frame.append_list_element()?;
        assert!(frame.left.is_none());
        assert!(frame.append_list_element().is_err());
        assert!(frame.parse_list_element(0).is_err());
        assert!(frame.probe_list_end().is_err());
        assert!(frame.has_list_element().is_err());
        frame.parser.offset = 3;
        frame.advance_list_tail()?;
        assert!(!frame.has_list_element()?);
        assert!(frame.advance_list_tail().is_err());
        assert!(frame.probe_list_end().is_err());
        frame.build_list()?;
        assert_eq!(
            frame.left,
            Some(serde_json::json!({
                "kind":"items","children":[{"kind":"integer","value":1}]
            }))
        );
        assert_eq!(frame.parser.nodes, 1);
        assert!(frame.list_elements.is_empty());
        assert!(frame.build_list().is_err());
        // A parsed tail is never appendable as a prefix or buildable as fixed.
        frame.primary_state = Some(PrimaryState::ListEllipsisParsed);
        assert!(frame.append_list_element().is_err());
        assert!(frame.advance_list_tail().is_err());
        assert!(frame.build_list().is_err());
        assert!(frame.parse_list_element(0).is_err());
        assert!(frame.probe_list_end().is_err());
        frame.primary_state = Some(PrimaryState::ListEllipsisClosed);
        assert!(frame.close_list_ellipsis().is_err());
        assert!(frame.build_typed_list().is_err()); // Still no metadata.
        assert_eq!(frame.parser.nodes, 1);
        Ok(())
    }
}

#[cfg(test)]
mod integer_codec_tests {
    use super::decode_integer_literal;
    use std::num::IntErrorKind;

    #[test]
    fn fixed_radix_values_and_signed_extrema() -> Result<(), std::num::ParseIntError> {
        for (source, expected) in [
            ("0b101010", 42),
            ("0o52", 42),
            ("0x2a", 42),
            ("0X2A", 42),
            ("-0b101010", -42),
            ("-0o52", -42),
            ("-0x2A", -42),
            ("-0X2a", -42),
            ("0b0", 0),
            ("-0b0", 0),
            ("0o0", 0),
            ("-0o0", 0),
            ("0x0", 0),
            ("-0X0", 0),
            (
                "0b111111111111111111111111111111111111111111111111111111111111111",
                i64::MAX,
            ),
            (
                "-0b1000000000000000000000000000000000000000000000000000000000000000",
                i64::MIN,
            ),
            ("0o777777777777777777777", i64::MAX),
            ("-0o1000000000000000000000", i64::MIN),
            ("0x7fffffffffffffff", i64::MAX),
            ("-0x8000000000000000", i64::MIN),
            ("0X7FFFFFFFFFFFFFFF", i64::MAX),
            ("-0X8000000000000000", i64::MIN),
        ] {
            assert_eq!(decode_integer_literal(source)?, expected, "{source}");
        }
        Ok(())
    }

    #[test]
    fn standard_range_and_digit_errors() {
        for (source, expected) in [
            (
                "0b1000000000000000000000000000000000000000000000000000000000000000",
                IntErrorKind::PosOverflow,
            ),
            (
                "-0b1000000000000000000000000000000000000000000000000000000000000001",
                IntErrorKind::NegOverflow,
            ),
            ("0o1000000000000000000000", IntErrorKind::PosOverflow),
            ("-0o1000000000000000000001", IntErrorKind::NegOverflow),
            ("0x8000000000000000", IntErrorKind::PosOverflow),
            ("-0x8000000000000001", IntErrorKind::NegOverflow),
            ("0X8000000000000000", IntErrorKind::PosOverflow),
            ("-0X8000000000000001", IntErrorKind::NegOverflow),
            ("0b2", IntErrorKind::InvalidDigit),
            ("0o8", IntErrorKind::InvalidDigit),
            ("0xg", IntErrorKind::InvalidDigit),
            ("0B1", IntErrorKind::InvalidDigit),
            ("0O1", IntErrorKind::InvalidDigit),
            ("0x１", IntErrorKind::InvalidDigit),
            ("0b1_0", IntErrorKind::InvalidDigit),
            ("0x", IntErrorKind::Empty),
            ("-0o", IntErrorKind::InvalidDigit),
        ] {
            let error = decode_integer_literal(source).expect_err(source);
            assert_eq!(error.kind(), &expected, "{source}");
        }
    }

    #[test]
    fn decimal_conversion_remains_the_standard_fast_path() {
        // Conversion deliberately does not replace CUE lexical policy.
        for source in [
            "0",
            "-0",
            "42",
            "-42",
            "01",
            "+1",
            "",
            "-",
            "１",
            "1_0",
            "9223372036854775807",
            "-9223372036854775808",
            "9223372036854775808",
            "-9223372036854775809",
        ] {
            assert_eq!(
                decode_integer_literal(source),
                source.parse::<i64>(),
                "{source}"
            );
        }
    }
}

#[cfg(test)]
mod string_codec_tests {
    use super::decode_string_literal;

    #[test]
    fn fixed_scalar_oracles_and_json_sensitive_values() {
        for (source, expected) in [
            (r#""\U0001F980""#, "🦀"),
            (r#""\U00000022""#, "\""),
            (r#""\U0000005C""#, "\\"),
            (r#""\U0000002F""#, "/"),
            (r#""\U00000000\U00000008\U0000000C""#, "\0\u{8}\u{c}"),
            (r#""\U00000009\U0000000A\U0000000D""#, "\t\n\r"),
            (
                r#""\U0000feff\U0000FDD0\U0010ffff""#,
                "\u{feff}\u{fdd0}\u{10ffff}",
            ),
            (r#""λ\u0061\U0001f980\uD83E\uDD80\n""#, "λa🦀🦀\n"),
            (r#""\U000000220\U0000005C\U00000000λ""#, "\"0\\\0λ"),
            // Eight digits are consumed; following hex characters are text.
            (r#""\U000000410""#, "A0"),
        ] {
            assert_eq!(
                decode_string_literal(source).as_deref(),
                Some(expected),
                "{source}"
            );
        }
    }

    #[test]
    fn sampled_planes_and_scalar_boundaries() -> Result<(), Box<dyn std::error::Error>> {
        for plane in 0..=16u32 {
            for low in [0, 1, 0x7f, 0x80, 0x1234, 0xfffe, 0xffff] {
                let value = plane * 0x10000 + low;
                let scalar = char::from_u32(value).ok_or("invalid test scalar")?;
                let source = format!("\"\\U{value:08X}\"");
                assert_eq!(decode_string_literal(&source), Some(scalar.to_string()));
            }
        }
        for value in [0xd7ff, 0xe000, 0xffff, 0x10000, 0x10ffff] {
            let scalar = char::from_u32(value).ok_or("invalid test scalar")?;
            assert_eq!(
                decode_string_literal(&format!("\"\\U{value:08x}\"")),
                Some(scalar.to_string())
            );
        }
        Ok(())
    }

    #[test]
    fn backslash_parity_and_existing_escapes() {
        for count in 1..=8 {
            let source = format!("\"{}U0001F980\"", "\\".repeat(count));
            let suffix = if count % 2 == 0 { "U0001F980" } else { "🦀" };
            let expected = format!("{}{suffix}", "\\".repeat(count / 2));
            assert_eq!(decode_string_literal(&source), Some(expected));
        }
        for source in [
            r#""""#,
            r#""λ🦀""#,
            r#""\"\\\b\f\n\r\t""#,
            r#""\u0000\uFEFF\ud83e\udd80""#,
            r#""\\UFFFFFFFF""#,
            r#""\\U0000000λ""#,
            r#""\"\\U0001F980\"""#,
        ] {
            assert_eq!(
                decode_string_literal(source),
                serde_json::from_str::<String>(source).ok()
            );
        }
    }

    #[test]
    fn rejects_malformed_wide_and_json_context() {
        for digits in [
            "00110000",
            "FFFFFFFF",
            "0000D800",
            "0000DBFF",
            "0000DC00",
            "0000DFFF",
            "0000000g",
            "000000é",
            "００００００００",
        ] {
            let source = format!("\"\\U{digits}\"");
            assert_eq!(decode_string_literal(&source), None, "{source}");
        }
        for count in 0..8 {
            let digits = "0".repeat(count);
            for source in [format!("\"\\U{digits}"), format!("\"\\U{digits}\"")] {
                assert_eq!(decode_string_literal(&source), None, "{source}");
            }
        }
        for source in [
            "",
            "null",
            "42",
            "[]",
            "\"",
            "\"\\",
            "\"\n\"",
            r#""\U00000041"extra"#,
            r#""\U00000041"""#,
            r#""\U00000041" "x""#,
            r#""\U00000041"#,
            r#""\U00000041\q""#,
            r#""\uD800\U0000DC00""#,
            r#""\uD800\U0001F980""#,
            r#""\U00000041\uD800""#,
            r#""\U00000041\uDC00""#,
            r#""\U00000041\u12g4""#,
            "\"\\U00000041\0\"",
        ] {
            assert_eq!(decode_string_literal(source), None, "{source:?}");
        }
    }
}

#[cfg(test)]
mod string_state_tests {
    use super::*;

    #[test]
    fn logical_not_metadata_and_stages() -> Result<(), Box<dyn std::error::Error>> {
        let base = serde_json::json!({
            "formatVersion": 1, "integer": {"kind":"integer", "valueField":"value"},
            "group": {"open":"(", "close":")"},
            "operators": [{"token":"+", "kind":"add", "leftField":"left",
                "rightField":"right", "precedence":10, "associativity":"left"}]
        });
        for invalid in [
            serde_json::json!({"token":"-", "kind":"not", "operandField":"operand"}),
            serde_json::json!({"token":"!", "kind":"", "operandField":"operand"}),
            serde_json::json!({"token":"!", "kind":"not", "operandField":"kind"}),
            serde_json::json!({"token":"!", "kind":"not", "operandField":""}),
        ] {
            let mut value = base.clone();
            value["logicalNot"] = invalid;
            let grammar: Grammar = serde_json::from_value(value)?;
            assert!(matches!(grammar.validate(), Err(Error::Grammar { .. })));
        }
        let mut value = base;
        value["logicalNot"] =
            serde_json::json!({"token":"!", "kind":"not", "operandField":"operand"});
        let grammar: Grammar = serde_json::from_value(value)?;
        grammar.validate()?;
        let mut parser = Parser {
            source: "!λ",
            conjunction_engine: Engine::Compiled(generated_conjunction::execute),
            grammar: &grammar,
            offset: 0,
            nodes: 0,
            engine: Engine::Compiled(generated::execute),
            primary_engine: Engine::Compiled(generated_primary::execute),
            record_engine: Engine::Compiled(generated_record::execute),
        };
        let mut frame = Frame {
            record_state: None,
            parser: &mut parser,
            minimum: 0,
            depth: 0,
            left: None,
            right: None,
            operator: None,
            token_end: 0,
            consumed: false,
            binding: None,
            fuel: 4096,
            list_elements: Vec::new(),
            primary_state: Some(PrimaryState::Start),
            in_primary: true,
            index_state: None,
            selector_state: None,
            slice_upper: None,
            file: Default::default(),
        };
        assert!(matches!(frame.has_not(), Err(Error::ControlState { .. })));
        assert!(matches!(frame.scan_not(), Err(Error::ControlState { .. })));
        assert!(matches!(
            frame.advance_not(),
            Err(Error::ControlState { .. })
        ));
        assert!(matches!(
            frame.parse_not(101),
            Err(Error::ControlState { .. })
        ));
        assert!(matches!(frame.build_not(), Err(Error::ControlState { .. })));
        for end in [0, 2, 4] {
            frame.primary_state = Some(PrimaryState::NotScanned(Some(end)));
            assert!(matches!(
                frame.advance_not(),
                Err(Error::ControlState { .. })
            ));
            assert_eq!(frame.parser.offset, 0);
        }
        frame.primary_state = Some(PrimaryState::GroupScanned(None));
        frame.scan_not()?;
        assert!(frame.has_not()?);
        frame.advance_not()?;
        assert_eq!(frame.parser.offset, 1);
        assert!(matches!(frame.build_not(), Err(Error::ControlState { .. })));
        frame.left = Some(serde_json::json!({"kind":"boolean"}));
        frame.primary_state = Some(PrimaryState::NotParsed);
        frame.build_not()?;
        assert_eq!(
            frame.left,
            Some(serde_json::json!({"kind":"not", "operand":{"kind":"boolean"}}))
        );
        assert_eq!(frame.parser.nodes, 1);
        assert!(matches!(frame.build_not(), Err(Error::ControlState { .. })));
        Ok(())
    }

    #[test]
    fn checked_stages_and_spans() -> Result<(), Box<dyn std::error::Error>> {
        let grammar: Grammar = serde_json::from_str(
            r#"{
            "formatVersion":1,"integer":{"kind":"integer","valueField":"value"},
            "text":{"kind":"string","valueField":"value"},
            "group":{"open":"(","close":")"},"operators":[]
        }"#,
        )?;
        let mut parser = Parser {
            source: "\"λ\"",
            conjunction_engine: Engine::Compiled(generated_conjunction::execute),
            grammar: &grammar,
            offset: 0,
            nodes: 0,
            engine: Engine::Compiled(generated::execute),
            primary_engine: Engine::Compiled(generated_primary::execute),
            record_engine: Engine::Compiled(generated_record::execute),
        };
        let mut frame = Frame {
            record_state: None,
            parser: &mut parser,
            minimum: 0,
            depth: 0,
            left: None,
            right: None,
            operator: None,
            token_end: 0,
            consumed: false,
            binding: None,
            fuel: 4096,
            list_elements: Vec::new(),
            primary_state: Some(PrimaryState::Start),
            in_primary: true,
            index_state: None,
            selector_state: None,
            slice_upper: None,
            file: Default::default(),
        };
        assert!(matches!(
            frame.has_string(),
            Err(Error::ControlState { .. })
        ));
        assert!(matches!(
            frame.scan_string(),
            Err(Error::ControlState { .. })
        ));
        assert!(matches!(
            frame.parse_string(),
            Err(Error::ControlState { .. })
        ));
        for end in [0, 2, 5] {
            frame.primary_state = Some(PrimaryState::StringScanned(Some(end)));
            assert!(matches!(
                frame.parse_string(),
                Err(Error::ControlState { .. })
            ));
            assert_eq!(frame.parser.offset, 0);
            assert_eq!(frame.parser.nodes, 0);
        }
        frame.primary_state = Some(PrimaryState::StringScanned(Some(3)));
        assert!(matches!(
            frame.parse_string(),
            Err(Error::Source { offset: 0, .. })
        ));
        assert_eq!(frame.parser.offset, 0);
        assert_eq!(frame.parser.nodes, 0);
        frame.primary_state = Some(PrimaryState::StringScanned(Some(4)));
        assert!(frame.has_string()?);
        frame.parse_string()?;
        assert!(matches!(frame.primary_state, Some(PrimaryState::Done)));
        assert_eq!(frame.parser.nodes, 1);
        assert_eq!(frame.parser.offset, 4);
        assert!(matches!(
            frame.parse_string(),
            Err(Error::ControlState { .. })
        ));
        assert!(matches!(
            frame.lookup_operator(),
            Err(Error::ControlState { .. })
        ));
        Ok(())
    }
}
