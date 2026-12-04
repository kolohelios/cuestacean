# The exporter and research providers reach their consumers through explicit outputs.
{
  lib,
  bootstrapRoot,
  includeCli ? true,
  researchOnly ? false,
}:
let
  paths = map (path: bootstrapRoot + "/${path}");
  targets = import ./executor-research-targets.nix;
  research = lib.fileset.unions (
    paths (
      [
        "spikes"
        "executor/tests/support/research_oracle.rs"
      ]
      ++ map (target: "executor/tests/${target}.rs") targets
    )
  );
  nonMarkdown = lib.fileset.fileFilter (file: !file.hasExt "md") bootstrapRoot;
  researchInputs = lib.fileset.unions (
    [ research ]
    ++ paths [
      "executor/Cargo.toml"
      "executor/Cargo.lock"
      "executor/src"
      # Used by the shared fresh regeneration hook.
      "executor/tests/fixtures/codegen-escaped-rules.json"
    ]
  );
  excluded = lib.fileset.unions (
    [ research ]
    ++ paths (
      [
        "spec-export"
        "oracles"
      ]
      ++ lib.optionals (!includeCli) [
        "executor/src/bin/cuestacean.rs"
        "executor/src/bin/cuestacean"
      ]
    )
  );
in
lib.fileset.toSource {
  root = bootstrapRoot;
  fileset =
    if researchOnly then
      lib.fileset.intersection nonMarkdown researchInputs
    else
      lib.fileset.difference nonMarkdown excluded;
}
