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
fn scanner_demand_reaches_original_programs() {
    use serde_json::json;
    let schema = source("scanner-schema.cue");
    for (name, byte, then, otherwise) in [
        (
            "group-open",
            40,
            json!([{"op":"setFlag","value":true},{"op":"advance"}]),
            json!([]),
        ),
        (
            "list-open",
            91,
            json!([{"op":"setFlag","value":true},{"op":"advance"}]),
            json!([]),
        ),
        (
            "list-close",
            93,
            json!([{"op":"setFlag","value":true},{"op":"advance"}]),
            json!([]),
        ),
        (
            "record-open",
            123,
            json!([{"op":"advance"}]),
            json!([{"op":"reject","reason":"expected opening brace"}]),
        ),
        (
            "record-close",
            125,
            json!([{"op":"advance"},{"op":"setFlag","value":true}]),
            json!([]),
        ),
    ] {
        let program = source(&format!("{name}.cue"));
        for doc in [
            parse_pair(&schema, &program, true, false),
            parse_pair(&program, &schema, false, true),
        ] {
            let doc = doc.expect("original pair");
            let expected = json!({"formatVersion":1,"body":[{"op":"if","condition":{"op":"byteIn","bytes":[byte]},"then":then,"else":otherwise}]});
            assert_eq!(
                crate::eval::evaluate_scanner_probe(&doc, 4096),
                Ok(expected),
                "{name}"
            );
        }
    }
}

