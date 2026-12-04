# Shared package attributes; callers supply regeneration or seed overrides.
{
  pkgs,
  bootstrapRoot,
}:
pkgs.rustPlatform.buildRustPackage {
  pname = "bootstrap-executor";
  meta.mainProgram = "bootstrap-executor";
  version = "0.1.0";
  src = import ./executor-sources.nix {
    inherit (pkgs) lib;
    inherit bootstrapRoot;
  };
  postUnpack = ''
    sourceRoot="$sourceRoot/executor"
  '';
  cargoLock.lockFile = bootstrapRoot + "/executor/Cargo.lock";
  nativeCheckInputs = [
    pkgs.rustfmt
    pkgs.clippy
    # Required upstream probes use the pinned executable.
    pkgs.cue
  ];
  preCheck = ''
    cargo fmt --check
    cargo clippy --offline --all-targets -- -D warnings
    (
      mkdir lowering-profile-save
      mv ../generated/lowering*.rs ../generated/pratt-lowering.rs ../generated/unify-lowering.rs ../generated/ast-lowering.rs ../generated/scan-lowering.rs ../generated/meta-lowering.rs ../generated/meta-driver-*.rs lowering-profile-save/
      trap 'mv lowering-profile-save/*.rs ../generated/; rmdir lowering-profile-save' EXIT
      cargo check --offline --no-default-features --features semantics --bins
    )
    cargo check --offline --no-default-features --features compiled-lowering --bins
    cargo test --offline --no-default-features --lib
  '';
}
