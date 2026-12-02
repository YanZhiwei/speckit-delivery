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
if command -v uv >/dev/null 2>&1; then
  for argument in "$@"; do
    if [[ "$argument" == --dry-run ]]; then
      echo 'No usable Python 3.11+ found. Would run (may download Python):'
      printf '  %q' uv run --python 3.11 python "$script" "$@"
      printf '\n'
      exit 0
    fi
  done
  exec uv run --python 3.11 python "$script" "$@"
fi

cat >&2 <<'EOF'
Bootstrap needs Python 3.11+ or uv.
Install uv first:
  curl -LsSf https://astral.sh/uv/install.sh | sh
Then rerun this script.
EOF
exit 1
