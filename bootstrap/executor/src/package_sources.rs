//! Bounded file inventory and declaration preparation; no import resolution or evaluation.
//! Metadata checks assume a stable filesystem, not concurrent hostile mutation.
use std::fs::{self, File};
use std::io::{self, Read};
use std::path::{Path, PathBuf};

use crate::package_headers::{self, Header, Module};

#[derive(Debug, PartialEq, Eq)]
pub struct SourceFile {
    pub path: PathBuf,
    pub text: String,
}

#[derive(Debug, PartialEq, Eq)]
pub struct PackageSources {
    pub module_root: PathBuf,
    pub package_dir: PathBuf,
    pub module: SourceFile,
    pub files: Vec<SourceFile>,
}

/// One package's original buffers and parsed, file-local declarations.
#[derive(Debug)]
pub struct PreparedPackage {
    pub module_root: PathBuf,
    pub package_dir: PathBuf,
    pub module_source: SourceFile,
    pub module: Module,
    pub files: Vec<PreparedFile>,
}

#[derive(Debug)]
pub struct PreparedFile {
    pub source: SourceFile,
    pub header: Header,
}

#[derive(Debug)]
pub enum Error {
    Io {
        path: PathBuf,
        source: io::Error,
    },
    InvalidPath(PathBuf),
    ModuleNotFound,
    OutsideModule(PathBuf),
    NotRegular(PathBuf),
    InvalidUtf8(PathBuf),
    Limit(&'static str),
    NoSources(PathBuf),
    Declaration {
        path: PathBuf,
        source: package_headers::Error,
    },
    AncestorSource {
        path: PathBuf,
        package: String,
    },
    MixedPackage {
        path: PathBuf,
        expected: String,
        actual: String,
    },
}

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Io { path, source } => write!(f, "{}: {source}", path.display()),
            Self::InvalidPath(p) => write!(
                f,
                "expected a directory and relative target: {}",
                p.display()
            ),
            Self::ModuleNotFound => write!(f, "no enclosing cue.mod/module.cue"),
            Self::OutsideModule(p) => write!(f, "target outside module: {}", p.display()),
            Self::NotRegular(p) => write!(f, "not a regular non-symlink source: {}", p.display()),
            Self::InvalidUtf8(p) => write!(f, "source is not UTF-8: {}", p.display()),
            Self::Limit(name) => write!(f, "source inventory limit exceeded: {name}"),
            Self::NoSources(p) => write!(f, "no visible .cue sources: {}", p.display()),
            Self::Declaration { path, source } => write!(f, "{}: {source}", path.display()),
            Self::AncestorSource { path, package } => write!(
                f,
                "{}: unsupported ancestor source for package {package}",
                path.display()
            ),
            Self::MixedPackage {
                path,
                expected,
                actual,
            } => write!(
                f,
                "{}: expected package {expected}, found {actual}",
                path.display()
            ),
        }
    }
}
impl std::error::Error for Error {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::Io { source, .. } => Some(source),
            Self::Declaration { source, .. } => Some(source),
            _ => None,
        }
    }
}
fn io_error(path: &Path, source: io::Error) -> Error {
    Error::Io {
        path: path.to_owned(),
        source,
    }
}

#[derive(Clone, Copy)]
struct Limits {
    ancestors: usize,
    entries: usize,
    files: usize,
    bytes: usize,
    total: usize,
}
const LIMITS: Limits = Limits {
    ancestors: 128,
    entries: 4096,
    files: 256,
    bytes: 1024 * 1024,
    total: 8 * 1024 * 1024,
};

fn read_source(path: PathBuf, limits: Limits, remaining: &mut usize) -> Result<SourceFile, Error> {
    if !fs::symlink_metadata(&path)
        .map_err(|e| io_error(&path, e))?
        .is_file()
    {
        return Err(Error::NotRegular(path));
    }
    let file = File::open(&path).map_err(|e| io_error(&path, e))?;
    let metadata = file.metadata().map_err(|e| io_error(&path, e))?;
    if !metadata.is_file() {
        return Err(Error::NotRegular(path));
    }
    if metadata.len() > limits.bytes as u64 {
        return Err(Error::Limit("file bytes"));
    }
    if metadata.len() > *remaining as u64 {
        return Err(Error::Limit("total bytes"));
    }
    let cap = limits.bytes.min(*remaining);
    let mut bytes = Vec::new();
    file.take(cap as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| io_error(&path, e))?;
    if bytes.len() > cap {
        return Err(Error::Limit("read bytes"));
    }
    *remaining -= bytes.len();
    let text = String::from_utf8(bytes).map_err(|_| Error::InvalidUtf8(path.clone()))?;
    Ok(SourceFile { path, text })
}

