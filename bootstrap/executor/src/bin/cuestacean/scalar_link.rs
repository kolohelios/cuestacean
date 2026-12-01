use std::collections::{BTreeMap, BTreeSet};

use bootstrap_executor::{
    ast,
    package_graph::{Binding, Graph, Target},
    parser,
};
use serde_json::Value;

use super::{PACKAGE_GRAMMAR, literal};

// Linked providers can hold bounded copies in addition to source nodes.
// Neither this allowance nor the staging byte limit extends entry execution.
const LINKED_PROVIDER_NODE_LIMIT: usize = 192;
// Entry source and declaration limits stay in package assembly. This separate
// ledger includes every charged source node, copy, meet and projection visit.
const LINKED_ENTRY_NODE_LIMIT: usize = 192;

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
        let mut providers: Vec<_> = (0..graph.packages.len()).map(|_| BTreeMap::new()).collect();
        let mut staging_bytes = 1024 * 1024;
        let mut order = Vec::new();
        provider_order(graph, 0, &mut BTreeSet::new(), &mut order);
        for id in order.into_iter().filter(|id| *id != 0) {
            let package = &graph.packages[id];
            let mut raw = BTreeMap::new();
            let mut nodes = 1;
            let mut source_nodes = 1;
            for (file, bindings) in package.prepared.files.iter().zip(&package.imports) {
                let mut used = vec![false; bindings.len()];
                let location = file.source.path.display();
                let body = &file.source.text[file.header.body_offset..];
                if body.is_empty() && bindings.is_empty() {
                    continue;
                }
                let (mut tree, charge) =
                    parse_fields_profile(body, bindings, true).map_err(|error| {
                        format!(
                            "{location} (provider body at byte {}): {error}",
                            file.header.body_offset
                        )
                    })?;
                let charge = charge
                    .checked_sub(1)
                    .ok_or("missing provider root charge")?;
                source_nodes += charge;
                if source_nodes > parser::PROVIDER_NODE_LIMIT {
                    return Err(format!("{location}: provider exceeds 128 expression nodes"));
                }
                nodes += charge;
                if nodes > LINKED_PROVIDER_NODE_LIMIT {
                    return Err(format!(
                        "{location}: provider exceeds 192 linked expression nodes"
                    ));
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
                    let mut tree = std::mem::take(&mut entry["value"]);
                    if tree["kind"] == "packageListSum" {
                        literal_list_sum(&mut tree, bindings, &mut used)
                            .map_err(|error| format!("{location}: definition {name}: {error}"))?;
                    } else if record(&tree) {
                        link_provider_fields(
                            &mut tree,
                            &providers,
                            bindings,
                            &mut used,
                            &mut nodes,
                            &mut staging_bytes,
                            &BTreeSet::new(),
                        )
                        .map_err(|error| format!("{location}: definition {name}: {error}"))?;
                    }
                    if raw
                        .insert(name.clone(), (tree, location.to_string()))
                        .is_some()
                    {
                        return Err(format!("{location}: duplicate definition {name}"));
                    }
                }
                if let Some((binding, _)) = bindings.iter().zip(&used).find(|(_, used)| !**used) {
                    return Err(format!("{location}: unused import {}", binding.alias));
                }
            }
            let mut definitions = BTreeMap::new();
            for (name, (tree, location)) in &raw {
                let mut tree = tree.clone();
                nodes += merge_computed_bounds(&mut tree);
                if nodes > LINKED_PROVIDER_NODE_LIMIT {
                    return Err(format!(
                        "{location}: provider exceeds 192 expression nodes after computed bound merge"
                    ));
                }
                let mut scope = BoundScope::collect(&mut tree)
                    .map_err(|error| format!("{location}: definition {name}: {error}"))?;
                expand_named_tails(
                    &mut tree,
                    &raw,
                    &mut nodes,
                    &mut staging_bytes,
                    &mut scope,
                    0,
                )
                .map_err(|error| format!("{location}: definition {name}: {error}"))?;
                if let Some(binding) = &scope.binding
                    && !binding.used
                {
                    return Err(format!("{location}: unused let binding {}", binding.name));
                }
                let facts = if record(&tree) {
                    let count = record_definition(&tree).ok_or_else(|| {
                        format!("{location}: unsupported record definition {name}")
                    })?;
                    Some((count, false, false))
                } else if alternatives(&tree).is_some() {
                    Some((3, false, false))
                } else {
                    scalar(&tree)
                };
                let (nodes, has_int, has_bound) = facts
                    .ok_or_else(|| format!("{location}: unsupported scalar definition {name}"))?;
                if has_bound && !has_int {
                    return Err(format!(
                        "{location}: bounds in definition {name} require an explicit int"
                    ));
                }
                let bytes = serde_json::to_vec(&tree)
                    .map_err(|error| error.to_string())?
                    .len();
                definitions.insert(name.clone(), Definition { tree, nodes, bytes });
            }
            providers[id] = definitions;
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
        if tree["kind"] == "packageListSum" {
            return literal_list_sum(tree, bindings, used);
        }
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
        if field_root && tree["kind"] == "unify" {
            for (reference, candidate) in [("left", "right"), ("right", "left")] {
                if tree[reference]["kind"] == "importedDefinition" && record(&tree[candidate]) {
                    let (definition, binding) =
                        lookup(&self.providers, &tree[reference], bindings)?;
                    if record(&definition.tree) {
                        charge(&mut self.remaining, nodes, definition)?;
                        *tree = meet_record(
                            &definition.tree,
                            &tree[candidate],
                            reference == "left",
                            nodes,
                            &mut self.remaining,
                        )?;
                        used[binding] = true;
                        return Ok(());
                    }
                }
            }
        }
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
        if tree["kind"] == "localDefinition" {
            return Err("local definition references require a provider list tail".into());
        }
        if tree["kind"] == "packageRecord" {
            return Err("open record requires a direct imported record meet".into());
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
            if record(&definition.tree) {
                return Err("record definition requires a direct closed record meet or an open record literal".into());
            }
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

pub(super) fn charge_entry_nodes(
    nodes: &mut usize,
    count: usize,
    error: &str,
) -> Result<(), String> {
    *nodes += count;
    if *nodes > LINKED_ENTRY_NODE_LIMIT {
        return Err(error.into());
    }
    Ok(())
}

fn charge(remaining: &mut usize, nodes: &mut usize, definition: &Definition) -> Result<(), String> {
    // Replace the charged reference atom.
    charge_entry_nodes(
        nodes,
        definition.nodes - 1,
        "package exceeds 192 expression nodes after definition expansion",
    )?;
    *remaining = remaining
        .checked_sub(definition.bytes)
        .ok_or("package definition expansion exceeds 1 MiB")?;
    Ok(())
}

// The resolver has already rejected cycles. Discovery IDs are not a
// topological order when separate providers share a dependency.
fn provider_order(graph: &Graph, id: usize, seen: &mut BTreeSet<usize>, order: &mut Vec<usize>) {
    if seen.insert(id) {
        for binding in graph.packages[id].imports.iter().flatten() {
            if let Target::Local(target) = binding.target {
                provider_order(graph, target, seen, order);
            }
        }
        order.push(id);
    }
}

pub(super) fn parse_fields(
    body: &str,
    bindings: &[Binding],
) -> Result<(Value, usize), parser::Error> {
    parse_fields_profile(body, bindings, false)
}

fn parse_fields_profile(
    body: &str,
    bindings: &[Binding],
    provider: bool,
) -> Result<(Value, usize), parser::Error> {
    let aliases: Vec<_> = bindings
        .iter()
        .filter(|binding| binding.target == Target::List)
        .map(|binding| binding.alias.as_str())
        .collect();
    if provider {
        parser::parse_provider_fields(body, PACKAGE_GRAMMAR, &aliases, false)
    } else {
        parser::parse_package_fields_with_list(body, PACKAGE_GRAMMAR, &aliases, false)
    }
}

fn literal_list_sum(
    tree: &mut Value,
    bindings: &[Binding],
    used: &mut [bool],
) -> Result<(), String> {
    let alias = tree["alias"].as_str().ok_or("missing list alias")?;
    let binding = bindings
        .iter()
        .position(|binding| binding.alias == alias && binding.target == Target::List)
        .ok_or("Sum requires a file-local list import")?;
    let operand = &tree["operand"];
    let elements = elements(operand)
        .filter(|_| list(operand) && operand.as_object().is_some_and(|fields| fields.len() == 2))
        .ok_or("list.Sum requires a fixed list of integer literals")?;
    // The package parser has already charged every element. Accumulate in
    // i128 so a representable result can cross i64 bounds en route.
    let mut sum = 0_i128;
    for element in elements {
        let n = element["value"]
            .as_i64()
            .filter(|_| element["kind"] == "integer")
            .ok_or("list.Sum requires a fixed list of integer literals")?;
        sum += i128::from(n);
    }
    let sum = i64::try_from(sum).map_err(|_| "list.Sum result exceeds signed 64 bits")?;
    *tree = ast::integer("integer".into(), "value".into(), sum);
    used[binding] = true;
    Ok(())
}

fn link_sum_terms(
    value: &mut Value,
    bindings: &[Binding],
    used: &mut [bool],
    shadowed: &BTreeSet<String>,
    depth: usize,
    standalone: bool,
) -> Result<(), String> {
    if value["kind"] == "add" && depth > 0 {
        for side in ["left", "right"] {
            link_sum_terms(&mut value[side], bindings, used, shadowed, depth - 1, false)?;
        }
    } else if value["kind"] == "packageListSum" {
        let alias = value["alias"].as_str().ok_or("missing list alias")?;
        if shadowed.contains(alias) {
            return Err("provider record field shadows import alias".into());
        }
        if value["operand"]["kind"] == "packageProjection" {
            let index = bindings
                .iter()
                .position(|binding| binding.alias == alias && binding.target == Target::List)
                .ok_or("Sum requires a file-local list import")?;
            *value = std::mem::take(&mut value["operand"]);
            value["kind"] = "linkedProjectionSum".into();
            used[index] = true;
        } else if standalone {
            literal_list_sum(value, bindings, used)?;
        }
    }
    Ok(())
}

fn link_provider_fields(
    tree: &mut Value,
    providers: &[BTreeMap<String, Definition>],
    bindings: &[Binding],
    used: &mut [bool],
    nodes: &mut usize,
    remaining: &mut usize,
    enclosing: &BTreeSet<String>,
) -> Result<(), String> {
    let mut shadowed = enclosing.clone();
    let fields = tree["fields"]
        .as_array_mut()
        .ok_or("missing record fields")?;
    for binding in bindings {
        if fields
            .iter()
            .any(|field| field["name"] == binding.alias.as_str())
        {
            shadowed.insert(binding.alias.clone());
        }
    }
    for field in fields {
        let value = &mut field["value"];
        if record(value) {
            link_provider_fields(
                value, providers, bindings, used, nodes, remaining, &shadowed,
            )?;
        } else if matches!(value["kind"].as_str(), Some("add" | "packageListSum")) {
            link_sum_terms(value, bindings, used, &shadowed, 2, true)?;
        } else if let Some((reference, marked)) = preferred_parts(value)
            .map(|(marked, reference)| (reference, Some(marked)))
            .or_else(|| (value["kind"] == "importedDefinition").then_some((&*value, None)))
        {
            if reference["alias"]
                .as_str()
                .is_some_and(|alias| shadowed.contains(alias))
            {
                return Err("provider record field shadows import alias".into());
            }
            let (target, index) = lookup(providers, reference, bindings)?;
            if marked.is_none() && integer_bound_chain(&target.tree) != Some(true) {
                return Err("provider record fields can import only integer constraints".into());
            }
            *nodes += target.nodes - 1;
            if *nodes > LINKED_PROVIDER_NODE_LIMIT {
                return Err(
                    "provider exceeds 192 expression nodes after imported field expansion".into(),
                );
            }
            *remaining = remaining
                .checked_sub(target.bytes)
                .ok_or("provider staging exceeds 1 MiB")?;
            *value = if let Some(marked) = marked {
                let (a, b) = alternatives(&target.tree)
                    .ok_or("preferred string requires an imported two-string definition")?;
                let other = if marked == a {
                    b
                } else if marked == b {
                    a
                } else {
                    return Err("preferred string must belong to the imported alternatives".into());
                };
                bootstrap_executor::ast::binary(
                    "linkedPreferredString".into(),
                    "preferred".into(),
                    "other".into(),
                    marked.into(),
                    other.into(),
                )
            } else {
                target.tree.clone()
            };
            used[index] = true;
        }
    }
    Ok(())
}

// Merge only a computed addition and a sibling upper bound in the same
// outer definition. Other repeated declarations still fail record admission.
fn merge_computed_bounds(tree: &mut Value) -> usize {
    if tree["kind"] != "packageRecord" {
        return 0;
    }
    let Some(fields) = tree["fields"].as_array_mut() else {
        return 0;
    };
    let mut prior = BTreeMap::new();
    let mut removed = BTreeSet::new();
    for index in 0..fields.len() {
        let Some(name) = fields[index]["name"].as_str().map(str::to_owned) else {
            continue;
        };
        let Some(first) = prior.insert(name, index) else {
            continue;
        };
        let current = &fields[index]["value"];
        let earlier = &fields[first]["value"];
        let upper = |value: &Value| {
            value["kind"] == "packageFieldBound" && value["operator"] == "upperBound"
        };
        let bound_first = upper(earlier) && current["kind"] == "add";
        if !(bound_first || earlier["kind"] == "add" && upper(current)) {
            continue;
        }
        let earlier = std::mem::take(&mut fields[first]["value"]);
        let current = std::mem::take(&mut fields[index]["value"]);
        let (bound, expression) = if bound_first {
            (earlier, current)
        } else {
            (current, earlier)
        };
        fields[first]["value"] = serde_json::json!({
            "kind": "linkedComputedBound", "expression": expression,
            "bound": bound, "boundFirst": bound_first,
        });
        removed.insert(index);
    }
    let mut index = 0;
    fields.retain(|_| {
        let keep = !removed.contains(&index);
        index += 1;
        keep
    });
    removed.len()
}

fn record(tree: &Value) -> bool {
    matches!(
        tree["kind"].as_str(),
        Some("recordExpression" | "packageRecord")
    )
}

// A provider definition is implicitly closed. Only a closed candidate
// restricts the schema's label set in turn. Scalar evaluation stays generated.
fn record_fields(tree: &Value) -> Option<BTreeMap<&str, &Value>> {
    let mut fields = BTreeMap::new();
    for entry in tree["fields"].as_array()? {
        let name = entry["name"].as_str()?;
        let mut bytes = name.bytes();
        if name.len() > 64
            || !bytes.next().is_some_and(|byte| byte.is_ascii_alphabetic())
            || !bytes.all(|byte| byte.is_ascii_alphanumeric() || byte == b'_')
            || fields.insert(name, entry.get("value")?).is_some()
        {
            return None;
        }
    }
    Some(fields)
}

fn list(tree: &Value) -> bool {
    tree["kind"] == "listExpression"
}

fn elements(tree: &Value) -> Option<&[Value]> {
    tree["elements"].as_array().map(Vec::as_slice)
}

// Expand a direct reference or one reference/bound meet in a provider list
// tail. The target must be an inline record valid before substitution: it cannot
// contain more references or typed lists, so chasing cycles is unnecessary.
struct OffsetBinding {
    name: String,
    field: String,
    offset: i64,
    used: bool,
}

#[derive(Default)]
struct BoundScope {
    fields: Vec<String>,
    binding: Option<OffsetBinding>,
}

impl BoundScope {
    fn collect(tree: &mut Value) -> Result<Self, String> {
        let mut scope = Self::default();
        if !record(tree) {
            return Ok(scope);
        }
        let fields = tree["fields"]
            .as_array_mut()
            .ok_or("missing record fields")?;
        for field in fields
            .iter()
            .filter(|field| field["value"]["kind"] == "packageLetOffset")
        {
            let name = field["name"].as_str().ok_or("missing let name")?;
            let value = &field["value"];
            if scope.binding.is_some()
                || !name.as_bytes().first().is_some_and(u8::is_ascii_uppercase)
                || name.len() > 64
                || fields.iter().any(|other| {
                    other["value"]["kind"] != "packageLetOffset" && other["name"] == name
                })
            {
                return Err(
                    "expected one distinct uppercase-initial let binding in the outer definition"
                        .into(),
                );
            }
            scope.binding = Some(OffsetBinding {
                name: name.into(),
                field: value["field"]
                    .as_str()
                    .ok_or("missing let source field")?
                    .into(),
                offset: value["offset"]
                    .as_i64()
                    .ok_or("missing let integer offset")?,
                used: false,
            });
        }
        fields.retain(|field| field["value"]["kind"] != "packageLetOffset");
        scope.fields = record_fields(tree)
            .into_iter()
            .flatten()
            .filter(|(_, value)| value["kind"] == "intType")
            .map(|(name, _)| name.to_owned())
            .collect();
        if let Some(binding) = &scope.binding {
            let is_quoted = tree["quotedFields"]
                .as_array()
                .is_some_and(|labels| labels.iter().any(|label| label == binding.field.as_str()));
            let shadows_builtin = record_fields(tree).into_iter().flatten().any(|(name, _)| {
                matches!(
                    name,
                    "int" | "string" | "bool" | "true" | "false" | "null" | "_"
                )
            });
            let integer_source = record_fields(tree)
                .and_then(|fields| fields.get(binding.field.as_str()).copied())
                .is_some_and(|value| integer_bound_chain(value) == Some(true));
            if is_quoted || shadows_builtin || !integer_source {
                return Err("let offset requires an unquoted outer field constrained by int and optional literal bounds, without builtin shadowing".into());
            }
        }
        Ok(scope)
    }
}

// Track whether a conjunction contains an explicit int. Bounds alone can
// admit non-integers; a supported source must also not contain peer types or
// expressions that might supply a value without a candidate literal.
fn integer_bound_chain(value: &Value) -> Option<bool> {
    match value["kind"].as_str()? {
        "intType" => Some(true),
        "unify" => {
            Some(integer_bound_chain(&value["left"])? | integer_bound_chain(&value["right"])?)
        }
        "lowerBound" | "upperBound" | "lowerExclusiveBound" | "upperExclusiveBound"
            if scalar(value) == Some((1, false, true)) =>
        {
            Some(false)
        }
        _ => None,
    }
}

fn expand_named_tails(
    tree: &mut Value,
    raw: &BTreeMap<String, (Value, String)>,
    nodes: &mut usize,
    bytes: &mut usize,
    scope: &mut BoundScope,
    depth: usize,
) -> Result<(), String> {
    if record(tree) {
        for field in tree["fields"]
            .as_array_mut()
            .ok_or("missing record fields")?
        {
            let value = &mut field["value"];
            if value["kind"] == "localDefinition" {
                *value = charged_local_record(value, raw, nodes, bytes, "field")?.clone();
            } else {
                expand_named_tails(value, raw, nodes, bytes, scope, depth + 1)?;
            }
        }
    } else if list(tree) || typed_list(tree) {
        if typed_list(tree)
            && let Some((reference, refinement)) = named_tail(&tree["tail"])
        {
            let target = charged_local_record(reference, raw, nodes, bytes, "tail")?;
            tree["tail"] = match refinement {
                Some((overlay, definition_first)) => refine_tail_bound(
                    target,
                    overlay,
                    definition_first,
                    (depth == 1).then_some(&mut *scope),
                )?,
                None => target.clone(),
            };
        }
        for element in tree["elements"]
            .as_array_mut()
            .ok_or("missing list elements")?
        {
            expand_named_tails(element, raw, nodes, bytes, scope, depth + 1)?;
        }
    }
    Ok(())
}

// Resolve against the original definitions, never previously expanded ones.
// This makes named record fields and tails one-hop and independent of order.
fn charged_local_record<'a>(
    reference: &Value,
    raw: &'a BTreeMap<String, (Value, String)>,
    nodes: &mut usize,
    bytes: &mut usize,
    context: &str,
) -> Result<&'a Value, String> {
    let name = reference["name"]
        .as_str()
        .ok_or("missing definition name")?;
    let (target, _) = raw
        .get(name)
        .ok_or_else(|| format!("undefined local definition {name}"))?;
    let count = record(target)
        .then(|| definition_nodes(target, false))
        .flatten()
        .ok_or_else(|| format!("local {context} {name} must name an inline record definition"))?;
    *nodes += count - 1;
    if *nodes > LINKED_PROVIDER_NODE_LIMIT {
        return Err(format!(
            "provider exceeds 192 expression nodes after local {context} expansion"
        ));
    }
    let size = serde_json::to_vec(target)
        .map_err(|error| error.to_string())?
        .len();
    *bytes = bytes
        .checked_sub(size)
        .ok_or_else(|| format!("local {context} staging exceeds 1 MiB"))?;
    Ok(target)
}

