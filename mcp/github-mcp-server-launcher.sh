#!/bin/bash
set -euo pipefail
if [[ -z "${GITHUB_PERSONAL_ACCESS_TOKEN:-}" ]]; then
  if command -v gh >/dev/null 2>&1; then
    export GITHUB_PERSONAL_ACCESS_TOKEN="$(gh auth token 2>/dev/null || true)"
  fi
fi
exec "$HOME/.local/bin/github-mcp-server" stdio "$@"