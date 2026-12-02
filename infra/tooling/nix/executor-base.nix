# Shared package attributes; callers supply regeneration or seed overrides.
{
  pkgs,
  bootstrapRoot,
  demandPolicies,
}:
pkgs.rustPlatform.buildRustPackage {
  pname = "bootstrap-executor";
  meta.mainProgram = "bootstrap-executor";
  version = "0.1.0";
  # Documentation is not an input to either Rust package build.
  src = pkgs.lib.fileset.toSource {
    root = bootstrapRoot;
    fileset = pkgs.lib.fileset.fileFilter (file: !file.hasExt "md") bootstrapRoot;
  };
  postUnpack = ''
    sourceRoot="$sourceRoot/executor"
  '';
  cargoLock.lockFile = bootstrapRoot + "/executor/Cargo.lock";
  # Test-only provider; seed overrides inherit the native artifact, not its
  # Go-CUE-dependent verifier. No policy JSON is embedded in seed binaries.
  CUESTACEAN_DEMAND_POLICIES = demandPolicies;
  nativeCheckInputs = [
    pkgs.rustfmt
    pkgs.clippy
    # Architecture tests run mandatory pinned upstream probes.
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
    cargo test --offline --no-default-features --test solver_spike
    cargo test --offline --no-default-features --test default_provenance
    cargo test --offline --no-default-features --test default_readiness
    cargo test --offline --no-default-features --test demand_policy
    cargo test --offline --no-default-features --test preference_projection
    cargo test --offline --no-default-features --test transparent_preferences
    cargo test --offline --no-default-features --test context_preferences
  '';
}