// The source meet already pays for the single bound and conjunction. The
// overlay object disappears and its bound becomes one conjunct of the leaf.
fn named_tail(tree: &Value) -> Option<(&Value, Option<(&Value, bool)>)> {
    if tree["kind"] == "localDefinition" {
        return Some((tree, None));
    }
    if tree["kind"] == "unify" {
        for (reference, overlay, definition_first) in
            [("left", "right", true), ("right", "left", false)]
        {
            if tree[reference]["kind"] == "localDefinition" {
                return Some((&tree[reference], Some((&tree[overlay], definition_first))));
            }
        }
    }
    None
}

fn refine_tail_bound(
    target: &Value,
    overlay: &Value,
    definition_first: bool,
    scope: Option<&mut BoundScope>,
) -> Result<Value, String> {
    let error = "local record tail meet requires an open single-field integer bound on a declared int field";
    if overlay["kind"] != "packageRecord" {
        return Err(error.into());
    }
    let fields = record_fields(overlay).ok_or(error)?;
    let Some((&name, &bound)) = fields.first_key_value().filter(|_| fields.len() == 1) else {
        return Err(error.into());
    };
    let mut bound = bound.clone();
    if bound["kind"] == "packageFieldBound" {
        let requested = bound["name"].as_str().ok_or(error)?;
        let (sibling, offset) = match scope {
            Some(scope) => match &mut scope.binding {
                Some(binding) if requested == binding.name => {
                    binding.used = true;
                    (binding.field.as_str(), binding.offset)
                }
                _ if scope.fields.iter().any(|field| field == requested) => (requested, 0),
                _ => ("", 0),
            },
            None => ("", 0),
        };
        let shadows = requested == name
            && !overlay["quotedFields"]
                .as_array()
                .is_some_and(|labels| labels.iter().any(|label| label == name));
        if bound["operator"] != "upperBound" || shadows || sibling.is_empty() {
            return Err(
                "dependent tail bound requires <= and a distinct outer field declared as int"
                    .into(),
            );
        }
        bound["name"] = sibling.to_owned().into();
        if offset != 0 {
            bound["offset"] = offset.into();
        }
        bound["kind"] = "linkedFieldBound".into();
    } else if scalar(&bound) != Some((1, false, true)) {
        return Err(error.into());
    }
    let mut result = target.clone();
    let leaf = result["fields"]
        .as_array_mut()
        .and_then(|fields| fields.iter_mut().find(|field| field["name"] == name))
        .map(|field| &mut field["value"])
        .ok_or(error)?;
    if !scalar(leaf).is_some_and(|(_, has_int, _)| has_int) {
        return Err(error.into());
    }
    let leaf_value = std::mem::take(leaf);
    let (left, right) = if definition_first {
        (leaf_value, bound)
    } else {
        (bound, leaf_value)
    };
    *leaf =
        bootstrap_executor::ast::binary("unify".into(), "left".into(), "right".into(), left, right);
    Ok(result)
}

