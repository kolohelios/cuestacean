#![cfg(feature = "source")]

use bootstrap_executor::package_headers::{
    MAX_HEADER_BYTES, MAX_IMPORTS, parse_header, parse_module,
};

fn header(source: &str, package: &str, imports: &[(&str, &str)], body: &str) {
    let parsed = parse_header(source).expect(source);
    assert_eq!(parsed.package, package, "{source:?}");
    let actual: Vec<_> = parsed
        .imports
        .iter()
        .map(|import| (import.alias.as_str(), import.path.as_str()))
        .collect();
    assert_eq!(actual, imports, "{source:?}");
    // Independent suffix and offset answers: never normalize or rewrite the body.
    assert_eq!(parsed.body_offset, source.len() - body.len(), "{source:?}");
    assert_eq!(&source.as_bytes()[parsed.body_offset..], body.as_bytes());
}

#[test]
fn vacation_declarations_have_independent_exact_answers() {
    // Inline declarations match the original vacation module. Do not include
    // infra fixtures: the Nix executor source cut intentionally excludes them.
    let module = parse_module(
        "module: \"example.org/vacation-planner@v0\"\nlanguage: version: \"v0.14.0\"\n",
    )
    .expect("vacation module");
    assert_eq!(module.path, "example.org/vacation-planner");
    assert_eq!(module.major, 0);
    assert_eq!(module.language, "v0.14.0");
    header(
        "package platform\n\n#Currency:    \"USD\" | \"EUR\"\n",
        "platform",
        &[],
        "#Currency:    \"USD\" | \"EUR\"\n",
    );
    header(
        "package planner\n\nimport (\n    \"list\"\n    \"example.org/vacation-planner/platform\"\n)\n\n#Lodging: {\n    name: string & !=\"\"\n}\n",
        "planner",
        &[
            ("list", "list"),
            ("platform", "example.org/vacation-planner/platform"),
        ],
        "#Lodging: {\n    name: string & !=\"\"\n}\n",
    );
    for package in ["city", "coast"] {
        let body = "vacation: planner.#Vacation & {\n    name: \"unchanged\"\n}\n";
        header(
            &format!(
                "package {package}\n\nimport \"example.org/vacation-planner/planner\"\n\n{body}"
            ),
            package,
            &[("planner", "example.org/vacation-planner/planner")],
            body,
        );
    }
    header(
        "package city\n\nvacation: activities: [{day: 2, title: \"City museum\", cents: 4000}]\n",
        "city",
        &[],
        "vacation: activities: [{day: 2, title: \"City museum\", cents: 4000}]\n",
    );
}

#[test]
fn metadata_orders_braces_versions_and_comments() {
    for source in [
        "module: \"example.org/p@v12\"\nlanguage: version: \"v0.16.1\"",
        "language: {version: \"v0.16.1\"}, module: \"example.org/p@v12\",",
        "//λ\r\nlanguage: { // v\nversion: \"v0.16.1\"\n}\r\nmodule: \"example.org/p@v12\" //tail",
    ] {
        let parsed = parse_module(source).expect(source);
        assert_eq!(parsed.path, "example.org/p");
        assert_eq!(parsed.major, 12);
        assert_eq!(parsed.language, "v0.16.1");
    }
    let parsed = parse_module("module: \"x@v4294967295\"\nlanguage: version: \"v0.14.0\"")
        .expect("module path major is independent of language");
    assert_eq!(parsed.major, u32::MAX);
    assert_eq!(parsed.language, "v0.14.0");
}

#[test]
fn module_language_ceiling_compares_numeric_components() {
    for version in ["v0.9.99", "v0.15.4294967295", "v0.16.0", "v0.16.1"] {
        let source = format!("module: \"x@v0\"\nlanguage: version: \"{version}\"");
        assert_eq!(
            parse_module(&source).expect("supported language").language,
            version
        );
    }
    for version in ["v0.16.2", "v0.17.0", "v1.0.0", "v4294967295.0.0"] {
        let source = format!("module: \"x@v0\"\nlanguage: version: \"{version}\"");
        let error = parse_module(&source)
            .expect_err("newer language")
            .to_string();
        assert!(
            error.ends_with(&format!(
                "unsupported module language version {version}; maximum supported is v0.16.1"
            )),
            "{error}"
        );
    }
}

