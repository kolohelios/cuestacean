//! Source-only admission for the names the package frontend resolves implicitly.
use std::collections::BTreeSet;

use bootstrap_executor::{package_graph::Binding, parser::SHADOWABLE_PREDECLARED};
use serde_json::Value;

pub(super) type PackageNames = BTreeSet<&'static str>;

pub(super) fn collect_file_names(fields: &[Value], package_names: &mut PackageNames) {
    // Only the six implicit resolutions can be affected by package binders.
    // A file's own import is checked separately against its local declarations.
    for (name, _) in SHADOWABLE_PREDECLARED {
        if fields.iter().any(|field| field["name"] == name) {
            package_names.insert(name);
        }
    }
}

pub(super) fn check_file(
    fields: &mut [Value],
    package_names: &PackageNames,
    imports: &[Binding],
) -> Result<(), String> {
    let mut scope = Scope {
        package_names,
        imports,
        nested: Vec::new(),
    };
    for import in imports {
        if fields
            .iter()
            .any(|field| field["name"] == import.alias.as_str())
        {
            return Err(format!(
                "unsupported redeclaration of file-local import alias {}",
                import.alias
            ));
        }
    }
    for field in fields {
        scope.check(&mut field["value"])?;
    }
    Ok(())
}

struct Scope<'a> {
    package_names: &'a PackageNames,
    imports: &'a [Binding],
    nested: Vec<&'a str>,
}

impl<'a> Scope<'a> {
    fn import(&self, name: &str) -> Option<&'a str> {
        self.imports
            .iter()
            .find(|import| import.alias == name)
            .map(|import| import.alias.as_str())
    }

    fn binds_nested(&self, name: &str) -> bool {
        self.nested.contains(&name)
    }

    fn enter_field(&mut self, field: &mut Value) -> Result<(), String> {
        let field = field.as_object_mut().ok_or("missing record field")?;
        // Drop source-only provenance before providers are copied or ASTs run.
        if field.remove("quoted").is_none() {
            let name = field["name"].as_str().ok_or("missing record name")?;
            if let Some(name) = SHADOWABLE_PREDECLARED
                .iter()
                .find_map(|&(builtin, _)| (builtin == name).then_some(builtin))
                .or_else(|| self.import(name))
            {
                self.nested.push(name);
            }
        }
        Ok(())
    }

    fn check(&mut self, tree: &mut Value) -> Result<(), String> {
        let kind = tree["kind"].as_str().unwrap_or_default();
        if let Some((name, _)) = SHADOWABLE_PREDECLARED.iter().find(|(_, k)| *k == kind)
            && (self.binds_nested(name)
                || self.import(name).is_some()
                || self.package_names.contains(name))
        {
            return Err(format!(
                "unsupported use of shadowed predeclared name {name}"
            ));
        }
        if matches!(kind, "importedDefinition" | "packageListSum")
            && let Some(alias) = tree["alias"].as_str()
            && self.import(alias).is_some()
            && self.binds_nested(alias)
        {
            // File imports take precedence over package fields in other files,
            // but not over bindings in an enclosing lexical record.
            return Err(format!("unsupported use of shadowed import alias {alias}"));
        }

        let depth = self.nested.len();
        if kind == "packageRecord" {
            for field in tree["fields"]
                .as_array_mut()
                .ok_or("missing record fields")?
            {
                self.enter_field(field)?;
            }
        } else if kind == "packageSiblingField" {
            self.enter_field(&mut tree["field"])?;
        }
        // Only the original lexical source contributes binders. For example,
        // a record in a list element or an embedded choice is local to that
        // subtree, and meeting or copying records does not mix their scopes.
        match tree {
            Value::Object(children) => {
                for child in children.values_mut() {
                    self.check(child)?;
                }
            }
            Value::Array(children) => {
                for child in children {
                    self.check(child)?;
                }
            }
            _ => {}
        }
        self.nested.truncate(depth);
        Ok(())
    }
}
