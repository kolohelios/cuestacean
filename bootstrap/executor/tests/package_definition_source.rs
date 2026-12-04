use bootstrap_executor::parser;
use serde_json::{Value, json};

const NORMAL: &str = include_str!(concat!(env!("CUESTACEAN_BOOTSTRAP_JSON"), "/grammar.json"));
const VET: &str = include_str!(concat!(
    env!("CUESTACEAN_BOOTSTRAP_JSON"),
    "/vet-grammar.json"
));

fn routes(source: &str) -> [Result<(Value, usize), parser::Error>; 2] {
    [
        parser::parse_package_fields_file(source, NORMAL),
        parser::parse_package_fields_file_interpreted(source, NORMAL),
    ]
}

#[test]
fn import_free_root_embedding_keeps_the_file_charge_and_boundary() {
    for reference in [false, true] {
        let parse = |source: &str| parser::parse_package_entry_file(source, NORMAL, reference);
        let expected = json!({"formatVersion":1,"entry":{"kind":"packageRecord","fields":[
            {"name":"value","value":integer(1)}
        ]}});
        assert_eq!(
            parse("// root\n{value: 1}\n").expect("root literal"),
            (expected, 2)
        );
        let fields = (0..63)
            .map(|n| format!("v{n}: {n}"))
            .collect::<Vec<_>>()
            .join(", ");
        assert_eq!(
            parse(&format!("{{{fields}}}")).expect("exact node limit").1,
            64
        );
        for source in [
            format!("{{{fields}, extra: 1}}"),
            "{value: 1 + 2}".into(),
            "{value: {nested: 1}}".into(),
            "{value: 1, value: 2}".into(),
            "{value: 1}\nsibling: 2".into(),
            "value: 1\n{sibling: 2}".into(),
            "{value: 1} & {sibling: 2}".into(),
            "#D & {value: 1}".into(),
        ] {
            assert!(parse(&source).is_err(), "{source}");
        }
    }
    assert!(parser::parse_counted_fields_file("{value: 1}", NORMAL).is_err());
    assert!(parser::parse_package_fields_file("{value: 1}", NORMAL).is_err());
}

fn integer(value: i64) -> Value {
    json!({"kind":"integer","value":value})
}

fn imported(alias: &str, name: &str) -> Value {
    json!({"kind":"importedDefinition","alias":alias,"name":name})
}

fn binary(kind: &str, left: Value, right: Value) -> Value {
    json!({"kind":kind,"left":left,"right":right})
}

fn record(fields: Vec<(&str, Value)>) -> Value {
    json!({"kind":"recordExpression","fields":fields.into_iter()
        .map(|(name,value)| json!({"name":name,"value":value})).collect::<Vec<_>>()})
}

fn check(source: &str, fields: Vec<(&str, Value)>, nodes: usize) {
    // Expected trees and charges are handwritten, not copied from another route.
    let expected = json!({"formatVersion":1,"entry":record(fields)});
    for result in routes(source) {
        let (actual, charged) = result.expect(source);
        assert_eq!(actual, expected, "{source:?}");
        assert_eq!(charged, nodes, "{source:?}");
    }
}

fn reject(source: &str) {
    let [compiled, interpreted] = routes(source);
    let compiled = compiled.expect_err(source);
    let interpreted = interpreted.expect_err(source);
    assert_eq!(compiled.to_string(), interpreted.to_string(), "{source:?}");
}

#[test]
fn sibling_shorthand_retains_one_field_and_charges_its_record() {
    let source = "outer: inner: [1]";
    check(
        source,
        vec![(
            "outer",
            json!({
                "kind": "packageSiblingField",
                "field": {"name": "inner", "value": {
                    "kind": "listExpression", "elements": [integer(1)]
                }}
            }),
        )],
        4,
    );
    for reference in [false, true] {
        assert!(parser::parse_provider_fields(source, VET, &[], reference).is_err());
    }
    assert!(parser::parse_counted_fields_file(source, NORMAL).is_err());
    reject("outer: inner: third: 1");
}

