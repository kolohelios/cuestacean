# Verification-only adapter for the candidate's explicit Pratt schema meet.
# Run the stage and the oracle separately so a staging error cannot masquerade
# as a schema rejection inside the calling recipe's `if` or export pipeline.
{ pkgs, stage }:
''
  candidate_pratt() {
    local action=$1 selected=$2 status
    shift 2
    if ! env -i HOME="$PWD/home" PATH=/nonexistent \
      ${pkgs.python3}/bin/python3 -I -B ${stage} ${../pratt-raw-probe.py} \
      pratt-verifier-meet.cue ${../pratt-raw-probe/slots.cue} "$bridge" "$selected" "$@"; then
      echo 'Pratt verifier staging failed' >&2
      exit 125
    fi
    if cue "$action" "$schema" pratt-verifier-meet.cue; then
      return 0
    else
      status=$?
      if test "$status" -ne 1; then
        echo "Pratt verifier unexpected oracle status: $status" >&2
        exit 125
      fi
      return 1
    fi
  }
''
