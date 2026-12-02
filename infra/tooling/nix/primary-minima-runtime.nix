# Check-only consumers of proof outputs, never inputs to native constructors.
{ executor, toolingRoot }:
{
  primary =
    verification:
    executor.overrideAttrs (old: {
      pname = "cuestacean-primary-minima-runtime";
      doCheck = true;
      postPatch = old.postPatch + ''
        cp ${toolingRoot + "/primary-minima-runtime.rs"} tests/primary_minima_runtime.rs
        for kind in record conjunction; do
          for value in 0 100; do
            for extension in rs json; do
              cp ${verification}/runtime/"$kind-$value.$extension" tests/
            done
          done
        done
      '';
      preCheck = "";
      checkPhase = ''
        cargo test --offline --test primary_minima_runtime
      '';
    });
  control =
    verification:
    executor.overrideAttrs (old: {
      pname = "cuestacean-primary-control-minima-runtime";
      doCheck = true;
      postPatch = old.postPatch + ''
        cp ${toolingRoot + "/primary-control-minima-runtime.rs"} tests/primary_control_minima_runtime.rs
        for kind in base bound call list; do
          for extension in rs json; do
            cp ${verification}/runtime/"$kind.$extension" tests/
          done
        done
      '';
      preCheck = "";
      checkPhase = ''
        cargo test --offline --test primary_control_minima_runtime
      '';
    });
}
