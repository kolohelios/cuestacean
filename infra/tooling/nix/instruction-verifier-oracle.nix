# Replace the original bridge in full instruction evaluation only. The
# caller's provider gates still run against the untouched bridge and providers.
{ pkgs }:
''
  stage_instruction_bridge() {
    staged_bridge="$PWD/instruction-verifier-meet.cue"
    if ! env -i HOME="$PWD/home" PATH=/nonexistent \
      ${pkgs.python3}/bin/python3 -I -B - ${../instruction-closedness-probe.py} "$bridge" "$staged_bridge" <<'PY'
  import hashlib
  from pathlib import Path
  import runpy
  import sys

  probe, source, output = map(Path, sys.argv[1:])
  with source.open('rb') as stream:
      original = stream.read(65537)
  if (len(original) > 65536 or hashlib.sha256(original).hexdigest() !=
          '73a76afcb600fe18027e9730369acb81d90adfe95782eb93875f04eb63e31228'):
      raise SystemExit('instruction verifier bridge differs from the reviewed source')
  projected = runpy.run_path(str(probe))['closed_cases'](original)
  with output.open('xb') as stream:
      stream.write(projected)
  PY
    then
      echo 'instruction verifier bridge staging failed' >&2
      exit 125
    fi
  }
  full_instruction() {
    local action=$1 operand seen=0 status
    local -a argv=()
    shift
    case "$action" in export|eval) ;; *) exit 125 ;; esac
    for operand do
      if test "$operand" = "$bridge"; then
        argv+=("$staged_bridge")
        seen=$((seen + 1))
      else
        argv+=("$operand")
      fi
    done
    if test "$seen" -ne 1 || ! test -s "$staged_bridge"; then
      echo 'instruction verifier needs exactly one original bridge operand' >&2
      exit 125
    fi
    if cue "$action" "''${argv[@]}"; then
      return 0
    else
      status=$?
      if test "$status" -ne 1; then
        echo "instruction verifier unexpected oracle status: $status" >&2
        exit 125
      fi
      return 1
    fi
  }
''
