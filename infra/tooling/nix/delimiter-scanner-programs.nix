# Production PROGRAMs: each producer sees only its raw two-file CUE pair.
{
  pkgs,
  bootstrapRoot,
  exporter,
}:
pkgs.lib.genAttrs
  [
    "group-open"
    "list-open"
    "list-close"
    "record-open"
    "record-close"
  ]
  (
    name:
    let
      sources = pkgs.lib.fileset.toSource {
        root = bootstrapRoot;
        fileset = pkgs.lib.fileset.unions [
          (bootstrapRoot + "/scanner-schema.cue")
          (bootstrapRoot + "/${name}.cue")
        ];
      };
    in
    pkgs.runCommand "cuestacean-delimiter-program-${name}" { } ''
      mkdir -p "$out" "$TMPDIR/delimiter-home"
      env -i PATH=/nonexistent HOME="$TMPDIR/delimiter-home" \
        ${exporter}/bin/cuestacean-spec-export --scanner-delimiter \
        ${sources}/scanner-schema.cue ${sources}/${name}.cue > "$out/${name}.json"
    ''
  )