/// Discover the nearest module above `start` (the caller's working directory).
/// Inventory only the target directory, not a complete CUE package selection.
/// Use `prepare` for package admission, including the ancestor check.
pub fn load(start: &Path, target: &Path) -> Result<PackageSources, Error> {
    load_with_limits(start, target, LIMITS)
}

/// Load one named package and parse its declarations without touching its bodies.
/// Reject same-package ancestor sources rather than evaluating a partial package.
pub fn prepare(start: &Path, target: &Path) -> Result<PreparedPackage, Error> {
    prepare_with_limits(start, target, LIMITS)
}

fn prepare_with_limits(
    start: &Path,
    target: &Path,
    limits: Limits,
) -> Result<PreparedPackage, Error> {
    let mut inventory = Inventory::new(limits);
    let sources = load_with_inventory(start, target, &mut inventory)?;
    let module = package_headers::parse_module(&sources.module.text).map_err(|source| {
        Error::Declaration {
            path: sources.module.path.clone(),
            source,
        }
    })?;
    let mut files: Vec<PreparedFile> = Vec::with_capacity(sources.files.len());
    for file in sources.files {
        let header =
            package_headers::parse_header(&file.text).map_err(|source| Error::Declaration {
                path: file.path.clone(),
                source,
            })?;
        if let Some(first) = files.first()
            && first.header.package != header.package
        {
            return Err(Error::MixedPackage {
                path: file.path,
                expected: first.header.package.clone(),
                actual: header.package,
            });
        }
        files.push(PreparedFile {
            source: file,
            header,
        });
    }
    let package = &files
        .first()
        .ok_or_else(|| Error::NoSources(sources.package_dir.clone()))?
        .header
        .package;
    for directory in sources.package_dir.ancestors().skip(1) {
        if !directory.starts_with(&sources.module_root) {
            break;
        }
        for path in inventory.paths(directory)? {
            let source = inventory.read(path)?;
            let name = package_headers::ancestor_package_name(&source.text).map_err(|error| {
                Error::Declaration {
                    path: source.path.clone(),
                    source: error,
                }
            })?;
            if name == Some(package.as_str()) {
                return Err(Error::AncestorSource {
                    path: source.path,
                    package: package.clone(),
                });
            }
        }
    }
    Ok(PreparedPackage {
        module_root: sources.module_root,
        package_dir: sources.package_dir,
        module_source: sources.module,
        module,
        files,
    })
}

fn load_with_limits(start: &Path, target: &Path, limits: Limits) -> Result<PackageSources, Error> {
    load_with_inventory(start, target, &mut Inventory::new(limits))
}

