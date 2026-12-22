#!/usr/bin/env bash
# Guided Spec Kit + speckit-delivery bootstrap for Linux/macOS.
# Every install command is printed and requires confirmation unless --yes is passed.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script="$here/bootstrap_sd.py"

for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 &&
    "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
    exec "$candidate" "$script" "$@"
  fi
done
doctor=false
dry_run=false
uv_path="${SPECKIT_DELIVERY_UV:-uv}"
uv_from_env="${SPECKIT_DELIVERY_UV:-}"
for ((i = 1; i <= $#; i++)); do
  argument="${!i}"
  case "$argument" in
    --doctor) doctor=true ;;
    --dry-run) dry_run=true ;;
    --uv) ((i += 1)); uv_path="${!i-}"; uv_from_env= ;;
    --uv=*) uv_path="${argument#--uv=}"; uv_from_env= ;;
  esac
done
if [[ -n "$uv_from_env" ]]; then
  case "$uv_path" in
    '~/'*) uv_path="$HOME/${uv_path#\~/}" ;;
    /*) ;;
    *) printf '%s\n' 'SPECKIT_DELIVERY_UV must be an absolute path or a path starting with ~/.' >&2; exit 1 ;;
  esac
fi

if "$doctor"; then
  if command -v "$uv_path" >/dev/null 2>&1 &&
    interpreter="$("$uv_path" --offline --no-cache python find --no-project --no-python-downloads '>=3.11')" &&
    [[ -n "$interpreter" ]]; then
    exec "$interpreter" "$script" "$@"
  fi
  printf '%s\n' 'Doctor requires an existing Python 3.11+ installation. No interpreter was downloaded.' >&2
  exit 1
fi
if command -v "$uv_path" >/dev/null 2>&1; then
  if "$dry_run"; then
    echo 'No usable Python 3.11+ found. Would run (may download Python):'
    printf '  %q' "$uv_path" run --python 3.11 python "$script" "$@"
    printf '\n'
    exit 0
  fi
  exec "$uv_path" run --python 3.11 python "$script" "$@"
fi

cat >&2 <<'EOF'
Bootstrap needs Python 3.11+ or uv.
Install uv first:
  curl -LsSf https://astral.sh/uv/install.sh | sh
Then rerun this script.
EOF
exit 1