fn record_definition(tree: &Value) -> Option<usize> {
    definition_nodes(tree, true)
}

fn definition_nodes(tree: &Value, typed_lists: bool) -> Option<usize> {
    let mut nodes = 1;
    if record(tree) {
        let fields = record_fields(tree)?;
        if let Some(choice) = tree.get("embeddedChoice") {
            let (_, branches) = tagged_branches(choice, &fields)?;
            nodes += 3; // Choice plus both record roots.
            for branch in branches {
                for field in branch.into_values() {
                    nodes += scalar_constraint(field)?;
                }
            }
        }
        for (name, field) in &fields {
            nodes += if let Some((source, member)) = projection_sum(field) {
                let container = fields.get(source)?;
                if !(list(container) || typed_list(container)) {
                    return None;
                }
                let tail = typed_list(container).then(|| &container["tail"]);
                for item in elements(container)?.iter().chain(tail) {
                    if !record(item)
                        || integer_bound_chain(record_fields(item)?.get(member)?) != Some(true)
                    {
                        return None;
                    }
                }
                5 // Sum plus projection syntax.
            } else if let Some(product) = field_product(field) {
                let (object, member, sibling, _) = product;
                if name == &sibling || integer_bound_chain(fields.get(sibling)?) != Some(true) {
                    return None;
                }
                let object = fields.get(object)?;
                if !record(object)
                    || integer_bound_chain(record_fields(object)?.get(member)?) != Some(true)
                {
                    return None;
                }
                4 // Product, selector, and two field references.
            } else if field["kind"] == "add" {
                addition_nodes(field, &fields, 2)?
            } else if field["kind"] == "linkedComputedBound" {
                let sibling = field["bound"]["name"].as_str()?;
                if name == &sibling
                    || integer_bound_chain(fields.get(sibling)?) != Some(true)
                    || tree["quotedFields"]
                        .as_array()
                        .is_some_and(|labels| labels.iter().any(|label| label == sibling))
                {
                    return None;
                }
                2 + addition_nodes(&field["expression"], &fields, 2)?
            } else if excluded_string(field).is_some() {
                3
            } else if let Some(choices) = field_string_choices(field) {
                2 * choices.len() - 1
            } else {
                definition_nodes(field, typed_lists)?
            };
        }
    } else if list(tree) || (typed_lists && typed_list(tree)) {
        for item in elements(tree)? {
            nodes += definition_nodes(item, typed_lists)?;
        }
        if typed_list(tree) {
            nodes += tail_nodes(&tree["tail"])?;
        }
    } else {
        return scalar_constraint(tree);
    }
    Some(nodes)
}

