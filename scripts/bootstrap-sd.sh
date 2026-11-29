#!/usr/bin/env bash
# Guided Spec Kit + speckit-delivery bootstrap for Linux/macOS.
# Every install command is printed and requires confirmation unless --yes is passed.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script="$here/bootstrap_sd.py"

if command -v python3 >/dev/null 2>&1; then
  exec python3 "$script" "$@"
fi
if command -v python >/dev/null 2>&1; then
  exec python "$script" "$@"
fi
if command -v uv >/dev/null 2>&1; then
  exec uv run --python 3.11 python "$script" "$@"
fi

cat >&2 <<'EOF'
Bootstrap needs Python 3.11+ or uv.
Install uv first:
  curl -LsSf https://astral.sh/uv/install.sh | sh
Then rerun this script.
EOF
exit 1
