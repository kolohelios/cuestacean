//! Resolve declarations into a bounded, local-only graph without parsing bodies.
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

use snafu::Snafu;

use crate::package_sources::{self, PreparedPackage};

const PACKAGES: usize = 32;
const IMPORTS: usize = 1024;
const BYTES: usize = 16 * 1024 * 1024;

#[derive(Debug)]
pub struct Graph {
    /// Index zero is the requested package. Other IDs follow depth-first discovery.
    pub packages: Vec<Package>,
}

#[derive(Debug)]
pub struct Package {
    pub prepared: PreparedPackage,
    /// One binding list per source file, in declaration order.
    pub imports: Vec<Vec<Binding>>,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Binding {
    pub alias: String,
    pub target: Target,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Target {
    Local(usize),
    List,
}

#[derive(Debug, Snafu)]
pub enum Error {
    #[snafu(display("{source}"))]
    Entry { source: package_sources::Error },
    #[snafu(display("{}: import {import:?}: {source}", file.display()))]
    Load {
        file: PathBuf,
        import: String,
        source: package_sources::Error,
    },
    #[snafu(display("{}: import {import:?}: {reason}", file.display()))]
    Import {
        file: PathBuf,
        import: String,
        reason: &'static str,
    },
    #[snafu(display("package graph limit exceeded: {limit}"))]
    Limit { limit: &'static str },
}

struct Builder {
    graph: Graph,
    paths: BTreeMap<PathBuf, usize>,
    active: [bool; PACKAGES],
    imports: usize,
    bytes: usize,
}

impl Builder {
    fn visit(&mut self, prepared: PreparedPackage) -> Result<usize, Error> {
        let id = self.graph.packages.len();
        if id == PACKAGES {
            return Err(Error::Limit { limit: "packages" });
        }
        self.bytes += prepared.module_source.text.len()
            + prepared
                .files
                .iter()
                .map(|file| file.source.text.len())
                .sum::<usize>();
        if self.bytes > BYTES {
            return Err(Error::Limit {
                limit: "source bytes",
            });
        }
        self.paths.insert(prepared.package_dir.clone(), id);
        self.active[id] = true;
        self.imports += prepared
            .files
            .iter()
            .map(|file| file.header.imports.len())
            .sum::<usize>();
        if self.imports > IMPORTS {
            return Err(Error::Limit { limit: "imports" });
        }
        // Copy only the bounded declaration data needed during recursive discovery.
        let imports: Vec<_> = prepared
            .files
            .iter()
            .map(|file| {
                (
                    file.source.path.clone(),
                    file.header
                        .imports
                        .iter()
                        .map(|entry| (entry.alias.clone(), entry.path.clone()))
                        .collect::<Vec<_>>(),
                )
            })
            .collect();
        self.graph.packages.push(Package {
            prepared,
            imports: Vec::new(),
        });
        let mut bindings = Vec::with_capacity(imports.len());
        for (path, file) in imports {
            let mut entries = Vec::with_capacity(file.len());
            for (alias, import) in file {
                let target = self.target(&path, &import)?;
                entries.push(Binding { alias, target });
            }
            bindings.push(entries);
        }
        self.graph.packages[id].imports = bindings;
        self.active[id] = false;
        Ok(id)
    }

    fn target(&mut self, file: &Path, import: &str) -> Result<Target, Error> {
        if import == "list" {
            return Ok(Target::List);
        }
        let fail = |reason| Error::Import {
            file: file.into(),
            import: import.into(),
            reason,
        };
        let root = &self.graph.packages[0].prepared;
        let module = &root.module.path;
        let tail = import
            .strip_prefix(module)
            .ok_or_else(|| fail("external import"))?;
        let relative = if tail.is_empty() {
            Path::new(".")
        } else {
            Path::new(
                tail.strip_prefix('/')
                    .ok_or_else(|| fail("external import"))?,
            )
        };
        if relative.starts_with("cue.mod") {
            return Err(fail("module metadata is not an importable package"));
        }
        let expected = if relative == Path::new(".") {
            root.module_root.clone()
        } else {
            root.module_root.join(relative)
        };
        let name = import
            .rsplit('/')
            .next()
            .ok_or_else(|| fail("missing package name"))?;
        let id = if let Some(&id) = self.paths.get(&expected) {
            id
        } else {
            if self.graph.packages.len() == PACKAGES {
                return Err(Error::Limit { limit: "packages" });
            }
            let prepared =
                package_sources::prepare(&root.module_root, relative).map_err(|source| {
                    Error::Load {
                        file: file.into(),
                        import: import.into(),
                        source,
                    }
                })?;
            if prepared.package_dir != expected {
                return Err(fail("import directory is not canonical"));
            }
            Self::check_name(&prepared, name).map_err(fail)?;
            return self.visit(prepared).map(Target::Local);
        };
        Self::check_name(&self.graph.packages[id].prepared, name).map_err(fail)?;
        if self.active[id] {
            return Err(fail("import cycle"));
        }
        Ok(Target::Local(id))
    }

    fn check_name(prepared: &PreparedPackage, name: &str) -> Result<(), &'static str> {
        if prepared
            .files
            .first()
            .is_some_and(|file| file.header.package == name)
        {
            Ok(())
        } else {
            Err("package name does not match import path")
        }
    }
}

/// Prepare the requested package and resolve its transitive local imports.
/// `list` is an identity only; no standard-library code runs here. Directory
/// and source discovery retain the stable-filesystem assumptions of `prepare`.
pub fn resolve(start: &Path, target: &Path) -> Result<Graph, Error> {
    let entry =
        package_sources::prepare(start, target).map_err(|source| Error::Entry { source })?;
    let mut builder = Builder {
        graph: Graph {
            packages: Vec::new(),
        },
        paths: BTreeMap::new(),
        active: [false; PACKAGES],
        imports: 0,
        bytes: 0,
    };
    builder.visit(entry)?;
    Ok(builder.graph)
}