// Record tails reuse closed-definition admission, but cannot themselves
// demand further typed-tail expansion. List-valued tails remain excluded.
fn tail_nodes(tree: &Value) -> Option<usize> {
    if record(tree) {
        definition_nodes(tree, false)
    } else {
        scalar_constraint(tree)
    }
}

fn typed_list(tree: &Value) -> bool {
    tree["kind"] == "typedListExpression"
}

// Admit two or three distinct decoded strings. This is membership in a
// literal set, not evaluation of nested or marked disjunctions.
fn field_string_choices(tree: &Value) -> Option<Vec<&str>> {
    fn collect<'a>(tree: &'a Value, choices: &mut Vec<&'a str>) -> Option<()> {
        match tree["kind"].as_str()? {
            "packageDisjunction" if choices.len() < 2 => {
                collect(&tree["left"], choices)?;
                collect(&tree["right"], choices)
            }
            "string" if choices.len() < 3 => {
                let value = tree["value"].as_str()?;
                if choices.contains(&value) {
                    return None;
                }
                choices.push(value);
                Some(())
            }
            _ => None,
        }
    }
    if tree["kind"] != "packageDisjunction" {
        return None;
    }
    let mut choices = Vec::new();
    collect(tree, &mut choices)?;
    Some(choices)
}

