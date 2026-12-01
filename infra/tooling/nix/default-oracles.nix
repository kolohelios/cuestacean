{ oracleSources, codegenSeed }:
rec {
  # Test-only command built inside the exact pinned CUE module/vendor tree.
  # Do not put this provider in rustPackage: codegenSeed inherits that base.
  defaultObserver =
    pkgs:
    pkgs.runCommand "cuestacean-default-observer"
      {
        nativeBuildInputs = [ pkgs.go ];
        meta.mainProgram = "cuestacean-default-observer";
      }
      ''
        cp -R ${pkgs.cue.src} source
        chmod -R u+w source
        cd source
        ln -s ${pkgs.cue.goModules} vendor
        mkdir -p cmd/cuestacean-default-observer
        cp ${oracleSources + "/default-observer/main.go"} cmd/cuestacean-default-observer/main.go
        cp ${oracleSources + "/default-observer/main_test.go"} cmd/cuestacean-default-observer/main_test.go
        export CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off
        export HOME=$TMPDIR GOCACHE=$TMPDIR/go-cache
        go test -mod=vendor ./cmd/cuestacean-default-observer
        mkdir -p "$out/bin"
        go build -mod=vendor -trimpath -o "$out/bin/cuestacean-default-observer" ./cmd/cuestacean-default-observer
      '';
  # Separate instrumented oracle: the pinned evaluator is changed only by
  # ten diagnostic-only hook lines; old modes stay byte-stable. No seed wiring.
  defaultTrace =
    pkgs:
    pkgs.runCommand "cuestacean-default-trace"
      {
        nativeBuildInputs = [
          pkgs.go
          pkgs.perl
        ];
        meta.mainProgram = "cuestacean-default-trace";
      }
      ''
        cp -R ${pkgs.cue.src} source
        chmod -R u+w source
        cd source
        ln -s ${pkgs.cue.goModules} vendor
        mkdir -p cmd/cuestacean-default-trace "$out/bin"
        cp ${oracleSources + "/default-trace/adt.go"} internal/core/adt/cuestacean_trace.go
        cp ${oracleSources + "/default-trace/adt_test.go"} internal/core/adt/cuestacean_trace_test.go
        cp ${oracleSources + "/default-trace/main.go"} cmd/cuestacean-default-trace/main.go
        cp ${oracleSources + "/default-trace/main_test.go"} cmd/cuestacean-default-trace/main_test.go
        perl -0pi -e '
          my $n = s~(\Qfunc (n *nodeContext) crossProduct(dst, cross []*nodeContext, dn *envDisjunct, mode runMode) []*nodeContext {\E\n)~$1\ttraceID := cuestaceanTraceEnter()\n~g;
          die "trace entry hook drift" unless $n == 1;
          $n = s~(\ttraceID := cuestaceanTraceEnter\(\)\n)~$1\tif cuestaceanTraceEqualityEnabled() { cuestaceanTraceRunMode(traceID, int(mode)) }\n~g;
          die "trace run mode hook drift" unless $n == 1;
          $n = s~(\t\t\ttmp = append\(tmp, r\)\n)~\t\t\tcuestaceanTraceOrigin(traceID, p, int(priority))\n$1~g;
          die "trace origin hook drift" unless $n == 1;
          $n = s~(\thasNonMaybe := false\n)~\tcuestaceanTraceTrials(traceID, tmp, leftDropsDefault, rightDropsDefault)\n$1~g;
          die "trace trials hook drift" unless $n == 1;
          $n = s~(\treturn dst\n\}\n\nfunc combineDefault2)~\tcuestaceanTraceResults(traceID, dst)\n$1~g;
          die "trace results hook drift" unless $n == 1;
          $n = s~(\tnv := x.node.DerefValue\(\)\n)~\ttraceAppend := cuestaceanTraceAppend(x)\n$1~g;
          die "trace append entry hook drift" unless $n == 1;
          $n = s~(\t\tif xn == x \{\n)~$1\t\t\tcuestaceanTraceIdentity(traceAppend, xn)\n~g;
          die "trace identity hook drift" unless $n == 1;
          $n = s~(\t\txv := xn.node.DerefValue\(\)\n)~$1\t\tif cuestaceanTraceEqualityEnabled() { cuestaceanTraceCompare(traceAppend, xn, xv.status != finalized || nv.status != finalized) }\n~g;
          die "trace comparison hook drift" unless $n == 1;
          $n = s~(\t\t// free vertex\n)~\t\tcuestaceanTraceAccept(traceAppend)\n$1~g;
          die "trace accept hook drift" unless $n == 1;
          $n = s~(\treturn append\(a, x\)\n)~\tcuestaceanTraceInsert(traceAppend, len(a))\n$1~g;
          die "trace insert hook drift" unless $n == 1;
        ' internal/core/adt/disjunct2.go
        # Do not gofmt the injected upstream file: guards are single lines.
        # Removing exactly ten diagnostic lines must restore pinned bytes.
        perl -ne 'if (/^\s*(?:traceID := cuestaceanTraceEnter\(\)|traceAppend := cuestaceanTraceAppend\(x\)|cuestaceanTrace(?:Origin|Trials|Results|Identity|Accept|Insert)\(.*\)|if cuestaceanTraceEqualityEnabled\(\) \{ cuestaceanTrace(?:RunMode|Compare)\(.*\) \})\n$/) { $n++ } else { print } END { die "trace restoration hook count" unless $n == 10 }' \
          internal/core/adt/disjunct2.go > restored.go
        cmp restored.go ${pkgs.cue.src}/internal/core/adt/disjunct2.go
        diff -u --label pinned/disjunct2.go --label instrumented/disjunct2.go ${pkgs.cue.src}/internal/core/adt/disjunct2.go internal/core/adt/disjunct2.go > "$out/instrumentation.diff" || test "$?" = 1
        export CGO_ENABLED=0 GOTOOLCHAIN=local GOPROXY=off GOSUMDB=off
        export HOME=$TMPDIR GOCACHE=$TMPDIR/go-cache
        go test -mod=vendor ./internal/core/adt -run '^TestCuestacean'
        go test -mod=vendor ./cmd/cuestacean-default-trace
        go build -mod=vendor -trimpath -o "$out/bin/cuestacean-default-trace" ./cmd/cuestacean-default-trace
      '';
  defaultObserverVerification =
    pkgs:
    let
      # This one seed builds all six fresh compilers. .drv roots include
      # recursive build-time dependencies, unlike runtime output references.
      seedClosure = pkgs.closureInfo { rootPaths = [ (codegenSeed pkgs).drvPath ]; };
    in
    pkgs.runCommand "cuestacean-default-observer-verification" { nativeBuildInputs = [ pkgs.jq ]; } ''
      for forbidden in ${(defaultObserver pkgs).drvPath} ${(defaultTrace pkgs).drvPath}; do
        if grep -Fx "$forbidden" ${seedClosure}/store-paths; then
          echo "observer leaked into compiler construction graph" >&2
          exit 1
        fi
      done
      mkdir -p "$out"
      cp ${seedClosure}/store-paths "$out/seed-build-paths"
      cp ${seedClosure}/registration "$out/seed-build-registration"
      printf '%s\n' ${(codegenSeed pkgs).drvPath} > "$out/seed-build-roots"
      printf '%s\n' ${(defaultObserver pkgs).drvPath} > "$out/forbidden-observer-drv"
      printf 'a: *1|2\n' > probe.cue
      env -i PATH=/nonexistent ${defaultObserver pkgs}/bin/cuestacean-default-observer inspect probe.cue a > "$out/observation.json"
      printf '%s\n' '{"formatVersion":1,"mode":"inspect","leftDefault":null,"rightDefault":null,"defaultSelected":true,"status":"concrete","value":1}' > expected.json
      cmp expected.json "$out/observation.json"
      printf '%s\n' ${(defaultTrace pkgs).drvPath} > "$out/forbidden-trace-drv"
      env -i PATH=/nonexistent ${defaultTrace pkgs}/bin/cuestacean-default-trace trace probe.cue a > "$out/trace.json"
      jq -c '{formatVersion,mode,defaultSelected,status,value}' "$out/trace.json" > trace-summary.json
      printf '%s\n' '{"formatVersion":1,"mode":"trace","defaultSelected":true,"status":"concrete","value":1}' > trace-expected.json
      cmp trace-expected.json trace-summary.json
      jq -e '.batches | length > 0' "$out/trace.json" > /dev/null
      env -i PATH=/nonexistent ${defaultTrace pkgs}/bin/cuestacean-default-trace trace-origins probe.cue a > "$out/trace-origins.json"
      jq -e '.formatVersion == 2 and .mode == "trace-origins" and .value == 1 and all(.batches[].trials[]; .leftMode == "maybe" and .leftOriginalMode == "maybe")' "$out/trace-origins.json" > /dev/null
      env -i PATH=/nonexistent ${defaultTrace pkgs}/bin/cuestacean-default-trace trace-history probe.cue a > "$out/trace-history.json"
      jq -e '.formatVersion == 3 and .mode == "trace-history" and .value == 1 and .batches[0].results == [{mode:"default",originalMode:"default",value:1},{mode:"not",originalMode:"not",value:2}]' "$out/trace-history.json" > /dev/null
      mkdir -p "$TMPDIR/equality-home"
      env -i PATH=/nonexistent HOME="$TMPDIR/equality-home" ${defaultTrace pkgs}/bin/cuestacean-default-trace trace-equality probe.cue a > "$out/trace-equality.json"
      jq -e '.formatVersion == 4 and .mode == "trace-equality" and .value == 1 and .batches[0].phase == {runMode:"finalize",appends:[{candidate:{mode:"default",originalMode:"default",value:1},index:0,kind:"insert",comparisons:[]},{candidate:{mode:"not",originalMode:"not",value:2},index:1,kind:"insert",comparisons:[{index:0,kind:"final",existing:{mode:"default",originalMode:"default",value:1},accepted:false}]}]}' "$out/trace-equality.json" > /dev/null
    '';
}
