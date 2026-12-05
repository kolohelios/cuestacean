# Standalone #401 diagnostic. Not a provider, flake check, or seed input.
{ nixpkgs }:
let
  pkgs = import nixpkgs { system = "x86_64-linux"; };
  candidate = import ./cue-v018-candidate.nix { inherit pkgs; };
  inherit (candidate) src vendor version;
  go = pkgs.go_1_26;
  production = ./default-oracles.nix;
  trace = ../../../bootstrap/oracles/default-trace;
  witness = ../../../bootstrap/oracles/candidate-trace/adt_replacement_test.go;
  disjunct = "internal/core/adt/disjunct2.go";
in
rec {
  anchors =
    pkgs.runCommand "cue-v018-candidate-trace-anchors" { nativeBuildInputs = [ pkgs.perl ]; }
      ''
        cmp ${src}/${disjunct} ${vendor}/cuelang.org/go/${disjunct}
        cp ${src}/${disjunct} disjunct2.go
        chmod u+w disjunct2.go

        # Replay exactly the live Perl programs, not a second set of anchors.
        # Fail closed if the defaultTrace block or either invocation changes shape.
        mkdir "$out"
        perl - ${production} <<'PERL'
        use strict;
        use warnings;
        local $/;
        my $nix = <>;
        my @body = $nix =~ /^  defaultTrace =\n(.*?)^  defaultObserverVerification =\n/msg;
        die "expected one live defaultTrace block\n" unless @body == 1;
        my @insert = $body[0] =~ /^        perl -0pi -e '(.*?)' internal\/core\/adt\/disjunct2\.go$/msg;
        my @remove = $body[0] =~ /^        perl -ne '([^'\n]+)' \\\n          internal\/core\/adt\/disjunct2\.go > restored\.go$/mg;
        die "expected one live insertion and restoration program\n" unless @insert == 1 && @remove == 1;
        system($^X, '-0pi', '-e', $insert[0], 'disjunct2.go') == 0 or die "live hook insertion failed\n";
        open my $restored, '-|', $^X, '-ne', $remove[0], 'disjunct2.go' or die $!;
        open my $out, '>:raw', 'restored.go' or die $!;
        print {$out} scalar <$restored> or die $!;
        close $restored or die "live hook restoration failed\n";
        close $out or die $!;
        PERL

        cmp restored.go ${src}/${disjunct}
        diff -u --label pristine/disjunct2.go --label instrumented/disjunct2.go \
          ${src}/${disjunct} disjunct2.go > "$out/instrumentation.diff" || test "$?" -eq 1
        awk 'NR > 2 && /^\+/ { added++ } NR > 2 && /^-/ { removed++ }
             END { if (added != 10 || removed != 0) exit 1; print "10 additions, 0 removals; cmp restored = pristine" }' \
          "$out/instrumentation.diff" > "$out/restoration.txt"
        printf '%s\n' '${src}/${disjunct}' '${vendor}/cuelang.org/go/${disjunct}' >> "$out/restoration.txt"
        cp ${src}/${disjunct} pristine.go
        sha256sum pristine.go restored.go disjunct2.go >> "$out/restoration.txt"
        grep -n 'cuestaceanTrace' disjunct2.go > "$out/hook-lines.txt"
        cp disjunct2.go "$out/disjunct2.go"
        cat "$out/restoration.txt"
      '';

  compile = pkgs.runCommand "cue-v018-candidate-trace-compile" { nativeBuildInputs = [ go ]; } ''
    export HOME="$TMPDIR/home" GOCACHE="$TMPDIR/go-build" GOMODCACHE="$TMPDIR/go-mod"
    mkdir "$HOME" work
    export GOENV=off GOAUTH=off GOTOOLCHAIN=local GOWORK=off GOVCS='*:off' CGO_ENABLED=0
    export GOPROXY=off GOSUMDB=off GOMAXPROCS="$NIX_BUILD_CORES"
    cd work
    ln -s ${src} upstream
    cp upstream/go.{mod,sum} .
    chmod u+w go.mod
    # Retain the CLI's modules.txt, require and replace. Only the wrapper
    # module name differs, to let the command legally import internal/adt.
    go mod edit -module=cuelang.org/go/cuestacean-trace-probe \
      -require=cuelang.org/go@v${version} -replace=cuelang.org/go=./upstream
    mkdir vendor
    # Use regular copies: Go's embed loader rejects symlinked assets.
    cp -R ${vendor}/. vendor/
    adt=vendor/cuelang.org/go/internal/core/adt
    diff -qr -x '*_test.go' -x testdata upstream/internal/core/adt "$adt"
    cmp upstream/cue/ast/ast.go vendor/cuelang.org/go/cue/ast/ast.go
    witnessName=cuestacean_trace_v018_replacement_test.go
    test ! -e "$adt/cuestacean_trace.go"
    test ! -e "$adt/cuestacean_trace_test.go"
    test ! -e "$adt/$witnessName"
    # cp retains the store directory's read-only mode; unlock only the
    # scratch directory for the instrumented file and the authored Go files.
    chmod u+w "$adt"
    cp --remove-destination ${anchors}/disjunct2.go "$adt/disjunct2.go"
    cp ${trace}/adt.go "$adt/cuestacean_trace.go"
    cp ${trace}/adt_test.go "$adt/cuestacean_trace_test.go"
    cp ${witness} "$adt/$witnessName"
    mkdir trace
    cp ${trace}/main.go ${trace}/main_test.go trace/
    sha256sum "$adt"/cuestacean_trace{,_test}.go "$adt/$witnessName" trace/main{,_test}.go

    # Prove which ADT and test sources Go selects before compiling anything.
    adtPkg=cuelang.org/go/internal/core/adt
    layout=$(go list -mod=vendor -f '{{.Dir}}|{{join .TestGoFiles ","}}|{{join .XTestGoFiles ","}}' "$adtPkg")
    printf 'Go ADT selection: %s\n' "$layout"
    test "$layout" = "$PWD/$adt|cuestacean_trace_test.go,$witnessName|"
    go version
    echo 'Compiling repository ADT tests (no execution)'
    go test -c -p "$NIX_BUILD_CORES" -mod=vendor -trimpath -buildvcs=false -o adt.test "$adtPkg"
    echo 'Compiling repository trace command tests (no execution)'
    go test -c -p "$NIX_BUILD_CORES" -mod=vendor -trimpath -buildvcs=false -o trace.test ./trace

    # Only if both compilations succeed. No executable is a probe output.
    for suite in adt trace; do
      timeout -k 2s 65s env -i HOME="$HOME" PATH=/nonexistent CUE_REGISTRY=none \
        GOMAXPROCS="$GOMAXPROCS" "./$suite.test" -test.run '^TestCuestacean' -test.timeout=60s -test.v
    done
    cmp upstream/go.sum go.sum
    mkdir "$out"
    printf '%s\n' 'Both repository trace Go suites passed, including the private replacement witness.' \
      'Replacement still fails v4 capture; this is not a trace result. No provider built.' > "$out/result.txt"
  '';
}