#[test]
fn header_separators_aliases_and_empty_groups() {
    header("package p", "p", &[], "");
    header(" \t//λ\r\npackage p\r\n//tail\r", "p", &[], "");
    header(
        "package P_2\r\nimport ()\r\nimport (a \"example.org/x-y\",\r\n\"list\",)\r\nimport q \"example.org/r.v1\"\r\nanswer: 42\r\n",
        "P_2",
        &[
            ("a", "example.org/x-y"),
            ("list", "list"),
            ("q", "example.org/r.v1"),
        ],
        "answer: 42\r\n",
    );
    header(
        "package p //λ\nimport // path\n \"list\" //tail\n//body comment\n#X: 1",
        "p",
        &[("list", "list")],
        "#X: 1",
    );
    // CR alone does not terminate // comments.
    header("package p\n// ignored\rimport \"list\"", "p", &[], "");
}

#[test]
fn opaque_body_is_not_validated_rewritten_or_searched() {
    for body in [
        "#Definition: { x: *1 | int }\n",
        "imported: 1\npackage p\nimport \"list\"",
        "packageName: 1",
        "import_thing: 1",
        "café: \"🦀\"\r\n",
        "\0malformed { /* body */ \u{feff}",
        "\"unterminated",
    ] {
        header(&format!("//🦀\r\npackage p\r\n\t{body}"), "p", &[], body);
        header(
            &format!("package p\nimport \"list\"\n{body}"),
            "p",
            &[("list", "list")],
            body,
        );
    }
    for stem in ["x", "imported", "packageName"] {
        let body = stem.repeat(MAX_HEADER_BYTES * 2);
        header(&format!("package p\n{body}"), "p", &[], &body);
    }
}

#[test]
fn unsupported_header_forms_are_not_claimed_to_be_invalid_cue() {
    // Some are valid CUE outside this deliberately conservative declaration
    // profile (Unicode/hidden names and escaped paths). Pinned Go rejects block
    // comments and dot aliases; do not label every exclusion valid upstream.
    for source in [
        "package café\n",
        "package _p\n",
        "package _\n",
        "package #P\n",
        "package p;\nx:1",
        "/*comment*/ package p\n",
        "@tag()\npackage p\n",
        "package p\nimport _ \"list\"\n",
        "package p\nimport . \"list\"\n",
        "package p\nimport \"example.org/p:q\"\n",
        "package p\nimport \"example.org/p@v0\"\n",
        "package p\nimport \"l\\u0069st\"\n",
        "package p\nimport \"example.org/x-y\"\n",
    ] {
        assert!(parse_header(source).is_err(), "outside profile: {source:?}");
    }
}

#[test]
fn malformed_headers_duplicates_and_consumed_comment_errors() {
    for source in [
        "",
        "//only",
        "x:1",
        "package",
        "package 1p\n",
        "package if\n",
        "package p x:1",
        "package p\rimport \"list\"",
        "package p\npackage q\n",
        "package p\nimport",
        "package p\nimport (",
        "package p\nimport 42\n",
        "package p\nimport \"list\" x:1",
        "package p\nimport (\"a\" \"b\")\n",
        "package p\nimport (\"a\";\"b\")\n",
        "package p\nimport \"list\"\nimport \"list\"\n",
        "package p\nimport (a \"x\", a \"y\")\n",
        "package p\nimport \"list\"\nimport list \"x\"\n",
        "//bad\0\npackage p\n",
        "package p\n//bad\u{feff}\n",
    ] {
        let error = parse_header(source).expect_err(source);
        assert!(!error.to_string().is_empty(), "diagnostic: {source:?}");
    }
    // Error locations count bytes, not Unicode scalars in earlier trivia.
    let error = parse_header("//λ\0\npackage p\n").expect_err("NUL comment");
    assert!(error.to_string().contains("byte 4"), "{error}");
    for path in [
        "", "/a", "a/", "a//b", ".", "..", "a/../b", "a/./b", "a\\b", "a b", "a/-b", "a/b-", "é",
    ] {
        let source = format!("package p\nimport a \"{path}\"\n");
        assert!(parse_header(&source).is_err(), "path: {path:?}");
    }
}