fn excluded_string(tree: &Value) -> Option<&str> {
    if tree["kind"] != "unify" {
        return None;
    }
    for (domain, exclusion) in [("left", "right"), ("right", "left")] {
        if tree[domain]["kind"] == "stringType"
            && tree[exclusion]["kind"] == "packageStringExclusion"
        {
            return tree[exclusion]["value"].as_str();
        }
    }
    None
}

fn scalar_constraint(tree: &Value) -> Option<usize> {
    if tree["kind"] == "linkedPreferredString" {
        return Some(5); // Marked literal, choice, and full imported definition.
    }
    let (count, has_int, has_bound) = scalar(tree)?;
    (!has_bound || has_int).then_some(count)
}

fn meet_record(
    definition: &Value,
    candidate: &Value,
    definition_first: bool,
    nodes: &mut usize,
    remaining: &mut usize,
) -> Result<Value, String> {
    admit_record_candidate(candidate)?;
    let mut added = Expansion {
        scope: record_fields(candidate).ok_or("invalid admitted record candidate")?,
        ..Expansion::default()
    };
    let plan = plan_record(definition, Some(candidate), "", &mut added)?;
    // Keep the original record and conjunction charges, even when the
    // plan collapses two record nodes into one. Charge each new scalar meet
    // before cloning any provider or candidate payload.
    *nodes += added.nodes;
    if *nodes > LINKED_ENTRY_NODE_LIMIT {
        return Err("package exceeds 192 expression nodes after record refinement".into());
    }
    *remaining = remaining
        .checked_sub(added.bytes)
        .ok_or("package definition expansion exceeds 1 MiB")?;
    Ok(plan.emit(definition_first))
}

pub(super) fn admit_record_candidate(tree: &Value) -> Result<(), String> {
    if record(tree) {
        if tree.get("embeddedChoice").is_some() {
            return Err("embedded record choices are only supported in providers".into());
        }
        for field in record_fields(tree)
            .ok_or("record candidate requires unique ASCII labels")?
            .into_values()
        {
            admit_record_candidate(field)?;
        }
    } else if list(tree) {
        for item in elements(tree).ok_or("missing candidate list elements")? {
            admit_record_candidate(item)?;
        }
    } else if !literal(tree) {
        return Err("record candidate requires scalar literals".into());
    }
    Ok(())
}

