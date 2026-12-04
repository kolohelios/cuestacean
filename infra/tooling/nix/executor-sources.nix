# The exporter reaches executor builds through explicit outputs, not its source tree.
{
  lib,
  bootstrapRoot,
  includeCli ? true,
}:
lib.fileset.toSource {
  root = bootstrapRoot;
  fileset = lib.fileset.difference (lib.fileset.fileFilter (file: !file.hasExt "md") bootstrapRoot) (
    lib.fileset.unions (
      [ (bootstrapRoot + "/spec-export") ]
      ++ lib.optionals (!includeCli) [
        (bootstrapRoot + "/executor/src/bin/cuestacean.rs")
        (bootstrapRoot + "/executor/src/bin/cuestacean")
      ]
    )
  );
}
