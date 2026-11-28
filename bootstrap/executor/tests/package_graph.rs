#![cfg(feature = "source")]

use bootstrap_executor::package_graph::{Graph, Target, resolve};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};

const MODULE: &str = "module: \"example.org/graph@v0\"\nlanguage: version: \"v0.14.0\"\n";

struct Temp(PathBuf);
impl Temp {
    fn new() -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let path = std::env::temp_dir().join(format!(
            "cuestacean-graph-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&path).expect("create isolated fixture");
        let temp = Self(path);
        temp.put("cue.mod/module.cue", MODULE);
        temp
    }

    fn put(&self, path: &str, text: impl AsRef<[u8]>) {
        let path = self.0.join(path);
        fs::create_dir_all(path.parent().expect("fixture parent")).expect("create parent");
        fs::write(path, text).expect("write fixture");
    }

    fn graph(&self, target: &str) -> Graph {
        resolve(&self.0, Path::new(target)).expect("resolve fixture graph")
    }

    fn rejects(&self, target: &str) {
        let error = match resolve(&self.0, Path::new(target)) {
            Ok(_) => panic!("unexpectedly resolved {target}"),
            Err(error) => error,
        };
        assert!(
            !error.to_string().is_empty(),
            "diagnostic must not be empty"
        );
    }
}
impl Drop for Temp {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn bindings(graph: &Graph, package: usize, file: usize) -> Vec<(String, Option<usize>)> {
    graph.packages[package].imports[file]
        .iter()
        .map(|binding| {
            let id = match &binding.target {
                Target::Local(id) => Some(*id),
                Target::List => None,
            };
            (binding.alias.clone(), id)
        })
        .collect()
}

fn edges(graph: &Graph, package: usize, file: usize, expected: &[(&str, Option<usize>)]) {
    assert_eq!(
        bindings(graph, package, file),
        expected
            .iter()
            .map(|(alias, target)| ((*alias).to_owned(), *target))
            .collect::<Vec<_>>()
    );
}

fn directories(graph: &Graph, root: &Path) -> Vec<PathBuf> {
    graph
        .packages
        .iter()
        .map(|package| {
            package
                .prepared
                .package_dir
                .strip_prefix(root)
                .expect("local package")
                .to_owned()
        })
        .collect()
}

fn assert_original_buffers(graph: &Graph) {
    for package in &graph.packages {
        assert_eq!(package.imports.len(), package.prepared.files.len());
        for file in &package.prepared.files {
            assert_eq!(
                file.source.text.as_bytes(),
                fs::read(&file.source.path).expect("original fixture")
            );
            assert!(file.source.text.is_char_boundary(file.header.body_offset));
        }
        let module = &package.prepared.module_source;
        assert_eq!(
            module.text.as_bytes(),
            fs::read(&module.path).expect("module")
        );
    }
}

#[test]
fn vacation_shape_preserves_siblings_origins_and_root_cwd_identity() {
    let t = Temp::new();
    t.put(
        "cue.mod/module.cue",
        "module: \"example.org/vacation-planner@v0\"\nlanguage: version: \"v0.14.0\"\n",
    );
    t.put("examples/city/trip.cue", "package city\nimport \"example.org/vacation-planner/planner\"\nvacation: planner.#Vacation & {name: \"Museum weekend\"}\n");
    t.put(
        "examples/city/activities.cue",
        "package city\nvacation: activities: [{day: 2, title: \"City museum\", cents: 4000}]\n",
    );
    t.put("examples/coast/trip.cue", "package coast\nimport \"example.org/vacation-planner/planner\"\nvacation: planner.#Vacation & {currency: \"EUR\"}\n");
    t.put("planner/schema.cue", "package planner\nimport (\n\"list\"\n\"example.org/vacation-planner/platform\"\n)\n#Vacation: {total: list.Sum([1, 2]), currency: platform.#Currency}\n");
    t.put(
        "platform/schema.cue",
        "package platform\n#Currency: \"USD\" | \"EUR\"\n",
    );
    // No package inventory for list, and no parsing/evaluation of these bodies.
    let root = t.graph("examples/city");
    let cwd = resolve(&t.0.join("examples/city"), Path::new(".")).expect("cwd graph");
    let expected = ["examples/city", "planner", "platform"].map(PathBuf::from);
    assert_eq!(directories(&root, &t.0), expected);
    assert_eq!(directories(&cwd, &t.0), expected);
    edges(&root, 0, 0, &[]);
    edges(&root, 0, 1, &[("planner", Some(1))]);
    edges(&root, 1, 0, &[("list", None), ("platform", Some(2))]);
    edges(&root, 2, 0, &[]);
    for (left, right) in root.packages.iter().zip(&cwd.packages) {
        assert_eq!(left.prepared.module_root, t.0);
        assert_eq!(left.prepared.package_dir, right.prepared.package_dir);
        assert_eq!(left.prepared.module.path, "example.org/vacation-planner");
        assert_eq!(left.prepared.files.len(), right.prepared.files.len());
        for (a, b) in left.prepared.files.iter().zip(&right.prepared.files) {
            assert_eq!(a.source, b.source);
            assert_eq!(a.header.body_offset, b.header.body_offset);
        }
    }
    for p in 0..root.packages.len() {
        for f in 0..root.packages[p].imports.len() {
            assert_eq!(bindings(&root, p, f), bindings(&cwd, p, f));
        }
    }
    assert!(
        root.packages[0].prepared.files[0]
            .source
            .path
            .ends_with("activities.cue")
    );
    assert_original_buffers(&root);
    let coast = t.graph("examples/coast");
    assert_eq!(
        directories(&coast, &t.0),
        ["examples/coast", "planner", "platform"].map(PathBuf::from)
    );
}

#[test]
fn dfs_discovery_diamond_dedup_and_aliases_are_per_file() {
    let t = Temp::new();
    // Deliberately create z before a. Sorted filenames and header order, not
    // directory entry order or path sorting, determine depth-first discovery.
    t.put(
        "app/z.cue",
        "package app\nimport same \"example.org/graph/a\"\n",
    );
    t.put("app/a.cue", "package app\nimport (same \"example.org/graph/z\"\nagain \"example.org/graph/z\"\nbuiltin \"list\"\n)\n");
    t.put(
        "z/z.cue",
        "package z\nimport shared \"example.org/graph/shared\"\n",
    );
    t.put(
        "a/a.cue",
        "package a\nimport shared \"example.org/graph/shared\"\n",
    );
    t.put(
        "shared/s.cue",
        "package shared\nopaque: *1 | int\n\0malformed body {\nimport \"denied.invalid/body\"\n",
    );
    // Even a directory literally named list cannot shadow the builtin identity.
    t.put("list/l.cue", "not a valid package header");
    let graph = t.graph("app");
    assert_eq!(
        directories(&graph, &t.0),
        ["app", "z", "shared", "a"].map(PathBuf::from)
    );
    edges(
        &graph,
        0,
        0,
        &[("same", Some(1)), ("again", Some(1)), ("builtin", None)],
    );
    edges(&graph, 0, 1, &[("same", Some(3))]);
    edges(&graph, 1, 0, &[("shared", Some(2))]);
    edges(&graph, 2, 0, &[]);
    edges(&graph, 3, 0, &[("shared", Some(2))]);
    assert_original_buffers(&graph);
}

#[test]
fn exact_module_import_resolves_module_root_not_a_prefix_directory() {
    let t = Temp::new();
    t.put("root.cue", "package graph\nanswer: 42\n");
    t.put(
        "app/app.cue",
        "package app\nimport renamed \"example.org/graph\"\n",
    );
    let graph = t.graph("app");
    assert_eq!(
        directories(&graph, &t.0),
        [PathBuf::from("app"), PathBuf::new()]
    );
    edges(&graph, 0, 0, &[("renamed", Some(1))]);
}

#[test]
fn rejects_self_and_multihop_cycles_including_exact_module_backedge() {
    for (a, b) in [
        ("example.org/graph/a", None),
        ("example.org/graph/b", Some("example.org/graph/a")),
    ] {
        let t = Temp::new();
        t.put("a/a.cue", format!("package a\nimport x \"{a}\"\n"));
        if let Some(b) = b {
            t.put("b/b.cue", format!("package b\nimport x \"{b}\"\n"));
        }
        t.rejects("a");
    }
    let t = Temp::new();
    t.put(
        "root.cue",
        "package graph\nimport \"example.org/graph/a\"\n",
    );
    t.put("a/a.cue", "package a\nimport \"example.org/graph\"\n");
    t.rejects(".");
}

#[test]
fn denies_external_prefix_lookalikes_missing_and_reserved_subtrees() {
    for path in [
        "example.org/graphical/a",
        "example.org/graph.v2/a",
        "example.org/other/a",
        "strings",
        "list/sub",
        "example.org/graph/missing",
        "example.org/graph/cue.mod",
        "example.org/graph/cue.mod/pkg/a",
    ] {
        let t = Temp::new();
        t.put("app/a.cue", format!("package app\nimport x \"{path}\"\n"));
        // Decoy packages make a prefix-only or filesystem fallback observable.
        for dir in ["ical/a", ".v2/a", "example.org/other/a"] {
            t.put(&format!("{dir}/a.cue"), "package a\n");
        }
        t.put("strings/s.cue", "package strings\n");
        t.put("list/sub/s.cue", "package sub\n");
        // Reserved imports must fail even if an ordinary visible source exists.
        t.put("cue.mod/p.cue", "package metadata\n");
        t.put("cue.mod/pkg/a/a.cue", "package a\n");
        t.rejects("app");
    }
}

#[test]
fn imported_names_must_match_basename_even_with_explicit_alias() {
    for import in ["\"example.org/graph/a\"", "other \"example.org/graph/a\""] {
        let t = Temp::new();
        t.put("app/a.cue", format!("package app\nimport {import}\n"));
        t.put("a/a.cue", "package wrong\n");
        t.rejects("app");
    }
    let t = Temp::new();
    t.put(
        "app/a.cue",
        "package app\nimport renamed \"example.org/graph\"\n",
    );
    t.put("root.cue", "package wrong\n");
    t.rejects("app");
}

#[test]
fn nested_modules_and_invalid_imported_headers_are_not_silently_skipped() {
    for bad in ["nested", "mixed", "header", "empty"] {
        let t = Temp::new();
        t.put(
            "app/a.cue",
            "package app\nimport \"example.org/graph/dep\"\n",
        );
        t.put("dep/a.cue", "package dep\n");
        match bad {
            "nested" => t.put("dep/cue.mod/module.cue", MODULE),
            "mixed" => t.put("dep/b.cue", "package other\n"),
            "header" => t.put("dep/b.cue", "package dep\nimport (\n"),
            "empty" => fs::remove_file(t.0.join("dep/a.cue")).expect("empty package"),
            _ => unreachable!(),
        }
        t.rejects("app");
    }
    let t = Temp::new();
    t.put(
        "app/a.cue",
        "package app\nimport \"example.org/graph/vendor/dep\"\n",
    );
    t.put("vendor/cue.mod/module.cue", MODULE);
    t.put("vendor/dep/a.cue", "package dep\n");
    t.rejects("app");
}

#[cfg(unix)]
#[test]
fn imported_directory_symlinks_are_rejected_even_inside_same_module() {
    use std::os::unix::fs::symlink;
    for intermediate in [false, true] {
        let t = Temp::new();
        let (link, destination, import) = if intermediate {
            ("linked", "real", "example.org/graph/linked/dep")
        } else {
            ("dep", "real/dep", "example.org/graph/dep")
        };
        t.put("real/dep/a.cue", "package dep\n");
        t.put("app/a.cue", format!("package app\nimport \"{import}\"\n"));
        symlink(t.0.join(destination), t.0.join(link)).expect("link imported directory");
        t.rejects("app");
    }
    let t = Temp::new();
    let outside = Temp::new();
    outside.put("dep/a.cue", "package dep\n");
    t.put(
        "app/a.cue",
        "package app\nimport \"example.org/graph/dep\"\n",
    );
    symlink(outside.0.join("dep"), t.0.join("dep")).expect("outside link");
    t.rejects("app");
}

#[test]
fn package_cap_counts_unique_packages_including_root() {
    let t = Temp::new();
    for i in 0..32 {
        let import = if i == 31 {
            String::new()
        } else {
            format!("import \"example.org/graph/p{}\"\n", i + 1)
        };
        t.put(&format!("p{i}/p.cue"), format!("package p{i}\n{import}"));
    }
    t.put(
        "p0/z.cue",
        "package p0\nimport again \"example.org/graph/p1\"\n",
    );
    let graph = t.graph("p0");
    assert_eq!(graph.packages.len(), 32);
    edges(&graph, 0, 1, &[("again", Some(1))]);
    for i in 0..31 {
        edges(&graph, i, 0, &[(&format!("p{}", i + 1), Some(i + 1))]);
    }
    t.put(
        "p31/p.cue",
        "package p31\nimport \"example.org/graph/p32\"\n",
    );
    t.put("p32/p.cue", "package p32\n");
    t.rejects("p0");
}

fn list_imports(count: usize) -> String {
    let mut source = String::from("package app\nimport (\n");
    for i in 0..count {
        source.push_str(&format!("a{i} \"list\"\n"));
    }
    source.push_str(")\n");
    source
}

#[test]
fn aggregate_import_cap_charges_specs_not_unique_targets() {
    let t = Temp::new();
    for i in 0..4 {
        t.put(&format!("app/{i}.cue"), list_imports(256));
    }
    let graph = t.graph("app");
    assert_eq!(graph.packages.len(), 1);
    assert_eq!(
        graph.packages[0]
            .imports
            .iter()
            .map(Vec::len)
            .sum::<usize>(),
        1024
    );
    t.put("app/4.cue", list_imports(1));
    t.rejects("app");
}

#[test]
fn aggregate_import_cap_is_shared_across_packages() {
    let t = Temp::new();
    // 256 root specs plus three sibling files with 256 each in the dependency.
    let mut root = list_imports(255);
    root.push_str("import \"example.org/graph/dep\"\n");
    t.put("app/a.cue", root);
    for i in 0..3 {
        t.put(
            &format!("dep/{i}.cue"),
            list_imports(256).replacen("package app", "package dep", 1),
        );
    }
    let graph = t.graph("app");
    assert_eq!(graph.packages.len(), 2);
    t.put("dep/z.cue", "package dep\nimport \"list\"\n");
    t.rejects("app");
}

#[test]
fn aggregate_prepared_bytes_exact_limit_and_one_over() {
    let t = Temp::new();
    // Each prepared package owns a module buffer as well as its source buffers.
    // Keep every package below 8 MiB and every file at or below 1 MiB; only the
    // graph-wide 16 MiB guard can reject the final extra byte.
    const CAP: usize = 16 * 1024 * 1024;
    const FILE: usize = 1024 * 1024;
    let mut remaining = CAP - 3 * MODULE.len();
    for (dir, next) in [("a", Some("b")), ("b", Some("c")), ("c", None)] {
        let prefix = match next {
            Some(next) => format!("package {dir}\nimport \"example.org/graph/{next}\"\nx: "),
            None => format!("package {dir}\nx: "),
        };
        for i in 0..6 {
            if remaining == 0 {
                break;
            }
            let size = remaining.min(FILE);
            assert!(size >= prefix.len());
            let text = format!("{prefix}{}", "x".repeat(size - prefix.len()));
            t.put(&format!("{dir}/{i}.cue"), text);
            remaining -= size;
        }
    }
    assert_eq!(remaining, 0);
    let graph = t.graph("a");
    assert_eq!(graph.packages.len(), 3);
    let bytes: usize = graph
        .packages
        .iter()
        .map(|p| {
            p.prepared.module_source.text.len()
                + p.prepared
                    .files
                    .iter()
                    .map(|f| f.source.text.len())
                    .sum::<usize>()
        })
        .sum();
    assert_eq!(bytes, CAP);
    let last = t.0.join("c/3.cue");
    let mut text = fs::read(&last).expect("last partial file");
    assert!(text.len() < FILE);
    text.push(b'x');
    fs::write(last, text).expect("one byte over graph cap");
    t.rejects("a");
}
