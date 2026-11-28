//! Concrete, import-free packages. Keep declaration origins until assembly;
//! use the existing parser and evaluator rather than evaluating JSON per file.
use std::collections::BTreeMap;
use std::path::Path;

use bootstrap_executor::{ast, generated, package_graph, parser};
use serde_json::Value;

const GRAMMAR: &str = include_str!(concat!(env!("CUESTACEAN_BOOTSTRAP_JSON"), "/grammar.json"));

pub(super) fn value(target: &Path) -> Result<Value, String> {
    let cwd = std::env::current_dir()
        .map_err(|error| format!("cannot find working directory: {error}"))?;
    let graph = package_graph::resolve(&cwd, target).map_err(|error| error.to_string())?;
    let package = graph.packages.first().ok_or("missing package entry")?;
    if package.imports.iter().any(|bindings| !bindings.is_empty()) {
        return Err("package evaluation does not support imports yet".into());
    }
    // Charge the assembled record root once and the parser's child charges
    // across siblings, including each conjunction we insert.
    let mut nodes = 1;
    let mut declarations = 0;
    let mut fields: BTreeMap<String, (bool, Value)> = BTreeMap::new();
    for file in &package.prepared.files {
        let body = &file.source.text[file.header.body_offset..];
        if body.is_empty() {
            continue;
        }
        let (tree, file_nodes) =
            parser::parse_counted_fields_file(body, GRAMMAR).map_err(|error| {
                format!(
                    "{} (body at byte {}): {error}",
                    file.source.path.display(),
                    file.header.body_offset
                )
            })?;
        let entries = tree["entry"]["fields"]
            .as_array()
            .ok_or("missing parsed package fields")?;
        if declarations + entries.len() > 63 {
            return Err("package exceeds 63 field declarations".into());
        }
        declarations += entries.len();
        nodes += file_nodes
            .checked_sub(1)
            .ok_or("missing file root charge")?;
        if nodes > 64 {
            return Err("package exceeds 64 expression nodes".into());
        }
        for field in entries {
            let name = field["name"]
                .as_str()
                .ok_or("missing parsed package field name")?;
            let value = &field["value"];
            match fields.get_mut(name) {
                None => {
                    fields.insert(name.to_owned(), (literal(value), value.clone()));
                }
                Some((all_literals, prior)) => {
                    if !*all_literals || !literal(value) {
                        return Err(format!(
                            "{}: repeated package field {name} requires scalar literals",
                            file.source.path.display()
                        ));
                    }
                    nodes += 1;
                    if nodes > 64 {
                        return Err("package exceeds 64 expression nodes".into());
                    }
                    *prior = ast::binary(
                        "unify".into(),
                        "left".into(),
                        "right".into(),
                        std::mem::take(prior),
                        value.clone(),
                    );
                }
            }
        }
    }
    let fields = fields
        .into_iter()
        .map(|(name, (_, value))| ast::record_field(name, value))
        .collect();
    let program = ast::program(ast::unary(
        "recordExpression".into(),
        "fields".into(),
        Value::Array(fields),
    ));
    let wire = serde_json::to_string(&program)
        .map_err(|error| format!("cannot serialize package program: {error}"))?;
    generated::execute_json(&wire).map_err(|error| format!("package evaluation: {error}"))
}

fn literal(value: &Value) -> bool {
    matches!(
        value["kind"].as_str(),
        Some("integer" | "string" | "true" | "false" | "null")
    )
}