// The source parser already bounds depth and nodes. Plan with references so
// that closure checks and the full charge precede materializing the AST.
enum RecordPlan<'a> {
    Record(Vec<(&'a str, Self)>),
    List(Vec<Self>),
    Leaf(&'a Value, Option<&'a Value>),
    SelectedString(&'a str),
    Product(&'a Value, &'a Value, Option<&'a Value>),
    ProjectionSum(i64, Option<&'a Value>),
    Computed(Value, Option<&'a Value>),
    DependentLeaf {
        schema: &'a Value,
        threshold: i64,
        bound_first: bool,
        datum: Option<&'a Value>,
    },
}

#[derive(Default)]
struct Expansion<'a> {
    nodes: usize,
    bytes: usize,
    scope: BTreeMap<&'a str, &'a Value>,
}

fn plan_record<'a>(
    definition: &'a Value,
    candidate: Option<&'a Value>,
    path: &str,
    added: &mut Expansion<'a>,
) -> Result<RecordPlan<'a>, String> {
    let mut required = record_fields(definition).ok_or("invalid admitted record definition")?;
    let supplied = candidate
        .map(|tree| record_fields(tree).ok_or("invalid admitted record candidate"))
        .transpose()?
        .unwrap_or_default();
    if let Some(choice) = definition.get("embeddedChoice") {
        let (tag, branches) =
            tagged_branches(choice, &required).ok_or("invalid admitted embedded record choice")?;
        let Some(datum) = supplied.get(tag) else {
            return Err(format!("incomplete embedded record choice: {path}{tag}"));
        };
        let branch = branches
            .into_iter()
            .find(|branch| branch[tag] == *datum)
            .ok_or_else(|| format!("record conflict: no branch for {path}{tag}"))?;
        required.extend(branch);
    }
    if let Some(candidate) = candidate {
        let fields = &supplied;
        let closed = candidate["kind"] == "recordExpression";
        if let Some(name) = required
            .keys()
            .chain(fields.keys())
            .filter(|name| {
                !required.contains_key(**name) || (closed && !fields.contains_key(**name))
            })
            .min()
        {
            return Err(format!("record conflict: field not allowed: {path}{name}"));
        }
    }
    let mut fields = Vec::with_capacity(required.len());
    for (name, schema) in required {
        let datum = supplied.get(name).copied();
        let field_path = format!("{path}{name}");
        let plan = if let Some((source, member)) = projection_sum(schema) {
            added.nodes += usize::from(datum.is_some());
            let sum = supplied_projection(source, member, &supplied, &field_path, added)?;
            RecordPlan::ProjectionSum(sum, datum)
        } else if let Some((object, member, sibling, selector_first)) = field_product(schema) {
            let missing = || format!("computed product requires supplied integers: {field_path}");
            let selected = supplied
                .get(object)
                .filter(|value| record(value))
                .and_then(|value| record_fields(value))
                .and_then(|fields| fields.get(member).copied())
                .filter(|value| value["kind"] == "integer")
                .ok_or_else(missing)?;
            let sibling = supplied
                .get(sibling)
                .copied()
                .filter(|value| value["kind"] == "integer")
                .ok_or_else(missing)?;
            added.nodes += usize::from(datum.is_some());
            if selector_first {
                RecordPlan::Product(selected, sibling, datum)
            } else {
                RecordPlan::Product(sibling, selected, datum)
            }
        } else if schema["kind"] == "add" {
            added.nodes += usize::from(datum.is_some());
            RecordPlan::Computed(
                plan_addition(schema, &supplied, &field_path, added, 2)?,
                datum,
            )
        } else if schema["kind"] == "linkedComputedBound" {
            let sibling = schema["bound"]["name"]
                .as_str()
                .ok_or("missing computed bound source")?;
            let threshold = supplied
                .get(sibling)
                .filter(|value| value["kind"] == "integer")
                .and_then(|value| value["value"].as_i64())
                .ok_or_else(|| format!("computed bound requires a supplied integer: {sibling}"))?;
            added.nodes += usize::from(datum.is_some());
            let value = plan_addition(&schema["expression"], &supplied, &field_path, added, 2)?;
            let bound = ast::integer("upperBound".into(), "value".into(), threshold);
            let (left, right) = if schema["boundFirst"] == true {
                (bound, value)
            } else {
                (value, bound)
            };
            RecordPlan::Computed(
                ast::binary("unify".into(), "left".into(), "right".into(), left, right),
                datum,
            )
        } else {
            plan_child(schema, datum, &field_path, added)?
        };
        fields.push((name, plan));
    }
    Ok(RecordPlan::Record(fields))
}

fn supplied_projection(
    source: &str,
    member: &str,
    supplied: &Fields<'_>,
    path: &str,
    added: &mut Expansion<'_>,
) -> Result<i64, String> {
    let missing = || format!("projection sum requires a supplied list of integer members: {path}");
    let items = supplied
        .get(source)
        .filter(|value| list(value))
        .and_then(|value| elements(value))
        .ok_or_else(missing)?;
    added.nodes += items.len();
    if added.nodes > LINKED_ENTRY_NODE_LIMIT {
        return Err("package exceeds 192 expression nodes after record refinement".into());
    }
    let mut sum = 0_i128;
    for item in items {
        let value = record(item)
            .then(|| record_fields(item))
            .flatten()
            .and_then(|fields| fields.get(member).copied())
            .filter(|field| field["kind"] == "integer")
            .and_then(|field| field["value"].as_i64())
            .ok_or_else(missing)?;
        sum += i128::from(value);
    }
    i64::try_from(sum).map_err(|_| "list.Sum result exceeds signed 64 bits".into())
}

fn member_selector(tree: &Value) -> Option<(&str, &str)> {
    if tree["kind"] != "select" || tree["operand"]["kind"] != "packageFieldReference" {
        return None;
    }
    Some((tree["operand"]["name"].as_str()?, tree["label"].as_str()?))
}

fn addition_nodes(tree: &Value, fields: &Fields<'_>, depth: usize) -> Option<usize> {
    if tree["kind"] == "add" {
        let depth = depth.checked_sub(1)?;
        return Some(
            1 + addition_nodes(&tree["left"], fields, depth)?
                + addition_nodes(&tree["right"], fields, depth)?,
        );
    }
    if let Some((source, member)) = projection_sum(tree) {
        let container = fields.get(source)?;
        if !(list(container) || typed_list(container)) {
            return None;
        }
        let tail = typed_list(container).then(|| &container["tail"]);
        for item in elements(container)?.iter().chain(tail) {
            if !record(item) || integer_bound_chain(record_fields(item)?.get(member)?) != Some(true)
            {
                return None;
            }
        }
        return Some(5);
    }
    let selected = |object, member| {
        let object = fields.get(object)?;
        (record(object) && integer_bound_chain(record_fields(object)?.get(member)?) == Some(true))
            .then_some(())
    };
    if let Some((object, member, sibling, _)) = field_product(tree) {
        selected(object, member)?;
        return (integer_bound_chain(fields.get(sibling)?) == Some(true)).then_some(4);
    }
    let (object, member) = member_selector(tree)?;
    selected(object, member)?;
    Some(2)
}

fn plan_addition(
    tree: &Value,
    supplied: &Fields<'_>,
    path: &str,
    added: &mut Expansion<'_>,
    depth: usize,
) -> Result<Value, String> {
    let binary = |kind: &str, left, right| {
        ast::binary(kind.into(), "left".into(), "right".into(), left, right)
    };
    if tree["kind"] == "add" {
        let depth = depth
            .checked_sub(1)
            .ok_or("computed addition exceeds two levels")?;
        return Ok(binary(
            "add",
            plan_addition(&tree["left"], supplied, path, added, depth)?,
            plan_addition(&tree["right"], supplied, path, added, depth)?,
        ));
    }
    let missing = || format!("computed addition requires supplied integer members: {path}");
    let selected = |object, member| {
        supplied
            .get(object)
            .filter(|value| record(value))
            .and_then(|value| record_fields(value))
            .and_then(|fields| fields.get(member).copied())
            .filter(|value| value["kind"] == "integer")
            .cloned()
            .ok_or_else(missing)
    };
    if let Some((object, member, sibling, selector_first)) = field_product(tree) {
        let selected = selected(object, member)?;
        let sibling = supplied
            .get(sibling)
            .filter(|value| value["kind"] == "integer")
            .ok_or_else(missing)?;
        return Ok(if selector_first {
            binary("multiply", selected, (*sibling).clone())
        } else {
            binary("multiply", (*sibling).clone(), selected)
        });
    }
    if let Some((source, member)) = projection_sum(tree) {
        let sum = supplied_projection(source, member, supplied, path, added)?;
        return Ok(ast::integer("integer".into(), "value".into(), sum));
    }
    let (object, member) = member_selector(tree).ok_or("invalid admitted addition term")?;
    selected(object, member)
}

fn projection_sum(tree: &Value) -> Option<(&str, &str)> {
    (tree["kind"] == "linkedProjectionSum").then_some(())?;
    Some((tree["source"].as_str()?, tree["member"].as_str()?))
}

// One selector over an inline sibling record and one plain sibling field.
fn field_product(tree: &Value) -> Option<(&str, &str, &str, bool)> {
    if tree["kind"] != "multiply" {
        return None;
    }
    for (selector, sibling, selector_first) in [("left", "right", true), ("right", "left", false)] {
        let selector = &tree[selector];
        let sibling = &tree[sibling];
        if selector["kind"] == "select"
            && selector["operand"]["kind"] == "packageFieldReference"
            && sibling["kind"] == "packageFieldReference"
        {
            return Some((
                selector["operand"]["name"].as_str()?,
                selector["label"].as_str()?,
                sibling["name"].as_str()?,
                selector_first,
            ));
        }
    }
    None
}

type Fields<'a> = BTreeMap<&'a str, &'a Value>;

// One inferred discriminator, two distinct string literals, flat branch
// constraints, and no field overlap with the enclosing record.
fn tagged_branches<'a>(
    choice: &'a Value,
    outer: &Fields<'_>,
) -> Option<(&'a str, [Fields<'a>; 2])> {
    let [left, right] = choice.as_array()?.as_slice() else {
        return None;
    };
    if [left, right]
        .iter()
        .any(|branch| branch["kind"] != "packageRecord" || branch.get("embeddedChoice").is_some())
    {
        return None;
    }
    let left = record_fields(left)?;
    let right = record_fields(right)?;
    if left
        .keys()
        .chain(right.keys())
        .any(|key| outer.contains_key(key))
    {
        return None;
    }
    let mut shared = left.keys().copied().filter(|key| right.contains_key(key));
    let tag = shared.next()?;
    if shared.next().is_some()
        || left[tag]["kind"] != "string"
        || right[tag]["kind"] != "string"
        || left[tag] == right[tag]
    {
        return None;
    }
    Some((tag, [left, right]))
}

