//! Shared mechanics only; expected results and trace contracts belong to callers.

use std::{
    fs,
    os::unix::fs::PermissionsExt,
    path::{Path, PathBuf},
    process::{Command, Output},
    sync::atomic::{AtomicUsize, Ordering},
};

pub struct Scratch(PathBuf);

impl Scratch {
    pub fn new(label: &str, source: &str) -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let path = std::env::temp_dir().join(format!(
            "cuestacean-{label}-{}-{}",
            std::process::id(),
            NEXT.fetch_add(1, Ordering::Relaxed)
        ));
        fs::create_dir(&path).expect("exclusive owned scratch");
        let scratch = Self(path);
        fs::write(
            scratch.path().join("probe.cue"),
            format!("probe: {source}\n"),
        )
        .expect("authored source");
        scratch
    }

    pub fn path(&self) -> &Path {
        &self.0
    }

    pub fn command(&self, binary: impl AsRef<Path>) -> Command {
        let mut command = Command::new(binary.as_ref());
        command
            .current_dir(self.path())
            .env_clear()
            .env("PATH", "/unusable")
            .env("HOME", self.path());
        command
    }

    pub fn run(&self, provider: &str, args: &[&str]) -> Output {
        let path = PathBuf::from(std::env::var_os(provider).expect("mandatory provider"));
        assert!(path.is_absolute());
        let metadata = fs::metadata(&path).expect("provider metadata");
        assert!(metadata.is_file() && metadata.permissions().mode() & 0o111 != 0);
        fs::File::open(&path).expect("readable provider");
        self.command(path).args(args).output().expect("no fallback")
    }
}

impl Drop for Scratch {
    fn drop(&mut self) {
        fs::remove_dir_all(self.path()).expect("owned scratch cleanup");
    }
}
