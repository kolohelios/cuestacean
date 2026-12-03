//! Check the raw scanner schema's finite syntax and proposed tag discriminator.
use super::*;
use crate::model::Type;
use std::path::Path;

fn source(file: &str) -> String {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    std::fs::read_to_string(root.join(file)).expect("raw CUE test input")
}

// This proof inspects only the shallow shapes of a choice. It must never
// traverse a payload's recursive schema or silently choose between equal tags.
fn tags(doc: &Document, choice: Id) -> Result<BTreeMap<&str, Id>, Error> {
    let mut pending = vec![choice];
    let mut index = BTreeMap::new();
    let mut work: usize = 256;
    while let Some(id) = pending.pop() {
        work = work.checked_sub(1).ok_or(Error::Limit("tag proof"))?;
        match &doc.nodes[id] {
            Expr::Or(a, b) => pending.extend([*a, *b]),
            Expr::Ref(name) => pending.push(doc.definitions[name]),
            Expr::Struct(fields) => {
                let mut keys = fields.iter().filter(|(name, _)| name == "op");
                let Some((_, tag)) = keys.next().filter(|_| keys.next().is_none()) else {
                    return Err(Error::Unsupported("exactly one tag field required"));
                };
                let mut values = vec![*tag];
                while let Some(tag) = values.pop() {
                    work = work.checked_sub(1).ok_or(Error::Limit("tag proof"))?;
                    match &doc.nodes[tag] {
                        Expr::Or(a, b) => values.extend([*a, *b]),
                        Expr::Literal(serde_json::Value::String(tag)) => {
                            if index.insert(tag.as_str(), id).is_some() {
                                return Err(Error::Unsupported("overlapping tags"));
                            }
                        }
                        _ => return Err(Error::Unsupported("nonliteral tag")),
                    }
                }
            }
            _ => return Err(Error::Unsupported("not a tagged struct")),
        }
    }
    Ok(index)
}

#[test]
fn whole_scanner_pairs_keep_unresolved_schema_constraints() {
    let schema = source("scanner-schema.cue");
    for name in [
        "group-open",
        "list-open",
        "list-close",
        "record-open",
        "record-close",
    ] {
        let program = source(&format!("{name}.cue"));
        // Run both file orders with scanner syntax enabled for the schema only.
        for doc in [
            parse_pair(&schema, &program, true, false),
            parse_pair(&program, &schema, false, true),
        ] {
            let doc = doc.expect("parse original pair in scanner syntax probe");
            assert_eq!(doc.roots.len(), 1);
            assert!(matches!(doc.nodes[doc.roots[0]], Expr::And(a, _)
                if matches!(&doc.nodes[a], Expr::Ref(name) if name == "#ScanProgram")));
            let Expr::Struct(fields) = &doc.nodes[doc.definitions["#ScanByteIn"]] else {
                panic!("expected byte predicate schema");
            };
            let (_, ahead) = fields
                .iter()
                .find(|(name, _)| name == "ahead")
                .expect("ahead");
            assert!(matches!(doc.nodes[*ahead], Expr::Optional(id)
                if matches!(doc.nodes[id], Expr::And(a, b)
                    if matches!(doc.nodes[a], Expr::Type(Type::Uint))
                        && matches!(doc.nodes[b], Expr::UpperBound(64)))));
            assert!(
                doc.nodes
                    .iter()
                    .any(|node| matches!(node, Expr::SingleScalarPattern))
            );
            let Expr::Struct(fields) = &doc.nodes[doc.definitions["#ScanIf"]] else {
                panic!("expected conditional schema");
            };
            let (_, otherwise) = fields
                .iter()
                .find(|(name, _)| name == "else")
                .expect("else");
            assert!(matches!(doc.nodes[*otherwise], Expr::Or(a, b)
                if matches!(doc.nodes[a], Expr::Marked(id)
                    if matches!(&doc.nodes[id], Expr::List(items, None) if items.is_empty()))
                && matches!(&doc.nodes[b], Expr::List(items, Some(tail))
                    if items.is_empty() && matches!(&doc.nodes[*tail], Expr::Ref(name) if name == "#ScanStatement"))));
            for (definition, expected) in [
                (
                    "#ScanPredicate",
                    &["and", "byteIn", "charIn", "flagIs", "hasByte", "or"][..],
                ),
                (
                    "#ScanStatement",
                    &[
                        "advance",
                        "advanceChar",
                        "break",
                        "if",
                        "reject",
                        "repeat",
                        "setFlag",
                        "while",
                    ][..],
                ),
            ] {
                let actual =
                    tags(&doc, doc.definitions[definition]).expect("disjoint shallow tags");
                assert_eq!(actual.keys().copied().collect::<Vec<_>>(), expected);
            }
        }
        assert!(matches!(
            parse(&schema, &program),
            Err(Error::Unsupported(_))
        ));
    }
}

#[test]
fn scanner_probe_has_distinct_syntax_scope_and_resource_failures() {
    let schema = source("scanner-schema.cue");
    let program = source("record-open.cue");
    let unknown = schema.replace("left: #ScanPredicate", "left: #Unknown");
    assert!(
        matches!(parse_pair(&unknown, &program, true, false), Err(Error::Unknown(name)) if name == "#Unknown")
    );
    let pattern = schema.replace("(?s)^.$", "^.*$");
    assert!(matches!(
        parse_pair(&pattern, &program, true, false),
        Err(Error::Unsupported(
            "scanner pattern requires the single-scalar predicate"
        ))
    ));
    let overlapping = schema.replace("op: \"advanceChar\"", "op: \"advance\"");
    let doc = parse_pair(&overlapping, &program, true, false).expect("overlap parses");
    assert_eq!(
        tags(&doc, doc.definitions["#ScanStatement"]),
        Err(Error::Unsupported("overlapping tags"))
    );
    let cyclic = schema.replace(
        "#ScanAdvance: {op: \"advance\"}",
        "#ScanAdvance: #ScanAdvance",
    );
    let doc = parse_pair(&cyclic, &program, true, false).expect("finite graph with cyclic alias");
    assert_eq!(
        tags(&doc, doc.definitions["#ScanStatement"]),
        Err(Error::Limit("tag proof"))
    );
    let padding = " ".repeat(65536 - schema.len() - program.len());
    let exact = format!("{schema}{padding}");
    assert!(parse_pair(&exact, &program, true, false).is_ok());
    assert!(matches!(
        parse_pair(&(exact + " "), &program, true, false),
        Err(Error::Limit("source bytes"))
    ));
}
