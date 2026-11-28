use std::collections::BTreeMap;

use bootstrap_executor::{
    package_graph::{Binding, Graph, Target},
    parser,
};
use serde_json::Value;

use super::{GRAMMAR, literal};

struct Definition {
    tree: Value,
    nodes: usize,
    bytes: usize,
}

pub(super) struct Linker {
    providers: Vec<BTreeMap<String, Definition>>,
    remaining: usize,
}

impl Linker {
    pub(super) fn new(graph: &Graph) -> Result<Self, String> {
        if graph
            .packages
            .iter()
            .flat_map(|package| package.imports.iter().flatten())
            .any(|binding| binding.target == Target::List)
        {
            return Err("package evaluation does not support imports of list yet".into());
        }
        let mut providers = vec![BTreeMap::new()];
        for package in graph.packages.iter().skip(1) {
            if package.imports.iter().any(|row| !row.is_empty()) {
                return Err("scalar definition providers must not import packages".into());
            }
            let mut definitions = BTreeMap::new();
            let mut nodes = 1;
            for file in &package.prepared.files {
                let location = file.source.path.display();
                let body = &file.source.text[file.header.body_offset..];
                if body.is_empty() {
                    continue;
                }
                let (mut tree, charge) =
                    parser::parse_package_fields_file(body, GRAMMAR).map_err(|error| {
                        format!(
                            "{location} (provider body at byte {}): {error}",
                            file.header.body_offset
                        )
                    })?;
                nodes += charge
                    .checked_sub(1)
                    .ok_or("missing provider root charge")?;
                if nodes > 64 {
                    return Err(format!("{location}: provider exceeds 64 expression nodes"));
                }
                let entries = tree["entry"]["fields"]
                    .as_array_mut()
                    .ok_or("missing provider fields")?;
                for entry in entries {
                    let name = entry["name"]
                        .as_str()
                        .ok_or("missing provider field name")?
                        .to_owned();
                    if !name.starts_with('#') {
                        return Err(format!(
                            "{location}: provider requires definition-only fields"
                        ));
                    }
                    let tree = std::mem::take(&mut entry["value"]);
                    let facts = if alternatives(&tree).is_some() {
                        Some((3, false, false))
                    } else {
                        scalar(&tree)
                    };
                    let (nodes, has_int, has_bound) = facts.ok_or_else(|| {
                        format!("{location}: unsupported scalar definition {name}")
                    })?;
                    if has_bound && !has_int {
                        return Err(format!(
                            "{location}: bounds in definition {name} require an explicit int"
                        ));
                    }
                    let bytes = serde_json::to_vec(&tree)
                        .map_err(|error| error.to_string())?
                        .len();
                    if definitions
                        .insert(name.clone(), Definition { tree, nodes, bytes })
                        .is_some()
                    {
                        return Err(format!("{location}: duplicate definition {name}"));
                    }
                }
            }
            providers.push(definitions);
        }
        Ok(Self {
            providers,
            remaining: 1024 * 1024,
        })
    }

    pub(super) fn link(
        &mut self,
        tree: &mut Value,
        bindings: &[Binding],
        used: &mut [bool],
        nodes: &mut usize,
    ) -> Result<(), String> {
        self.link_expression(tree, bindings, used, nodes, true)
    }

