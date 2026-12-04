#!/usr/bin/env bash
set -euo pipefail

fail() {
  printf 'shell-quality: %s\n' "$*" >&2
  exit 1
}

[[ $# == 1 ]] || fail 'usage: shell-quality.sh {check|format|check-snapshot}'
mode=$1
case $mode in
check | format)
  root=$(jj workspace root)
  cd -- "$root"
  ;;
check-snapshot) ;; # Nix source snapshot; CI supplies a Git-backed flake.
*) fail "unknown mode: $mode" ;;
esac

command -v shfmt > /dev/null || fail 'shfmt is required'
fmt_mode=-d
if [[ $mode == format ]]; then
  fmt_mode=-w
else
  command -v shellcheck > /dev/null || fail 'shellcheck is required'
fi

manifest=$(mktemp)
trap 'rm -f -- "$manifest"' EXIT
if [[ $mode == check-snapshot ]]; then
  find . \( -name .git -o -name .jj \) -prune -o \( -type f -o -type l \) -print0 > "$manifest"
else
  jj --color=never file list -T '"./" ++ path.display() ++ "\0"' > "$manifest"
fi

count=0 failed=0
# Accept both direct interpreters and /usr/bin/env (including env -S).
shebang='^#![[:blank:]]*([^[:blank:]]*/)?(env[[:blank:]]+(-S[[:blank:]]+)?)?([^/[:blank:]]+)([[:blank:]]|$)'
unset SHELLCHECK_OPTS
while IFS= read -r -d '' path; do
  case $path in
  *.sh | *.bash | *.bats | */.envrc) default_dialect=bash ;;
  *.dash) default_dialect=posix ;;
  *.ash | *.zsh | *.ksh | *.mksh | *.fish | *.csh | *.tcsh) default_dialect=unsupported ;;
  *) default_dialect= ;;
  esac
  if [[ -L $path || ! -f $path ]]; then
    [[ -z $default_dialect ]] || fail "not a regular shell file: $path"
    continue
  fi
  [[ -r $path ]] || fail "cannot read: $path"
  interpreter='' first_line=''
  IFS= read -r -n 256 first_line < "$path" || : # A final line need not have a newline.
  if [[ $first_line =~ $shebang ]]; then
    interpreter=${BASH_REMATCH[4]}
  fi
  dialect=$default_dialect
  case $interpreter in
  sh | dash) dialect=posix ;;
  bash | bats) dialect=$interpreter ;;
  ash | busybox | ksh | mksh | zsh | fish | csh | tcsh) dialect=unsupported ;;
  esac
  if [[ $path == *.bats && $dialect != unsupported ]]; then dialect=bats; fi
  lint_dialect=bash
  case $dialect in
  '') continue ;;
  posix) lint_dialect='sh' ;;
  unsupported) fail "unsupported shell dialect: $path" ;;
  esac
  ((count += 1))
  if ! shfmt -ln "$dialect" -i 2 -sr "$fmt_mode" "$path"; then
    printf 'shell-quality: shfmt failed: %q\n' "$path" >&2
    failed=1
  fi
  if [[ $mode != format ]] && ! shellcheck --norc -x -P SCRIPTDIR -s "$lint_dialect" "$path"; then
    printf 'shell-quality: shellcheck failed: %q\n' "$path" >&2
    failed=1
  fi
done < "$manifest"
((count > 0)) || fail 'no shell files found'
((failed == 0)) || exit 1
printf 'shell-quality: %s passed (%d shell files)\n' "$mode" "$count"