fn plan_child<'a>(
    schema: &'a Value,
    datum: Option<&'a Value>,
    path: &str,
    added: &mut Expansion<'a>,
) -> Result<RecordPlan<'a>, String> {
    let tail = typed_list(schema).then(|| &schema["tail"]);
    let schema_list = list(schema) || tail.is_some();
    if datum.is_some_and(|datum| record(datum) != record(schema) || list(datum) != schema_list) {
        return Err(format!("record conflict: conflicting value types: {path}"));
    }
    if record(schema) {
        return plan_record(schema, datum, &format!("{path}."), added);
    }
    if schema_list {
        let schema = elements(schema).ok_or("invalid admitted definition list")?;
        let data = datum
            .map(|tree| elements(tree).ok_or("invalid admitted candidate list"))
            .transpose()?;
        if let Some(data) = data
            && (data.len() < schema.len() || (tail.is_none() && schema.len() != data.len()))
        {
            return Err(format!(
                "record conflict: incompatible list lengths: {path} ({} and {})",
                schema.len(),
                data.len()
            ));
        }
        let mut plans = schema
            .iter()
            .enumerate()
            .map(|(index, value)| {
                plan_child(
                    value,
                    data.map(|data| &data[index]),
                    &format!("{path}[{index}]"),
                    added,
                )
            })
            .collect::<Result<Vec<_>, _>>()?;
        if let (Some(tail), Some(extra)) = (tail, data.and_then(|data| data.get(schema.len()..)))
            && !extra.is_empty()
        {
            let count = tail_nodes(tail).ok_or("invalid admitted list tail")?;
            let bytes = serde_json::to_vec(tail)
                .map_err(|error| error.to_string())?
                .len();
            // The definition already pays for the first tail AST. Charge all
            // additional copies and scalar meets before materializing the plan.
            added.nodes += (extra.len() - 1) * count;
            added.bytes += (extra.len() - 1) * bytes;
            for (index, value) in extra.iter().enumerate() {
                let index = schema.len() + index;
                plans.push(plan_child(
                    tail,
                    Some(value),
                    &format!("{path}[{index}]"),
                    added,
                )?);
            }
        }
        return Ok(RecordPlan::List(plans));
    }
    added.nodes += usize::from(datum.is_some());
    if let Some(excluded) = excluded_string(schema) {
        let datum = datum.ok_or_else(|| format!("incomplete string exclusion: {path}"))?;
        let text = datum["value"]
            .as_str()
            .filter(|_| datum["kind"] == "string")
            .ok_or_else(|| format!("conflicting value types: {path}"))?;
        if text == excluded {
            return Err(format!("excluded string value: {path}"));
        }
        return Ok(RecordPlan::SelectedString(text));
    }
    if let Some(choices) = field_string_choices(schema) {
        let datum = datum.ok_or_else(|| format!("incomplete string alternatives: {path}"))?;
        let text = datum["value"]
            .as_str()
            .filter(|_| datum["kind"] == "string")
            .ok_or_else(|| format!("conflicting value types: {path}"))?;
        if !choices.contains(&text) {
            return Err(format!("conflicting string alternatives: {path}"));
        }
        return Ok(RecordPlan::SelectedString(text));
    }
    if schema["kind"] == "linkedPreferredString" {
        let preferred = schema["preferred"]
            .as_str()
            .ok_or("missing preferred string")?;
        let other = schema["other"].as_str().ok_or("missing other string")?;
        let selected = if let Some(datum) = datum {
            let text = datum["value"]
                .as_str()
                .filter(|_| datum["kind"] == "string")
                .ok_or_else(|| format!("conflicting value types: {path}"))?;
            if text != preferred && text != other {
                return Err(format!("conflicting string alternatives: {path}"));
            }
            text
        } else {
            preferred
        };
        return Ok(RecordPlan::SelectedString(selected));
    }
    if schema["kind"] == "unify" {
        for (bound, other, bound_first) in [("left", "right", true), ("right", "left", false)] {
            if schema[bound]["kind"] == "linkedFieldBound" {
                let name = schema[bound]["name"]
                    .as_str()
                    .ok_or("missing dependent field name")?;
                let threshold = added
                    .scope
                    .get(name)
                    .filter(|value| value["kind"] == "integer")
                    .and_then(|value| value["value"].as_i64())
                    .ok_or_else(|| {
                        format!("dependent tail bound requires a supplied integer: {name}")
                    })?;
                let threshold = threshold
                    .checked_add(schema[bound]["offset"].as_i64().unwrap_or(0))
                    .ok_or("dependent tail bound addition exceeds signed 64-bit range")?;
                return Ok(RecordPlan::DependentLeaf {
                    schema: &schema[other],
                    threshold,
                    bound_first,
                    datum,
                });
            }
        }
    }
    Ok(RecordPlan::Leaf(schema, datum))
}