#[test]
fn provider_sum_projection_keeps_scope_and_source_charge() {
    let source = "total: nums.Sum([for row in items {row.cost}])";
    let expected = json!({"formatVersion":1,"entry":record(vec![("total", json!({
        "kind":"packageListSum", "alias":"nums", "operand":{
            "kind":"packageProjection", "source":"items", "member":"cost"
        }
    }))])});
    for reference in [false, true] {
        let parse = |text| parser::parse_provider_fields(text, VET, &["nums"], reference);
        assert_eq!(parse(source).expect(source), (expected.clone(), 6));
        assert!(parse("total: nums.Sum([for row in items {other.cost}])").is_err());
        assert!(parse("total: [for row in items {row.cost}]").is_err());
        assert!(parser::parse_package_fields_with_list(source, VET, &["nums"], reference).is_err());
    }
}

#[test]
fn provider_field_references_are_not_entry_atoms() {
    let source = "total: rate.cents * units";
    let reference = |name| json!({"kind":"packageFieldReference", "name":name});
    let expected = json!({"formatVersion":1,"entry":record(vec![("total", binary(
        "multiply",
        json!({"kind":"select", "operand":reference("rate"), "label":"cents"}),
        reference("units"),
    ))])});
    for interpreted in [false, true] {
        assert_eq!(
            parser::parse_provider_fields(source, VET, &[], interpreted).expect(source),
            (expected.clone(), 5)
        );
        assert!(parser::parse_package_fields_with_list(source, VET, &[], interpreted).is_err());
    }
}

#[test]
fn provider_source_allowance_does_not_change_entry_allowance() {
    let fields = |count| {
        (0..count)
            .map(|i| format!("v{i}: {i}"))
            .collect::<Vec<_>>()
            .join(", ")
    };
    for reference in [false, true] {
        for count in [62, 63] {
            let source = format!("#A: {{{}}}\n#B: {{{}}}", fields(63), fields(count));
            let provider = parser::parse_provider_fields(&source, VET, &[], reference);
            if count == 62 {
                assert_eq!(provider.expect("exact provider limit").1, 128);
            } else {
                assert!(
                    provider
                        .expect_err("provider overflow")
                        .to_string()
                        .contains("128 nodes")
                );
            }
            assert!(
                parser::parse_package_fields_with_list(&source, VET, &[], reference)
                    .expect_err("entry keeps its limit")
                    .to_string()
                    .contains("64 nodes")
            );
        }
    }
}

#[test]
fn embedded_record_pair_preserves_both_branches_and_charges_the_choice() {
    let source = "#D: {common: 3\n{mode: 1} |\n{mode: 2}}";
    let pair = json!({"kind":"packageRecord", "fields":[
        {"name":"common", "value":integer(3)}
    ], "embeddedChoice":[
        {"kind":"packageRecord", "fields":[{"name":"mode", "value":integer(1)}]},
        {"kind":"packageRecord", "fields":[{"name":"mode", "value":integer(2)}]}
    ]});
    check(source, vec![("#D", pair)], 8);
    for source in [
        "#D: {{mode: 1}}",
        "#D: {{mode: 1} || {mode: 2}}",
        "#D: {{mode: 1} | 2}",
        "#D: {{mode: 1} | {mode: 2} | {mode: 3}}",
        "#D: {{mode: 1} | {mode: 2}, {mode: 3} | {mode: 4}}",
    ] {
        reject(source);
    }
}

#[test]
fn package_list_sum_requires_an_enabled_alias_and_charges_the_argument() {
    let source = "total: totals.Sum([9, 2])";
    let tree = json!({"formatVersion":1,"entry":record(vec![("total", json!({
        "kind":"packageListSum", "alias":"totals", "operand":{
            "kind":"listExpression", "elements":[integer(9), integer(2)]
        }
    }))])});
    for interpreted in [false, true] {
        let parse = |text, aliases: &[&str]| {
            parser::parse_package_fields_with_list(text, VET, aliases, interpreted)
        };
        assert_eq!(parse(source, &["totals"]).expect(source), (tree.clone(), 5));
        assert!(parse(source, &[]).is_err());
        assert!(parse("x: totals.SumExtra([1])", &["totals"]).is_err());
    }
}

#[test]
fn bounded_let_binding_retains_name_offset_and_label_provenance() {
    check(
        "#Trip: {let End = nights + 1, \"nights\": int}",
        vec![(
            "#Trip",
            json!({"kind":"packageRecord", "fields":[
            {"name":"End", "value":{"kind":"packageLetOffset", "field":"nights", "offset":1}},
            {"name":"nights", "quoted":true, "value":{"kind":"intType"}}
        ], "quotedFields":["nights"]}),
        )],
        6,
    );
    for source in ["x: {let End = nights}", "x: {let End = nights + 1 + 2}"] {
        reject(source);
    }
}