    fn link_expression(
        &mut self,
        tree: &mut Value,
        bindings: &[Binding],
        used: &mut [bool],
        nodes: &mut usize,
        field_root: bool,
    ) -> Result<(), String> {
        if field_root {
            let mut selection = None;
            if let Some(parts) = preferred_parts(tree) {
                selection = Some((parts, None));
            } else if tree["kind"] == "unify" {
                for (choice, candidate) in [("left", "right"), ("right", "left")] {
                    if tree[candidate]["kind"] == "string"
                        && let Some(parts) = preferred_parts(&tree[choice])
                    {
                        selection = Some((parts, tree[candidate]["value"].as_str()));
                        break;
                    }
                }
            }
            if let Some(((marked, reference), candidate)) = selection {
                let (definition, binding) = lookup(&self.providers, reference, bindings)?;
                let (a, b) = alternatives(&definition.tree)
                    .ok_or("preferred string requires an imported two-string definition")?;
                charge(&mut self.remaining, nodes, definition)?;
                if marked != a && marked != b {
                    return Err("preferred string must belong to the imported alternatives".into());
                }
                let value = candidate.unwrap_or(marked);
                if value != a && value != b {
                    return Err("conflicting string alternatives".into());
                }
                used[binding] = true;
                *tree =
                    bootstrap_executor::ast::text("string".into(), "value".into(), value.into());
                return Ok(());
            }
        }
        if tree["kind"] == "packagePreferredString" {
            return Err("unsupported preferred string context".into());
        }
        if tree["kind"] == "packageDisjunction" {
            return Err("string alternatives are only supported in providers".into());
        }
        if tree["kind"] == "unify" {
            for (reference, candidate) in [("left", "right"), ("right", "left")] {
                if tree[reference]["kind"] == "importedDefinition"
                    && tree[candidate]["kind"] == "string"
                {
                    let (definition, binding) =
                        lookup(&self.providers, &tree[reference], bindings)?;
                    if let Some((a, b)) = alternatives(&definition.tree) {
                        charge(&mut self.remaining, nodes, definition)?;
                        let text = tree[candidate]["value"]
                            .as_str()
                            .ok_or("missing string value")?;
                        if text != a && text != b {
                            return Err("conflicting string alternatives".into());
                        }
                        used[binding] = true;
                        *tree = std::mem::take(&mut tree[candidate]);
                        return Ok(());
                    }
                }
            }
        }
        if tree["kind"] == "importedDefinition" {
            let (definition, binding) = lookup(&self.providers, tree, bindings)?;
            charge(&mut self.remaining, nodes, definition)?;
            if alternatives(&definition.tree).is_some() {
                return Err(if field_root {
                    "incomplete string alternatives"
                } else {
                    "unsupported string alternatives: require a direct meet with a string literal"
                }
                .into());
            }
            used[binding] = true;
            *tree = definition.tree.clone();
            return Ok(());
        }
        match tree {
            Value::Object(object) => {
                for child in object.values_mut() {
                    self.link_expression(child, bindings, used, nodes, false)?;
                }
            }
            Value::Array(children) => {
                for child in children {
                    self.link_expression(child, bindings, used, nodes, false)?;
                }
            }
            _ => {}
        }
        Ok(())
    }
}

fn preferred_parts(tree: &Value) -> Option<(&str, &Value)> {
    if tree["kind"] != "packageDisjunction" {
        return None;
    }
    for (marked, reference) in [("left", "right"), ("right", "left")] {
        if tree[marked]["kind"] == "packagePreferredString"
            && tree[reference]["kind"] == "importedDefinition"
        {
            return Some((tree[marked]["value"].as_str()?, &tree[reference]));
        }
    }
    None
}

fn alternatives(tree: &Value) -> Option<(&str, &str)> {
    if tree["kind"] != "packageDisjunction"
        || tree["left"]["kind"] != "string"
        || tree["right"]["kind"] != "string"
    {
        return None;
    }
    let a = tree["left"]["value"].as_str()?;
    let b = tree["right"]["value"].as_str()?;
    (a != b).then_some((a, b))
}

fn lookup<'a>(
    providers: &'a [BTreeMap<String, Definition>],
    tree: &Value,
    bindings: &[Binding],
) -> Result<(&'a Definition, usize), String> {
    let alias = tree["alias"].as_str().ok_or("missing definition alias")?;
    let name = tree["name"].as_str().ok_or("missing definition name")?;
    let (index, binding) = bindings
        .iter()
        .enumerate()
        .find(|(_, b)| b.alias == alias)
        .ok_or_else(|| format!("unknown import alias {alias}"))?;
    let Target::Local(id) = binding.target else {
        return Err("builtin imports do not provide scalar definitions".into());
    };
    let definition = providers
        .get(id)
        .and_then(|p| p.get(name))
        .ok_or_else(|| format!("undefined definition {alias}.{name}"))?;
    Ok((definition, index))
}

fn charge(remaining: &mut usize, nodes: &mut usize, definition: &Definition) -> Result<(), String> {
    *nodes += definition.nodes - 1; // Replace the charged reference atom.
    if *nodes > 64 {
        return Err("package exceeds 64 expression nodes after definition expansion".into());
    }
    *remaining = remaining
        .checked_sub(definition.bytes)
        .ok_or("package definition expansion exceeds 1 MiB")?;
    Ok(())
}

// Count admitted expression nodes and record the two integer-bound facts.
fn scalar(tree: &Value) -> Option<(usize, bool, bool)> {
    let kind = tree["kind"].as_str()?;
    match kind {
        "intType" => Some((1, true, false)),
        "boolType" | "stringType" => Some((1, false, false)),
        "lowerBound" | "upperBound" | "lowerExclusiveBound" | "upperExclusiveBound" => {
            let threshold = tree["value"].as_i64()?;
            if (kind == "lowerExclusiveBound" && threshold == i64::MAX)
                || (kind == "upperExclusiveBound" && threshold == i64::MIN)
            {
                return None;
            }
            Some((1, false, true))
        }
        "unify" => {
            let (left, left_int, left_bound) = scalar(&tree["left"])?;
            let (right, right_int, right_bound) = scalar(&tree["right"])?;
            Some((
                1 + left + right,
                left_int || right_int,
                left_bound || right_bound,
            ))
        }
        _ if literal(tree) => Some((1, false, false)),
        _ => None,
    }
}
