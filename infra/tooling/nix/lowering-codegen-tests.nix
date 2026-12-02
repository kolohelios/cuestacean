# Verification only: regenerate drivers from each compiler's native policy DATA.
{
  pkgs,
  core,
  compiler,
  sources,
  policies,
  pname,
  home,
  lowering,
  validateTool,
}:
compiler.overrideAttrs (_: {
  inherit pname;
  src = sources true;
  nativeCheckInputs = [ pkgs.clippy ];
  doCheck = true;
  postPatch = ''
    (
      set -euo pipefail
      mkdir -p ../generated "$TMPDIR/${home}"
      tool=${core}/bin/bootstrap-lower-codegen
      case "$tool" in /*) ;; *) echo "nonabsolute compiler provider: $tool" >&2; exit 1 ;; esac
      ${validateTool}
      for name in ${lowering} meta-lowering; do
        env -i PATH=/nonexistent HOME="$TMPDIR/${home}" \
          "$tool" ${policies}/"$name.json" > "../generated/$name.rs"
      done
    )
  '';
  checkPhase = ''
    (
      set -euo pipefail
      runHook preCheck
      for profile in debug release; do
        releaseFlag=
        if [ "$profile" = release ]; then releaseFlag=--release; fi
        for features in "" compiled-lowering; do
          cargo test --offline --locked --all-targets --no-default-features \
            $releaseFlag --features "$features"
          cargo clippy --offline --locked --all-targets --no-default-features \
            $releaseFlag --features "$features" -- -D warnings
        done
      done
      runHook postCheck
    )
  '';
})