#[test]
fn prefix_exclusion_is_distinct_from_not_and_infix_inequality() {
    let source = r#"x: !="\u0061""#;
    check(
        source,
        vec![("x", json!({"kind":"packageStringExclusion","value":"a"}))],
        2,
    );
    assert!(parser::parse_file(source, NORMAL).is_err());
    assert!(parser::parse_vet_fields_file(source, VET).is_err());
    for source in ["x: !=1", "x: !=", "x: ! =\"a\""] {
        reject(source);
    }
    for source in ["x: !true", "x: 1 != 2"] {
        let expected = parser::parse_counted_fields_file(source, NORMAL).expect(source);
        for result in routes(source) {
            assert_eq!(result.expect(source), expected);
        }
    }
}

#[test]
fn local_reference_is_a_package_only_atom() {
    check(
        "x: #Activity",
        vec![("x", json!({"kind":"localDefinition","name":"#Activity"}))],
        2,
    );
    for source in ["x: #", "x: # Activity", "x: #Activity."] {
        reject(source);
    }
    assert!(parser::parse_file("x: #Activity", NORMAL).is_err());
    assert!(parser::parse_vet_fields_file("x: #Activity", VET).is_err());
}

#[test]
fn package_profile_can_select_typed_list_control() {
    let source = "#Room: {slots: [1, ...int]}";
    let expected = json!({"formatVersion":1,"entry":record(vec![("#Room", json!({
        "kind":"packageRecord","fields":[{"name":"slots","value":{
            "kind":"typedListExpression","elements":[integer(1)],"tail":{"kind":"intType"}
        }}]
    }))])});
    for parse in [
        parser::parse_package_fields_file,
        parser::parse_package_fields_file_interpreted,
    ] {
        assert_eq!(
            parse(source, VET).expect("typed package record"),
            (expected.clone(), 5)
        );
        assert!(parse(source, NORMAL).is_err());
    }
    assert!(parser::parse_file("x: [1, ...int]", VET).is_err());
}

#[test]
fn bare_records_preserve_closure_provenance_and_charges() {
    let source = "x: p.#Room & {\r\n n: 2 // trivia\r\n \"tag\": true,\r\n}\n";
    check(
        source,
        vec![(
            "x",
            binary(
                "unify",
                imported("p", "#Room"),
                json!({
                    "kind":"packageRecord", "fields":[
                        {"name":"n", "value":integer(2)},
                        {"name":"tag", "quoted":true, "value":{"kind":"true"}}
                    ]
                }),
            ),
        )],
        6,
    );
    for malformed in [
        "x: {a: 1 b: 2}",
        "x: {a: 1\r b: 2}",
        "x: {a?: 1}",
        "x: {a: 1",
    ] {
        reject(malformed);
    }
    assert!(parser::parse_file("x: {a: 1}", NORMAL).is_err());
    assert!(parser::parse_vet_fields_file("x: {a: 1}", VET).is_err());
}

#[test]
fn marked_string_is_package_only_and_preserves_multiplication() {
    check(
        "x: *\"USD\" | p.#Currency",
        vec![(
            "x",
            binary(
                "packageDisjunction",
                json!({"kind":"packagePreferredString","value":"USD"}),
                imported("p", "#Currency"),
            ),
        )],
        4,
    );
    assert!(parser::parse_file("x: *\"USD\"", NORMAL).is_err());
    assert!(parser::parse_vet_fields_file("x: *\"USD\"", VET).is_err());
    check(
        "x: 2*3",
        vec![("x", binary("multiply", integer(2), integer(3)))],
        4,
    );
    reject("x: * \"USD\"");
}

#[test]
fn single_pipe_is_package_only_and_does_not_change_logical_or() {
    let text = |value| json!({"kind":"string","value":value});
    let source = "#Currency: \"USD\" | \"EUR\"";
    check(
        source,
        vec![(
            "#Currency",
            binary("packageDisjunction", text("USD"), text("EUR")),
        )],
        4,
    );
    assert!(parser::parse_file("x: \"USD\" | \"EUR\"", NORMAL).is_err());
    assert!(parser::parse_vet_fields_file("x: \"USD\" | \"EUR\"", VET).is_err());
    check(
        "x: true || false",
        vec![(
            "x",
            binary("logicalOr", json!({"kind":"true"}), json!({"kind":"false"})),
        )],
        4,
    );
    reject("#Currency: \"USD\" |");
}

