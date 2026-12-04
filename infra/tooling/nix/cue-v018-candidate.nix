{ pkgs }:
let
  version = "0.18.0";
  rev = "81b90d2963ed1d60b99306e45507fe6d73f37bb5";
  go = pkgs.go_1_26;
  src =
    (pkgs.fetchzip {
      name = "cue-${rev}-source";
      url = "https://codeload.github.com/cue-lang/cue/tar.gz/${rev}";
      extension = "tar.gz";
      hash = "sha256-PRnJ3xNrS7Pn1RmqgHFcQK1CVwrlAbdNCaUik5Vc53c=";
    }).overrideAttrs
      { impureEnvVars = [ ]; };

  goEnv = ''
    export HOME="$TMPDIR/home" GOCACHE="$TMPDIR/go-build" GOMODCACHE="$TMPDIR/go-mod"
    mkdir -p "$HOME"
    export GOENV=off GOAUTH=off GOTOOLCHAIN=local GOWORK=off GOVCS='*:off' CGO_ENABLED=0
    export GOMAXPROCS="$NIX_BUILD_CORES"
  '';
  # Select the reviewed archive as a *versioned dependency* of this build-only
  # module. Go records both the requested version and the local replacement.
  setupModule = ''
    ${goEnv}
    mkdir work
    cd work
    ln -s ${src} upstream
    cp upstream/go.{mod,sum} .
    chmod u+w go.mod
    go mod edit -module=example.invalid/cuestacean/cue-candidate \
      -require=cuelang.org/go@v${version} -replace=cuelang.org/go=./upstream
  '';
  vendor =
    pkgs.runCommand "cue-v018-candidate-vendor"
      {
        nativeBuildInputs = [
          go
          pkgs.cacert
        ];
        impureEnvVars = [ ];
        outputHashMode = "recursive";
        outputHash = "sha256-zjZnSMNSqphwQcPFZbuI0D/Xj/Pns+/ow5mI0HH9V9E=";
      }
      ''
        export GOPROXY=https://proxy.golang.org GOSUMDB=sum.golang.org
        ${setupModule}
        go mod vendor -o "$out"
        cmp upstream/go.sum go.sum
      '';
in
pkgs.runCommand "cue-v018-candidate-${version}"
  {
    nativeBuildInputs = [ go ];
    passthru = { inherit src vendor version; };
    meta = {
      description = "Isolated CUE v0.18.0 candidate CLI (not the Cuestacean oracle)";
      license = pkgs.lib.licenses.asl20;
      mainProgram = "cue";
    };
  }
  ''
    export GOPROXY=off GOSUMDB=off
    ${setupModule}
    ln -s ${vendor} vendor
    for file in cmd/cue/main.go internal/cueversion/version.go; do
      cmp "upstream/$file" "vendor/cuelang.org/go/$file"
    done
    mkdir -p "$out/bin" "$out/share/doc/cue"
    cp upstream/LICENSE "$out/share/doc/cue/LICENSE"
    cue="$out/bin/cue"
    go build -p "$NIX_BUILD_CORES" -mod=vendor -trimpath -buildvcs=false \
      -ldflags=-buildid= -o "$cue" cuelang.org/go/cmd/cue

    timeout -k 2s 10s go version -m "$cue" > build-info
    grep -Fx "$cue: go${go.version}" build-info
    grep -Fx "$(printf '\tpath\tcuelang.org/go/cmd/cue')" build-info
    grep -Fx "$(printf '\tmod\tcuelang.org/go\tv${version}')" build-info
    grep -Fx "$(printf '\t=>\t./upstream\t(devel)\t')" build-info
    if grep -F 'vcs.revision=' build-info; then exit 1; fi

    runCue() {
      timeout -k 2s 10s env -i PATH=/nonexistent HOME="$HOME" CUE_REGISTRY=none "$cue" "$@"
    }
    mkdir smoke
    cd smoke
    runCue version > version.txt
    grep -Fx 'cue version v${version}' version.txt
    grep -Fx 'CUE language version v${version}' version.txt
    grep -Fx 'Go version go${go.version}' version.txt
    printf 'out: {base: 19, answer: self.base + 23}\n' > probe.cue
    printf '42\n' > expected.json
    runCue export --language-version v${version} -e out.answer probe.cue > actual.json
    cmp expected.json actual.json
    if runCue export --language-version v0.17.0 -e out.answer probe.cue > rejected 2> diagnostic; then
      echo 'expected self to be rejected under v0.17.0' >&2
      exit 1
    else
      test "$?" -eq 1
    fi
    test ! -s rejected
    grep -F 'predeclared identifier "self" requires language version v0.18.0' diagnostic
  ''