fn emit_computed(value: Value, datum: Option<&Value>, definition_first: bool) -> Value {
    let Some(datum) = datum else { return value };
    let (left, right) = if definition_first {
        (value, datum.clone())
    } else {
        (datum.clone(), value)
    };
    ast::binary("unify".into(), "left".into(), "right".into(), left, right)
}

impl RecordPlan<'_> {
    fn emit(self, definition_first: bool) -> Value {
        use bootstrap_executor::ast;
        match self {
            Self::Record(fields) => ast::unary(
                "recordExpression".into(),
                "fields".into(),
                Value::Array(
                    fields
                        .into_iter()
                        .map(|(name, plan)| {
                            ast::record_field(name.into(), plan.emit(definition_first))
                        })
                        .collect(),
                ),
            ),
            Self::List(items) => ast::unary(
                "listExpression".into(),
                "elements".into(),
                Value::Array(
                    items
                        .into_iter()
                        .map(|item| item.emit(definition_first))
                        .collect(),
                ),
            ),
            Self::Computed(value, datum) => emit_computed(value, datum, definition_first),
            Self::ProjectionSum(sum, datum) => {
                let sum = ast::integer("integer".into(), "value".into(), sum);
                emit_computed(sum, datum, definition_first)
            }
            Self::Product(left, right, datum) => {
                let product = ast::binary(
                    "multiply".into(),
                    "left".into(),
                    "right".into(),
                    left.clone(),
                    right.clone(),
                );
                emit_computed(product, datum, definition_first)
            }
            Self::SelectedString(value) => ast::text("string".into(), "value".into(), value.into()),
            Self::DependentLeaf {
                schema,
                threshold,
                bound_first,
                datum,
            } => {
                let bound = ast::integer("upperBound".into(), "value".into(), threshold);
                let schema = if bound_first {
                    meet_scalar(bound, schema.clone())
                } else {
                    meet_scalar(schema.clone(), bound)
                };
                match datum {
                    None => schema,
                    Some(datum) if definition_first => meet_scalar(schema, datum.clone()),
                    Some(datum) => meet_scalar(datum.clone(), schema),
                }
            }
            Self::Leaf(schema, None) => schema.clone(),
            Self::Leaf(schema, Some(datum)) => {
                let (left, right) = if definition_first {
                    (schema, datum)
                } else {
                    (datum, schema)
                };
                ast::binary(
                    "unify".into(),
                    "left".into(),
                    "right".into(),
                    left.clone(),
                    right.clone(),
                )
            }
        }
    }
}

fn meet_scalar(left: Value, right: Value) -> Value {
    bootstrap_executor::ast::binary("unify".into(), "left".into(), "right".into(), left, right)
}

// Count admitted expression nodes and record the two integer-bound facts.
fn scalar(tree: &Value) -> Option<(usize, bool, bool)> {
    let kind = tree["kind"].as_str()?;
    match kind {
        "intType" => Some((1, true, false)),
        "linkedFieldBound" => Some((1, false, true)),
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
