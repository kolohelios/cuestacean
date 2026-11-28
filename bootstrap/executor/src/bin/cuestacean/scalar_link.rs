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
                    let (nodes, has_int, has_bound) = scalar(&tree).ok_or_else(|| {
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
        if tree["kind"] == "importedDefinition" {
            let alias = tree["alias"].as_str().ok_or("missing definition alias")?;
            let name = tree["name"].as_str().ok_or("missing definition name")?;
            let (binding, used) = bindings
                .iter()
                .zip(used.iter_mut())
                .find(|(b, _)| b.alias == alias)
                .ok_or_else(|| format!("unknown import alias {alias}"))?;
            let Target::Local(id) = binding.target else {
                return Err("builtin imports do not provide scalar definitions".into());
            };
            let definition = self
                .providers
                .get(id)
                .and_then(|p| p.get(name))
                .ok_or_else(|| format!("undefined definition {alias}.{name}"))?;
            *nodes += definition.nodes - 1; // Replace the charged reference atom.
            if *nodes > 64 {
                return Err(
                    "package exceeds 64 expression nodes after definition expansion".into(),
                );
            }
            self.remaining = self
                .remaining
                .checked_sub(definition.bytes)
                .ok_or("package definition expansion exceeds 1 MiB")?;
            *used = true;
            *tree = definition.tree.clone();
            return Ok(());
        }
        match tree {
            Value::Object(object) => {
                for child in object.values_mut() {
                    self.link(child, bindings, used, nodes)?;
                }
            }
            Value::Array(children) => {
                for child in children {
                    self.link(child, bindings, used, nodes)?;
                }
            }
            _ => {}
        }
        Ok(())
    }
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
