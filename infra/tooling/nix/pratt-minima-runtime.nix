# Check-only executor build consuming functional proof outputs, not attestation.
{
  executor,
  evidence,
  runtimeTest,
  row,
}:
executor.overrideAttrs (old: {
  pname = "cuestacean-pratt-minima-runtime-${row}";
  doCheck = true;
  CUESTACEAN_PRATT_MINIMA_ROW = row;
  postPatch = old.postPatch + ''
    # Install proof outputs AFTER normal regeneration, before compilation.
    cp ${runtimeTest} tests/pratt_minima_runtime.rs
    cp -R "$CUESTACEAN_BOOTSTRAP_JSON" "$PWD/pratt-minima-json"
    chmod -R u+w "$PWD/pratt-minima-json"
    for control in pratt file-pratt; do
      cp ${evidence}/runtime/${row}/"$control.rs" "../generated/$control.rs"
      cp ${evidence}/runtime/${row}/"$control.json" "$PWD/pratt-minima-json/$control.json"
    done
    export CUESTACEAN_BOOTSTRAP_JSON="$PWD/pratt-minima-json"
  '';
  preCheck = "";
  checkPhase = ''
    cargo test --offline --test pratt_minima_runtime
  '';
})
