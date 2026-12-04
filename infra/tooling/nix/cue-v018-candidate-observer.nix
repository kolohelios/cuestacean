{
  pkgs,
  candidate,
  observerSource,
}:
let
  inherit (candidate) src vendor version;
  go = pkgs.go_1_26;
in
pkgs.runCommand "cue-v018-candidate-observer-${version}"
  {
    nativeBuildInputs = [ go ];
    meta = {
      description = "Opt-in public default observer against the isolated CUE v0.18 candidate";
      license = pkgs.lib.licenses.asl20;
      mainProgram = "cuestacean-default-observer";
    };
  }
  ''
    export HOME="$TMPDIR/home" GOCACHE="$TMPDIR/go-build" GOMODCACHE="$TMPDIR/go-mod"
    mkdir -p "$HOME"
    export GOENV=off GOAUTH=off GOTOOLCHAIN=local GOWORK=off GOVCS='*:off' CGO_ENABLED=0
    export GOPROXY=off GOSUMDB=off GOMAXPROCS="$NIX_BUILD_CORES"

    # Replay the candidate CLI's build-only module setup with the same inputs.
    mkdir work
    cd work
    ln -s ${src} upstream
    ln -s ${vendor} vendor
    cp upstream/go.{mod,sum} .
    chmod u+w go.mod
    go mod edit -module=example.invalid/cuestacean/cue-candidate \
      -require=cuelang.org/go@v${version} -replace=cuelang.org/go=./upstream
    cmp upstream/cue/ast/ast.go vendor/cuelang.org/go/cue/ast/ast.go

    mkdir observer
    cp ${observerSource + "/main.go"} observer/main.go
    cp ${observerSource + "/main_test.go"} observer/main_test.go
    go test -v -count=1 -timeout=60s -p "$NIX_BUILD_CORES" -mod=vendor -trimpath -buildvcs=false ./observer

    mkdir -p "$out/bin" "$out/share/doc/cuestacean-default-observer"
    cp upstream/LICENSE "$out/share/doc/cuestacean-default-observer/LICENSE"
    observer="$out/bin/cuestacean-default-observer"
    go build -p "$NIX_BUILD_CORES" -mod=vendor -trimpath -buildvcs=false -o "$observer" ./observer
    cmp upstream/go.sum go.sum

    go version -m "$observer" > build-info
    grep -Fx "$observer: go${go.version}" build-info
    grep -Fx "$(printf '\tpath\texample.invalid/cuestacean/cue-candidate/observer')" build-info
    grep -Fx "$(printf '\tdep\tcuelang.org/go\tv${version}')" build-info
    grep -Fx "$(printf '\t=>\t./upstream\t(devel)\t')" build-info
  ''
