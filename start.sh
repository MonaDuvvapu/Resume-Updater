#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BOOTSTRAP="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BOOTSTRAP="python"
else
  echo "Python 3 is required but was not found in PATH."
  exit 1
fi

if [[ ! -d .venv ]]; then
  "$PYTHON_BOOTSTRAP" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
python -m pip install -e . >/dev/null

if [[ ! -f config/config.json && -t 0 ]]; then
  python scripts/init_project.py --interactive
else
  python scripts/init_project.py
fi
python scripts/cli.py validate
python scripts/cli.py build

cat <<'EOF'

Resume Pointers is initialized.

Useful next commands:
  source .venv/bin/activate
  python scripts/init_project.py --interactive --reconfigure
  python scripts/cli.py show-source-paths
  python scripts/cli.py summary
  python scripts/cli.py list-checkpoints
  python scripts/cli.py import-source codex
  python scripts/mcp_server.py

EOF
