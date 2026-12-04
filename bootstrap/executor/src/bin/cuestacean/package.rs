//! Bounded package assembly and scalar definition linking before evaluation.
use std::collections::BTreeMap;
use std::path::Path;

use bootstrap_executor::{ast, generated, package_graph, parser};
use serde_json::Value;

#[path = "package_scope.rs"]
mod package_scope;
#[path = "scalar_link.rs"]
mod scalar_link;
use scalar_link::Linker;

const GRAMMAR: &str = include_str!(concat!(env!("CUESTACEAN_BOOTSTRAP_JSON"), "/grammar.json"));
const PACKAGE_GRAMMAR: &str = include_str!(concat!(
    env!("CUESTACEAN_BOOTSTRAP_JSON"),
    "/vet-grammar.json"
));

pub(super) fn value(target: &Path) -> Result<Value, String> {
    let cwd = std::env::current_dir()
        .map_err(|error| format!("cannot find working directory: {error}"))?;
    let graph = package_graph::resolve(&cwd, target).map_err(|error| error.to_string())?;
    let package = graph.packages.first().ok_or("missing package entry")?;
    let imported = package.imports.iter().any(|bindings| !bindings.is_empty());
    // Charge the assembled record root once and the parser's child charges
    // across siblings, including each conjunction we insert.
    let mut nodes = 1;
    let mut declarations = 0;
    let mut fields: BTreeMap<String, (bool, Value)> = BTreeMap::new();
    let mut staged = Vec::new();
    let mut package_names = package_scope::PackageNames::new();
    for (file, bindings) in package.prepared.files.iter().zip(&package.imports) {
        let body = &file.source.text[file.header.body_offset..];
        if body.is_empty() && bindings.is_empty() {
            continue;
        }
        if body.is_empty() {
            return Err(format!(
                "{}: unused import {}",
                file.source.path.display(),
                bindings[0].alias
            ));
        }
        let parsed = if imported {
            scalar_link::parse_fields(body, bindings)
        } else {
            parser::parse_package_entry_file(body, GRAMMAR, false)
        };
        let (mut tree, file_nodes) = parsed.map_err(|error| {
            format!(
                "{} (body at byte {}): {error}",
                file.source.path.display(),
                file.header.body_offset
            )
        })?;
        let ordinary = tree["entry"]["kind"] == "recordExpression";
        let entries = tree["entry"]["fields"]
            .as_array_mut()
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
        // Only declarations bind names across files. Root embeddings can
        // contribute fields to the result without introducing package names.
        if ordinary {
            package_scope::collect_file_names(entries, &mut package_names);
        }
        staged.push((file, bindings, std::mem::take(entries)));
    }
    for (file, bindings, entries) in &mut staged {
        package_scope::check_file(entries, &package_names, bindings)
            .map_err(|error| format!("{}: {error}", file.source.path.display()))?;
    }
    let mut linker = Linker::new(&graph)?;
    let mut fragments = BTreeMap::new();
    for (_, _, entries) in &mut staged {
        for field in entries.iter_mut() {
            if field["value"]["kind"] == "packageSiblingField" {
                let name = field["name"]
                    .as_str()
                    .ok_or("missing fragment field name")?
                    .to_owned();
                let fragment = std::mem::take(&mut field["value"]["field"]);
                scalar_link::admit_record_candidate(&fragment["value"])?;
                if fragments.insert(name.clone(), fragment).is_some() {
                    return Err(format!(
                        "multiple sibling fragments for package field {name}"
                    ));
                }
            }
        }
    }
    let mut source_nodes = nodes;
    for (file, bindings, entries) in &mut staged {
        let mut used = vec![false; bindings.len()];
        for field in entries {
            if field["value"]["kind"] == "packageSiblingField" {
                continue;
            }
            let name = field["name"]
                .as_str()
                .ok_or("missing parsed package field name")?;
            if name.starts_with('#') {
                return Err(format!(
                    "{}: definitions are only supported in providers",
                    file.source.path.display()
                ));
            }
            let name = name.to_owned();
            let value = &mut field["value"];
            if let Some(fragment) = fragments.remove(&name) {
                merge_sibling_fragment(value, fragment).map_err(|error| {
                    format!("{}: field {name}: {error}", file.source.path.display())
                })?;
            }
            let is_literal = literal(value);
            linker
                .link(value, bindings, &mut used, &mut nodes)
                .map_err(|error| {
                    format!("{}: field {name}: {error}", file.source.path.display())
                })?;
            match fields.get_mut(&name) {
                None => {
                    fields.insert(name, (is_literal, std::mem::take(value)));
                }
                Some((all_literals, prior)) => {
                    if !*all_literals || !is_literal {
                        return Err(format!(
                            "{}: repeated package field {name} requires scalar literals",
                            file.source.path.display()
                        ));
                    }
                    source_nodes += 1;
                    if source_nodes > 64 {
                        return Err("package exceeds 64 expression nodes".into());
                    }
                    scalar_link::charge_entry_nodes(
                        &mut nodes,
                        1,
                        "package exceeds 192 expression nodes after sibling assembly",
                    )?;
                    *prior = ast::binary(
                        "unify".into(),
                        "left".into(),
                        "right".into(),
                        std::mem::take(prior),
                        std::mem::take(value),
                    );
                }
            }
        }
        if let Some((binding, _)) = bindings.iter().zip(used).find(|(_, used)| !used) {
            return Err(format!(
                "{}: unused import {}",
                file.source.path.display(),
                binding.alias
            ));
        }
    }
    if let Some(name) = fragments.keys().next() {
        return Err(format!(
            "sibling fragment requires an imported record meet: {name}"
        ));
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

fn merge_sibling_fragment(value: &mut Value, fragment: Value) -> Result<(), String> {
    if value["kind"] == "unify" {
        for (reference, candidate) in [("left", "right"), ("right", "left")] {
            if value[reference]["kind"] == "importedDefinition"
                && value[candidate]["kind"] == "packageRecord"
            {
                let fields = value[candidate]["fields"]
                    .as_array_mut()
                    .ok_or("missing candidate fields")?;
                if fields.iter().any(|field| field["name"] == fragment["name"]) {
                    return Err("sibling fragment overlaps an existing candidate field".into());
                }
                fields.push(fragment);
                return Ok(());
            }
        }
    }
    Err("sibling fragment requires an imported record meet".into())
}

fn literal(value: &Value) -> bool {
    matches!(
        value["kind"].as_str(),
        Some("integer" | "string" | "true" | "false" | "null")
    )
}
