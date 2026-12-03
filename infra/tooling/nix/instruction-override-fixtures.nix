# Raw context overrides shared by instruction verifiers, not native producers.
{ lib, validRoot }:
lib.fileset.toSource {
  root = validRoot;
  fileset = lib.fileset.unions [
    (validRoot + "/lowering-left-twice.cue")
    (validRoot + "/lowering-reverse.cue")
  ];
}
