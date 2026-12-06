# #401: only the original left-twice assertion over selected Right DATA.
{ pkgs }:
''
  stage_right_conflict_bridge() {
    if ! env -i HOME="$PWD/home" PATH=/nonexistent \
      ${pkgs.python3}/bin/python3 -I -B - "$1" "$2" "$schema" "$operand" "$group" <<'PY'
  import hashlib
  from pathlib import Path
  import sys

  def reviewed(path, digest):
      with Path(path).open('rb') as stream:
          data = stream.read(65537)
      if len(data) > 65536 or hashlib.sha256(data).hexdigest() != digest:
          raise SystemExit(f'Right conflict input differs from the reviewed bytes: {path}')
      return data

  closed, selector, schema, operand, group = sys.argv[1:]
  projected = reviewed(closed, '74b92d1534f11ef8ca97e887e01001b204b6451b0770de3ac5525985df8e0a27')
  reviewed(selector, '82c4cb970148a503721d50ed8033b06b1d9828f32a78aa07133b6e1a74c463f4')
  reviewed(schema, '3dd6b4f094e11f59a5a9e50ab9f44b78218722e4877eb555357d4a9821728ade')
  reviewed(operand, '9e974e43fb310e89de1f17db11f2cc7ae0078e0390e8a3aa7d7b2478d26d2154')
  reviewed(group, '913a26c4ab930e0465af6dfde34415f3da811778a3d2ed26009d8a3b5c0d21b7')
  reviewed('right.json', '573ba7c2225935a463e2857cb68cd80ec6da8d820aff9d78e7b8bfdae6b72c81')
  reviewed('selected.cue', '9b6717c7988a8c095ca3de2dee2dd7f9a843f1ce6060a46ab351e9d230698f77')

  # Group has already passed its original closed Call gate. Keep its live
  # fields and operand records, but form the two-element list locally.
  ref = b'#InstructionOperandCases.cases.sum'
  anchor = b'\t\tsum: ' + ref + b'\n'
  if projected.count(anchor) != 1:
      raise SystemExit('Right conflict needs exactly one live Group sum anchor')
  call = (b'\t\tsum: close({\n\t\t\top: ' + ref + b'.op\n\t\t\tpath: ' + ref +
          b'.path\n\t\t\targs: [' + ref + b'.args[0], ' + ref + b'.args[1]]\n\t\t})\n')
  with Path('instruction-right-field-conflict.cue').open('xb') as stream:
      stream.write(projected.replace(anchor, call, 1))
  PY
    then
      echo 'Right conflict bridge staging failed' >&2
      exit 125
    fi
  }
''
