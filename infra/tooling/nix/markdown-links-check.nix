# Check Markdown links using document contents and a separate target-path inventory.
{
  pkgs,
  root,
  checker,
}:
let
  markdown = pkgs.lib.fileset.toSource {
    inherit root;
    fileset = pkgs.lib.fileset.fileFilter (file: file.hasExt "md") root;
  };
  paths = pkgs.writeText "markdown-target-paths.json" (
    builtins.toJSON (
      map (path: pkgs.lib.removePrefix "${toString root}/" (toString path)) (pkgs.lib.fileset.toList root)
    )
  );
in
pkgs.runCommand "cuestacean-markdown-links" { } ''
  ${pkgs.python3}/bin/python3 -I -B ${checker} ${markdown} ${paths}
  touch "$out"
''