#[test]
fn complete_definition_and_import_trees_and_charges() {
    check(
        "#NightlyRate:int & >=0 & <=500",
        vec![(
            "#NightlyRate",
            binary(
                "unify",
                binary(
                    "unify",
                    json!({"kind":"intType"}),
                    json!({"kind":"lowerBound","value":0}),
                ),
                json!({"kind":"upperBound","value":500}),
            ),
        )],
        6,
    );
    check(
        "// header λ\r\n#Rate: int\nrate: policy.#NightlyRate & 42\nother: 7 & policy.#NightlyRate // tail",
        vec![
            ("#Rate", json!({"kind":"intType"})),
            (
                "rate",
                binary("unify", imported("policy", "#NightlyRate"), integer(42)),
            ),
            (
                "other",
                binary("unify", integer(7), imported("policy", "#NightlyRate")),
            ),
        ],
        8,
    );
    check(
        "A_1: Alias_2.#N_3\n#A_1: true\nfalse: null\nif: \"yes\"\ndiv: -9223372036854775808",
        vec![
            ("A_1", imported("Alias_2", "#N_3")),
            ("#A_1", json!({"kind":"true"})),
            ("false", json!({"kind":"null"})),
            ("if", json!({"kind":"string","value":"yes"})),
            ("div", integer(i64::MIN)),
        ],
        6,
    );
    // Names are syntax only: no import lookup, definition evaluation or rewriting.
    check(
        "x: absent.#Missing",
        vec![("x", imported("absent", "#Missing"))],
        2,
    );
}

#[test]
fn package_atoms_propagate_through_nested_expression_frames() {
    check(
        "#D: [p.#D,(q.#E & 2)]\nx: close({\"#D\":p.#D,\"n\":len([p.#D])})\ny: and([p.#D,3])",
        vec![
            (
                "#D",
                json!({"kind":"listExpression","elements":[
                    imported("p", "#D"), binary("unify", imported("q", "#E"), integer(2))
                ]}),
            ),
            (
                "x",
                record(vec![
                    ("#D", imported("p", "#D")),
                    (
                        "n",
                        json!({"kind":"length","operand":{
                            "kind":"listExpression","elements":[imported("p", "#D")]
                        }}),
                    ),
                ]),
            ),
            (
                "y",
                json!({"kind":"conjunction","operands":[imported("p", "#D"),integer(3)]}),
            ),
        ],
        14,
    );
    check(
        "x: -(p.#D)\ny: [p.#D][0]\nz: close({\"v\":p.#D}).v",
        vec![
            ("x", json!({"kind":"negate","operand":imported("p", "#D")})),
            (
                "y",
                binary(
                    "index",
                    json!({"kind":"listExpression","elements":[imported("p", "#D")]}),
                    integer(0),
                ),
            ),
            (
                "z",
                json!({"kind":"select","operand":record(vec![("v", imported("p", "#D"))]),"label":"v"}),
            ),
        ],
        10,
    );
    check(
        "x: (p.#D)\nmod: 1+p.#D*2\n#Next: q.#E",
        vec![
            ("x", imported("p", "#D")),
            (
                "mod",
                binary(
                    "add",
                    integer(1),
                    binary("multiply", imported("p", "#D"), integer(2)),
                ),
            ),
            ("#Next", imported("q", "#E")),
        ],
        8,
    );
}

#[test]
fn contiguous_ascii_tokens_only_and_no_malformed_retry() {
    for source in [
        "",
        "// no fields",
        "p.#D",
        "1",
        "package p\nx:1",
        "import \"p\"\nx:1",
        "#:1",
        "#1D:1",
        "##D:1",
        "#_D:1",
        "#Déf:1",
        "_hidden:1",
        "café:1",
        "\"#D\":1",
        "#D?:1",
        "#D!:1",
        "#D\n:1",
        "#D // comment\n:1",
        "#D:",
        "#D:1\nx:",
        "x:D",
        "x:p.D",
        "x:p.#",
        "x:p.##D",
        "x:p.#1D",
        "x:p.#_D",
        "x:_p.#D",
        "x:1p.#D",
        "x:pé.#D",
        "x:p.#Déf",
        "x:p .#D",
        "x:p. #D",
        "x:p . #D",
        "x:p.\n#D",
        "x:p.// c\n#D",
        "x:p.# D",
        "x:p.#\nD",
        "x:p.#D junk",
        "x:p.#D#E",
        "x:p.#D:1",
        "x:p.#D\ny:q.#",
        "x:p.#D,y:1",
        "x:p.#D;y:1",
        "x:p.#D y:1",
        "x:p.#D\ry:1",
        "x:p.#D\n+2",
        "x:(p.#D\n&2)",
        "x:[p.#D\n,2]",
        "#D:1\n#D:2",
        "#D:1\n#D:",
        "x:p.#D\nx:2",
        "x:{#D:1}",
        "x:close({#D:1})",
        "x:[...int]",
        "x:p.#D\n//bad\0",
    ] {
        reject(source);
    }
}