#[test]
fn unversioned_domain_module_defaults_to_v0() {
    let parse = |module| {
        parse_module(&format!(
            "module: \"{module}\"\nlanguage: version: \"v0.9.0\""
        ))
    };
    let implicit = parse("mod.test/example").expect("implicit major");
    assert_eq!(implicit, parse("mod.test/example@v0").expect("explicit v0"));
    assert_ne!(implicit, parse("mod.test/example@v1").expect("explicit v1"));
    for path in [
        "plain/example",
        "mod.test/../example",
        "mod.test/example@1",
        "mod.test@example",
    ] {
        assert!(parse(path).is_err(), "{path}");
    }
}

#[test]
fn rejected_module_syntax_and_out_of_profile_metadata() {
    for source in [
        "",
        "module: \"x@v0\"",
        "language: version: \"v0.16.1\"",
        "{module: \"x@v0\", language: version: \"v0.16.1\"}",
        "module: \"x@v0\" language: version: \"v0.16.1\"",
        "module: \"x@v0\"; language: version: \"v0.16.1\"",
        "module: \"x@v0\"\nlanguage: version: \"v0.16.1\"\nextra: 1",
        "module: \"x@v0\"\nmodule: \"x@v0\"\nlanguage: version: \"v0.16.1\"",
        "module: \"x@v0\"\nlanguage: {version: \"v0.16.1\", version: \"v0.16.1\"}",
        "//bad\0\nmodule: \"x@v0\"\nlanguage: version: \"v0.16.1\"",
    ] {
        assert!(parse_module(source).is_err(), "metadata: {source:?}");
    }
    for module in [
        "x",
        "x@v",
        "x@v01",
        "x@v-1",
        "x@v4294967296",
        "x@v0.1",
        "x@v0@v1",
        "../x@v0",
        "/x@v0",
    ] {
        let source = format!("module: \"{module}\"\nlanguage: version: \"v0.16.1\"");
        assert!(parse_module(&source).is_err(), "module identity: {module}");
    }
    for version in [
        "1.2.3",
        "v1.2",
        "v01.2.3",
        "v1.02.3",
        "v1.2.03",
        "v1.2.3-rc.1",
        "v1.2.3+build",
        "v4294967296.0.0",
    ] {
        let source = format!("module: \"x@v0\"\nlanguage: version: \"{version}\"");
        let error = parse_module(&source)
            .expect_err("malformed language")
            .to_string();
        assert!(
            error.ends_with("expected canonical language vX.Y.Z"),
            "{version}: {error}"
        );
    }
}

#[test]
fn exact_byte_and_import_caps() {
    assert_eq!(MAX_HEADER_BYTES, 64 * 1024);
    assert_eq!(MAX_IMPORTS, 256);
    let prefix = "package p\n";
    let exact = format!("{prefix}{}", " ".repeat(MAX_HEADER_BYTES - prefix.len()));
    header(&exact, "p", &[], "");
    header(&format!("{exact}x:1"), "p", &[], "x:1");
    assert!(parse_header(&format!("{exact} ")).is_err());
    let comment = format!(
        "{prefix}//{}",
        "a".repeat(MAX_HEADER_BYTES - prefix.len() - 2)
    );
    header(&comment, "p", &[], "");
    assert!(parse_header(&format!("{comment}a")).is_err());
    assert!(parse_header(&format!("{}package p\n", " ".repeat(MAX_HEADER_BYTES))).is_err());

    let module = "module: \"x@v0\"\nlanguage: version: \"v0.16.1\"\n";
    let exact = format!("{module}{}", " ".repeat(MAX_HEADER_BYTES - module.len()));
    assert!(parse_module(&exact).is_ok());
    assert!(parse_module(&format!("{exact} ")).is_err());

    for grouped in [false, true] {
        for count in [MAX_IMPORTS, MAX_IMPORTS + 1] {
            let specs = (0..count)
                .map(|i| {
                    if grouped {
                        format!("a{i} \"list\"\n")
                    } else {
                        format!("import a{i} \"list\"\n")
                    }
                })
                .collect::<String>();
            let source = if grouped {
                format!("package p\nimport (\n{specs})\n")
            } else {
                format!("package p\n{specs}")
            };
            let result = parse_header(&source);
            if count == MAX_IMPORTS {
                let parsed = result.expect("exact import cap");
                assert_eq!(parsed.imports.len(), MAX_IMPORTS);
                assert_eq!(parsed.imports[255].alias, "a255");
                assert_eq!(parsed.imports[255].path, "list");
                assert_eq!(parsed.body_offset, source.len());
            } else {
                assert!(result.is_err(), "over import cap, grouped={grouped}");
            }
        }
    }
}
