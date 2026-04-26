#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

python3 scripts/init_project.py
python3 scripts/cli.py validate
python3 scripts/cli.py build

cat <<'EOF'

Resume Pointers is initialized.

Useful next commands:
  python3 scripts/cli.py show-source-paths
  python3 scripts/cli.py summary
  python3 scripts/cli.py list-checkpoints
  python3 scripts/cli.py import-source codex
  python3 scripts/mcp_server.py

EOF
