#!/usr/bin/env bash
set -euo pipefail

gate=${1:?absolute path to shell-quality.sh required}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
mkdir "$tmp/tree"
cd "$tmp/tree"

probe() { bash "$gate" check-snapshot; }
reject() {
  if probe > "$tmp/diagnostics" 2>&1; then
    printf 'shell-quality control unexpectedly passed: %s\n' "$1" >&2
    exit 1
  fi
  grep -F -- "$1" "$tmp/diagnostics"
  if [[ $# == 2 ]] && grep -F -- "$2" "$tmp/diagnostics"; then
    printf 'shell-quality control failed in the wrong phase\n' >&2
    exit 1
  fi
}

printf '%s\n' 'not a shell file' > notes.txt
reject 'no shell files found'
cat > 'sourced helper.sh' << 'EOF'
helper() {
  printf '%s\n' "$1"
}
EOF
cat > extensionless << 'EOF'
#!/bin/sh
printf '%s\n' "$1"
EOF
printf '%s\n' '#!/usr/bin/env bats' '@test "case" {' '  true' '}' > example.bats
probe

# Formatter-only failure, followed by restoration of the clean fixture.
printf '%s\n' 'if true; then' '  true' '  fi' > bad-format.sh
reject 'shfmt failed: ./bad-format.sh' 'shellcheck failed:'
grep -Fx '  fi' bad-format.sh # Check mode must not fix the file.
rm bad-format.sh

# Already formatted, but the unquoted argument must be diagnosed by ShellCheck.
cat > bad-lint.sh << 'EOF'
#!/usr/bin/env bash
echo $1
EOF
reject 'shellcheck failed: ./bad-lint.sh' 'shfmt failed:'
grep -F 'SC2086' "$tmp/diagnostics"
rm bad-lint.sh
probe