fn load_with_inventory(
    start: &Path,
    target: &Path,
    inventory: &mut Inventory,
) -> Result<PackageSources, Error> {
    let limits = inventory.limits;
    let start = fs::canonicalize(start).map_err(|e| io_error(start, e))?;
    if !start.is_dir() || target.is_absolute() {
        return Err(Error::InvalidPath(target.to_owned()));
    }
    let mut root = start.as_path();
    let mut probes = 0;
    let module_path = loop {
        if probes == limits.ancestors {
            return Err(Error::Limit("ancestors"));
        }
        probes += 1;
        let marker = root.join("cue.mod/module.cue");
        match fs::symlink_metadata(&marker) {
            Ok(_) => break marker,
            Err(e) if e.kind() == io::ErrorKind::NotFound => (),
            Err(e) => return Err(io_error(&marker, e)),
        }
        root = root.parent().ok_or(Error::ModuleNotFound)?;
    };
    // A linked cue.mod directory must not redirect the module marker elsewhere.
    let canonical_module = fs::canonicalize(&module_path).map_err(|e| io_error(&module_path, e))?;
    if canonical_module != module_path {
        return Err(Error::NotRegular(module_path));
    }
    let target_path = start.join(target);
    let package_dir = fs::canonicalize(&target_path).map_err(|e| io_error(&target_path, e))?;
    if !package_dir.starts_with(root) {
        return Err(Error::OutsideModule(package_dir));
    }
    if !package_dir.is_dir() {
        return Err(Error::InvalidPath(package_dir));
    }
    for (index, directory) in package_dir
        .ancestors()
        .take_while(|p| *p != root)
        .enumerate()
    {
        if index >= limits.ancestors {
            return Err(Error::Limit("target ancestors"));
        }
        let marker = directory.join("cue.mod/module.cue");
        match fs::symlink_metadata(&marker) {
            Ok(_) => return Err(Error::OutsideModule(package_dir)),
            Err(e) if e.kind() == io::ErrorKind::NotFound => (),
            Err(e) => return Err(io_error(&marker, e)),
        }
    }
    let module = inventory.read(module_path)?;
    let paths = inventory.paths(&package_dir)?;
    if paths.is_empty() {
        return Err(Error::NoSources(package_dir));
    }
    let files = paths
        .into_iter()
        .map(|p| inventory.read(p))
        .collect::<Result<_, _>>()?;
    Ok(PackageSources {
        module_root: root.to_owned(),
        package_dir,
        module,
        files,
    })
}

// One inventory budget across the target and all inspected directories.
struct Inventory {
    limits: Limits,
    entries: usize,
    files: usize,
    remaining: usize,
}

impl Inventory {
    fn new(limits: Limits) -> Self {
        Self {
            limits,
            entries: limits.entries,
            files: limits.files,
            remaining: limits.total,
        }
    }

    fn read(&mut self, path: PathBuf) -> Result<SourceFile, Error> {
        read_source(path, self.limits, &mut self.remaining)
    }