#[test]
fn package_profile_is_separate_from_ordinary_and_vet_profiles() {
    for grammar in [NORMAL, VET] {
        for source in ["#D:1", "x:p.#D", "x:[p.#D]", "x:close({\"v\":p.#D})"] {
            for result in [
                parser::parse(source, grammar),
                parser::parse_file(source, grammar),
                parser::parse_file_interpreted(source, grammar),
                parser::parse_fields_file(source, grammar),
                parser::parse_vet_fields_file(source, grammar),
                parser::parse_vet_fields_file_interpreted(source, grammar),
            ] {
                assert!(result.is_err(), "profile leaked: {source:?}");
            }
        }
        assert!(parser::parse_fields_file("x:[...int]", grammar).is_err());
    }
    // The package route still emits ordinary records; quoted names stay ordinary.
    check(
        "x:close({\"#D\":1})",
        vec![("x", record(vec![("#D", integer(1))]))],
        3,
    );
    for source in ["a:1\nb:2+3", "x:[1,2]", "x:close({\"a\":1})"] {
        let expected = parser::parse_counted_fields_file(source, NORMAL).expect(source);
        for result in routes(source) {
            assert_eq!(result.expect(source), expected, "{source:?}");
        }
    }
}

#[test]
fn exact_shared_node_budget_counts_import_atoms_and_file_root() {
    for (count, succeeds) in [(63, true), (64, false)] {
        let source = (0..count)
            .map(|i| format!("#D{i}:p.#D"))
            .collect::<Vec<_>>()
            .join("\n");
        for result in routes(&source) {
            if succeeds {
                let (tree, nodes) = result.expect("root plus 63 atoms");
                assert_eq!(nodes, 64);
                let expected = (0..count)
                    .map(|i| json!({"name":format!("#D{i}"),"value":imported("p", "#D")}))
                    .collect::<Vec<_>>();
                assert_eq!(
                    tree,
                    json!({"formatVersion":1,"entry":{"kind":"recordExpression","fields":expected}})
                );
            } else {
                assert!(
                    result
                        .expect_err("root is charged")
                        .to_string()
                        .contains("expression exceeds 64 nodes")
                );
            }
        }
    }
    // List and root are both charged; grouping around atoms is not.
    for (count, succeeds) in [(62, true), (63, false)] {
        let source = format!("x:[{}]", vec!["(p.#D)"; count].join(","));
        for result in routes(&source) {
            if succeeds {
                let (tree, nodes) = result.expect("root plus list plus 62 atoms");
                assert_eq!(nodes, 64);
                assert_eq!(
                    tree,
                    json!({"formatVersion":1,"entry":record(vec![("x",json!({"kind":"listExpression","elements":vec![imported("p", "#D"); count]}))])})
                );
            } else {
                assert!(
                    result
                        .expect_err("list is charged")
                        .to_string()
                        .contains("expression exceeds 64 nodes")
                );
            }
        }
    }
    // Neither fields nor nested expression callbacks may reset the ledger.
    let rhs = vec!["p.#D"; 17].join("&");
    for result in routes(&format!("#A:{rhs}\nb:{rhs}")) {
        assert!(
            result
                .expect_err("cumulative nodes")
                .to_string()
                .contains("expression exceeds 64 nodes")
        );
    }
    for result in routes(&format!("x:{}p.#D{}", "(".repeat(33), ")".repeat(33))) {
        assert!(
            result
                .expect_err("shared depth")
                .to_string()
                .contains("expression exceeds 32 parsing levels")
        );
    }
}