#[test]
fn scanner_demand_keeps_raw_overrides_and_rejects_schema_conflicts() {
    use serde_json::json;
    let schema = source("scanner-schema.cue");
    let program = |condition: &str, fields: &str| {
        format!(
            "package bootstrap\n#ScanProgram & {{body: [{{op: \"if\", condition: {condition}, then: [{{op: \"advance\"}}]{fields}}}]}}"
        )
    };
    let demand = |schema: &str, program: &str, work| {
        let doc = parse_pair(schema, program, true, false)?;
        crate::eval::evaluate_scanner_probe(&doc, work)
    };
    let condition = r#"{op: "byteIn", ahead: 64, bytes: [0, 127]}"#;
    for (fields, expected) in [
        ("", json!([])),
        (", else: []", json!([])),
        (
            r#", else: [{op: "setFlag", value: false}]"#,
            json!([{"op":"setFlag","value":false}]),
        ),
    ] {
        assert_eq!(
            demand(&schema, &program(condition, fields), 4096),
            Ok(json!({
                "formatVersion": 1, "body": [{"op":"if", "condition":{"op":"byteIn","ahead":64,"bytes":[0,127]},
                "then":[{"op":"advance"}], "else":expected}]
            }))
        );
    }
    for (condition, fields) in [
        (r#"{op: "byteIn", ahead: 65, bytes: [1]}"#, ""),
        (r#"{op: "byteIn", bytes: [128]}"#, ""),
        (r#"{op: "byteIn", bytes: [-1]}"#, ""),
        (r#"{op: "byteIn", bytes: []}"#, ""),
        (condition, ", surprise: true"),
        (condition, r#", else: [{op: "reject", reason: ""}]"#),
    ] {
        assert_eq!(
            demand(&schema, &program(condition, fields), 4096),
            Err(Error::Conflict),
            "{condition} {fields}"
        );
    }
    let contextual = program(condition, "");
    let tightened = schema.replacen("<=127", "<=126", 2);
    assert_eq!(demand(&tightened, &contextual, 4096), Err(Error::Conflict));
    assert!(matches!(
        demand(&schema, &contextual, 32),
        Err(Error::Limit(_))
    ));
    assert!(
        matches!(demand("package bootstrap\n", &contextual, 4096), Err(Error::Unknown(name)) if name == "#ScanProgram")
    );
}

#[test]
fn scanner_dispatch_keeps_alias_closure_and_exact_program_admission() {
    use serde_json::json;
    let schema = source("scanner-schema.cue");
    let program = source("group-open.cue");
    let run = |schema: &str, program: &str| {
        let doc = parse_pair(schema, program, true, false)?;
        crate::eval::evaluate_scanner_probe(&doc, 4096)
    };
    let aliased = format!(
        "{}\n#AdvanceAlias: #ScanAdvance\n",
        schema.replace("| #ScanAdvance |", "| #AdvanceAlias |")
    );
    assert_eq!(aliased.matches("#AdvanceAlias").count(), 2);
    let changed_delimiter = program.replace("[40]", "[41]");
    assert_eq!(
        run(&aliased, &changed_delimiter),
        Ok(json!({"formatVersion":1,"body":[{
            "op":"if","condition":{"op":"byteIn","bytes":[41]},"then":[{"op":"setFlag","value":true},{"op":"advance"}],"else":[]
        }]}))
    );
    let extra = program.replace(r#"{op: "advance"}"#, r#"{op: "advance", surplus: 1}"#);
    assert_eq!(run(&aliased, &extra), Err(Error::Conflict));
    let changed_schema = aliased.replace(
        r#"#ScanAdvance: {op: "advance"}"#,
        r#"#ScanAdvance: {op: "different"}"#,
    );
    assert_eq!(run(&changed_schema, &program), Err(Error::Conflict));
    for (body, reason) in [
        (r#"[]"#, "one delimiter scanner statement required"),
        (
            r#"[{op:"repeat",count:1,body:[]}]"#,
            "delimiter scanner requires if",
        ),
        (
            r#"[{op:"if",condition:{op:"charIn",characters:["x"]},then:[]}]"#,
            "delimiter scanner requires byteIn",
        ),
        (
            r#"[{op:"if",condition:{op:"byteIn",bytes:[40]},then:[{op:"break"}]}]"#,
            "delimiter scanner leaf operation",
        ),
        (
            r#"[{op:"if",op:"if",condition:{op:"byteIn",bytes:[40]},then:[]}]"#,
            "duplicate scanner program field",
        ),
    ] {
        assert_eq!(
            run(
                &schema,
                &format!("package bootstrap\n#ScanProgram & {{body: {body}}}")
            ),
            Err(Error::Unsupported(reason)),
            "{body}"
        );
    }
    let incomplete = "package bootstrap\n#ScanProgram & {body: [{op: \"if\", then: []}]}";
    assert_eq!(run(&schema, incomplete), Err(Error::Incomplete));
}

#[test]
fn scanner_demand_checks_dormant_schema_before_materializing() {
    let schema = source("scanner-schema.cue");
    let program = source("record-open.cue");
    for (from, to, reason) in [
        (
            "op: \"advanceChar\"",
            "op: \"advance\"",
            "overlapping scanner tags",
        ),
        (
            "op: \"advanceChar\"",
            "op: string",
            "nonliteral scanner tag",
        ),
        (
            "#ScanAdvanceChar: {op: \"advanceChar\"}",
            "#ScanAdvanceChar: #ScanAdvanceChar",
            "cyclic scanner schema head",
        ),
        (
            "count: uint & <=64",
            "count: uint & <=-1",
            "scanner scalar constraint",
        ),
        (
            "{op: \"advanceChar\"}",
            "{op: \"advanceChar\", spare?: [...#ScanStatement]}",
            "scanner schema field constraint",
        ),
        (
            "{op: \"advanceChar\"}",
            "{op: \"advanceChar\", label: *\"a\" | string}",
            "scanner schema field constraint",
        ),
        (
            "{op: \"advanceChar\"}",
            "{op: \"advanceChar\", op: \"advanceChar\"}",
            "duplicate scanner schema field",
        ),
    ] {
        assert_eq!(schema.matches(from).count(), 1, "{from}");
        let mutated = schema.replace(from, to);
        let doc = parse_pair(&mutated, &program, true, false).expect("mutation must parse");
        assert_eq!(
            crate::eval::evaluate_scanner_probe(&doc, 4096),
            Err(Error::Unsupported(reason)),
            "{to}"
        );
    }
    // Even an unreferenced definition participates in admission.
    let extra = format!("{schema}\n#Unused: {{value: 1}}\n");
    let doc = parse_pair(&extra, &program, true, false).expect("extra definition parses");
    assert_eq!(
        crate::eval::evaluate_scanner_probe(&doc, 4096),
        Err(Error::Unsupported("missing scanner tag"))
    );
}

#[test]
#[ignore = "invoked explicitly by the required delimiter scanner round-trip check"]
fn emit_delimiter_programs() {
    let out = std::env::var_os("CUESTACEAN_DELIMITER_PROGRAMS")
        .expect("required output directory for the verifier");
    let out = Path::new(&out);
    let schema = source("scanner-schema.cue");
    let encode = |program: &str, reverse| {
        let doc = if reverse {
            parse_pair(program, &schema, false, true)
        } else {
            parse_pair(&schema, program, true, false)
        }
        .expect("parse raw scanner sources");
        let value =
            crate::eval::evaluate_scanner_probe(&doc, 4096).expect("evaluate scanner PROGRAM");
        let bytes = serde_json::to_string_pretty(&value).expect("encode scanner PROGRAM") + "\n";
        assert!(bytes.len() <= 65536);
        bytes
    };
    for (name, file, replace) in [
        ("group-open", "group-open.cue", None),
        ("list-open", "list-open.cue", None),
        ("list-close", "list-close.cue", None),
        ("record-open", "record-open.cue", None),
        ("record-close", "record-close.cue", None),
        (
            "altered-group-open",
            "group-open.cue",
            Some(("[40]", "[41]")),
        ),
    ] {
        let mut program = source(file);
        if let Some((from, to)) = replace {
            assert_eq!(program.matches(from).count(), 1);
            program = program.replace(from, to);
        }
        let first = encode(&program, false);
        assert_eq!(first, encode(&program, false));
        assert_eq!(first, encode(&program, true));
        std::fs::write(out.join(format!("{name}.json")), first).expect("publish probe PROGRAM");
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