    fn paths(&mut self, directory: &Path) -> Result<Vec<PathBuf>, Error> {
        let mut paths = Vec::new();
        for entry in fs::read_dir(directory).map_err(|e| io_error(directory, e))? {
            self.entries = self
                .entries
                .checked_sub(1)
                .ok_or(Error::Limit("directory entries"))?;
            let entry = entry.map_err(|e| io_error(directory, e))?;
            let name = entry.file_name();
            let name = name.to_string_lossy();
            if name.starts_with('.')
                || name.starts_with('_')
                || !name.ends_with(".cue")
                || name.ends_with("_test.cue")
                || name.ends_with("_tool.cue")
            {
                continue;
            }
            let kind = entry.file_type().map_err(|e| io_error(&entry.path(), e))?;
            if kind.is_dir() {
                continue;
            }
            if !kind.is_file() {
                return Err(Error::NotRegular(entry.path()));
            }
            self.files = self
                .files
                .checked_sub(1)
                .ok_or(Error::Limit("source files"))?;
            paths.push(entry.path());
        }
        paths.sort();
        Ok(paths)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicUsize, Ordering};
    struct Temp(PathBuf);
    impl Temp {
        fn new() -> Self {
            static NEXT: AtomicUsize = AtomicUsize::new(0);
            let path = std::env::temp_dir().join(format!(
                "cuestacean-sources-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            ));
            fs::create_dir(&path).expect("create fixture root");
            Self(path)
        }
        fn put(&self, path: &str, text: impl AsRef<[u8]>) {
            let path = self.0.join(path);
            fs::create_dir_all(path.parent().expect("fixture parent")).expect("create parent");
            fs::write(path, text).expect("write fixture");
        }
        fn fixture() -> Self {
            let temp = Self::new();
            temp.put(
                "cue.mod/module.cue",
                "module: \"example.org/vacation-planner@v0\"\nlanguage: version: \"v0.14.0\"\n",
            );
            temp.put("examples/city/trip.cue", "package city\nimport \"example.org/vacation-planner/planner\"\nvacation: {name: \"Museum weekend\"}\n");
            temp.put("examples/city/activities.cue", "package city\nvacation: activities: [{day: 2, title: \"City museum\", cents: 4000}]\n");
            temp.put(
                "examples/coast/trip.cue",
                "package coast\nvacation: currency: \"EUR\"\n",
            );
            temp
        }
    }
    impl Drop for Temp {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn separate_sorted_unmodified_buffers_and_cwd() {
        let t = Temp::fixture();
        t.put("examples/city/.hidden.cue", [255]);
        t.put("examples/city/_ignored.cue", [255]);
        t.put("examples/city/ignored_test.cue", [255]);
        t.put("examples/city/ignored_tool.cue", [255]);
        t.put("examples/city/readme", "ignored");
        fs::create_dir(t.0.join("examples/city/directory.cue")).expect("create ignored directory");
        let city = load(&t.0, Path::new("examples/city")).expect("load city");
        assert_eq!(
            city,
            load(&t.0.join("examples/city"), Path::new(".")).expect("load cwd")
        );
        assert_eq!(city.files.len(), 2);
        assert!(city.files[0].path.ends_with("activities.cue"));
        for source in city.files.iter().chain([&city.module]) {
            assert_eq!(
                source.text.as_bytes(),
                fs::read(&source.path).expect("read fixture bytes")
            );
        }
        assert_eq!(
            load(&t.0, Path::new("examples/coast"))
                .expect("load coast")
                .files
                .len(),
            1
        );
    }

    #[test]
    fn prepared_package_preserves_file_local_headers_and_rejects_mixed_names() {
        let t = Temp::fixture();
        let city = prepare(&t.0, Path::new("examples/city")).expect("prepare city");
        assert_eq!(city.module.path, "example.org/vacation-planner");
        assert_eq!(city.files.len(), 2);
        let first = &city.files[0];
        let second = &city.files[1];
        assert!(first.header.imports.is_empty());
        assert_eq!(second.header.imports[0].alias, "planner");
        assert_eq!(
            &second.source.text[second.header.body_offset..],
            "vacation: {name: \"Museum weekend\"}\n"
        );
        t.put("examples/city/z.cue", "package other\n");
        assert!(matches!(prepare(&t.0, Path::new("examples/city")),
            Err(Error::MixedPackage { path, expected, actual })
                if path.ends_with("z.cue") && expected == "city" && actual == "other"));
    }

    #[test]
    fn ancestor_classification_stops_at_module_boundary() {
        let t = Temp::fixture();
        t.put("policy.cue", "package city\nvacation: {}\n");
        t.put(
            "examples/other.cue",
            "// ignore the body\npackage other\nopaque: {\n",
        );
        t.put("examples/anonymous.cue", "vacation: 10\n");
        t.put("examples/ignored_test.cue", [255]);
        t.put("examples/ignored_tool.cue", [255]);
        let city = t.0.join("examples/city");
        assert!(matches!(prepare(&city, Path::new(".")),
            Err(Error::AncestorSource { path, package })
                if path == t.0.join("policy.cue") && package == "city"));
        t.put(
            "examples/cue.mod/module.cue",
            fs::read(t.0.join("cue.mod/module.cue")).expect("read module fixture"),
        );
        assert!(prepare(&city, Path::new(".")).is_ok());
        t.put("examples/unknown.cue", "@if(tag)\npackage city\n");
        assert!(matches!(prepare(&city, Path::new(".")),
            Err(Error::Declaration { path, .. }) if path.ends_with("unknown.cue")));
    }

    #[test]
    fn inventory_budgets_are_shared_with_ancestors() {
        let t = Temp::fixture();
        let city = t.0.join("examples/city");
        let other = "package other\n";
        t.put("other.cue", other);
        let target = load(&city, Path::new(".")).expect("target inventory");
        let total = target.module.text.len()
            + target
                .files
                .iter()
                .map(|file| file.text.len())
                .sum::<usize>()
            + other.len();
        // 2 entries in city, 2 in examples, 3 at the module root.
        let exact = Limits {
            entries: 7,
            files: 3,
            total,
            ..LIMITS
        };
        assert!(prepare_with_limits(&city, Path::new("."), exact).is_ok());
        for (limits, budget) in [
            (
                Limits {
                    entries: 6,
                    ..exact
                },
                "directory entries",
            ),
            (Limits { files: 2, ..exact }, "source files"),
            (
                Limits {
                    total: total - 1,
                    ..exact
                },
                "total bytes",
            ),
        ] {
            assert!(matches!(prepare_with_limits(&city, Path::new("."), limits),
                Err(Error::Limit(name)) if name == budget));
        }
    }

    #[test]
    fn nearest_module_and_errors() {
        let t = Temp::fixture();
        t.put("examples/cue.mod/module.cue", "unparsed module text");
        let city = t.0.join("examples/city");
        assert!(matches!(
            load(&t.0, Path::new("examples/city")),
            Err(Error::OutsideModule(_))
        ));
        assert_eq!(
            load(&city, Path::new("."))
                .expect("nearest module")
                .module_root,
            t.0.join("examples")
        );
        assert!(matches!(
            load(&city, Path::new("../..")),
            Err(Error::OutsideModule(_))
        ));
        assert!(matches!(load(&city, &t.0), Err(Error::InvalidPath(_))));
        assert!(load(&t.0, Path::new("missing")).is_err());
        fs::create_dir(t.0.join("empty")).expect("create empty package");
        assert!(matches!(
            load(&t.0, Path::new("empty")),
            Err(Error::NoSources(_))
        ));
        t.put("examples/city/invalid.cue", [255]);
        assert!(matches!(
            load(&city, Path::new(".")),
            Err(Error::InvalidUtf8(_))
        ));
        fs::remove_file(t.0.join("examples/cue.mod/module.cue")).expect("remove nested module");
        fs::remove_file(t.0.join("cue.mod/module.cue")).expect("remove root module");
        assert!(matches!(
            load(&city, Path::new(".")),
            Err(Error::ModuleNotFound)
        ));
    }

    #[test]
    fn every_budget_is_enforced() {
        let t = Temp::fixture();
        let city = t.0.join("examples/city");
        for limits in [
            Limits {
                ancestors: 2,
                ..LIMITS
            },
            Limits {
                entries: 1,
                ..LIMITS
            },
            Limits { files: 1, ..LIMITS },
            Limits { bytes: 1, ..LIMITS },
            Limits { total: 1, ..LIMITS },
        ] {
            assert!(matches!(
                load_with_limits(&city, Path::new("."), limits),
                Err(Error::Limit(_))
            ));
        }
        let package = load(&city, Path::new(".")).expect("load bounded fixture");
        let total =
            package.module.text.len() + package.files.iter().map(|s| s.text.len()).sum::<usize>();
        assert!(load_with_limits(&city, Path::new("."), Limits { total, ..LIMITS }).is_ok());
        assert!(matches!(
            load_with_limits(
                &city,
                Path::new("."),
                Limits {
                    total: total - 1,
                    ..LIMITS
                }
            ),
            Err(Error::Limit(_))
        ));
    }

    #[cfg(unix)]
    #[test]
    fn symlink_escapes_and_nonregular_sources() {
        use std::os::unix::fs::symlink;
        let t = Temp::fixture();
        let outside = Temp::fixture();
        symlink(&outside.0, t.0.join("escape")).expect("link outside module");
        assert!(matches!(
            load(&t.0, Path::new("escape/examples/city")),
            Err(Error::OutsideModule(_))
        ));
        symlink(
            t.0.join("examples/coast/trip.cue"),
            t.0.join("examples/city/link.cue"),
        )
        .expect("link source");
        assert!(matches!(
            load(&t.0, Path::new("examples/city")),
            Err(Error::NotRegular(_))
        ));
        fs::remove_file(t.0.join("examples/city/link.cue")).expect("remove source link");
        std::os::unix::net::UnixListener::bind(t.0.join("examples/city/socket.cue"))
            .expect("bind fixture socket");
        assert!(matches!(
            load(&t.0, Path::new("examples/city")),
            Err(Error::NotRegular(_))
        ));
        fs::remove_file(t.0.join("cue.mod/module.cue")).expect("remove module marker");
        symlink(
            outside.0.join("cue.mod/module.cue"),
            t.0.join("cue.mod/module.cue"),
        )
        .expect("link module marker");
        assert!(matches!(
            load(&t.0, Path::new("examples/coast")),
            Err(Error::NotRegular(_))
        ));
    }
}
