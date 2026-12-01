#!/usr/bin/env bash
# Start CADCraft's MCP server over stdio, from the plugin's cadcraft_cli option, PATH, or ~/.local/bin.
set -euo pipefail
cli="${CADCRAFT_CLI:-}"
cli="${cli/#\~/$HOME}"
if [ -z "$cli" ]; then
  cli="$(command -v cadcraft-cli || true)"
fi
if [ -z "$cli" ] && [ -x "$HOME/.local/bin/cadcraft-cli" ]; then
  cli="$HOME/.local/bin/cadcraft-cli"
fi
if [ -z "$cli" ] || [ ! -x "$cli" ]; then
  echo "cadcraft: cadcraft-cli not found; set the plugin's cadcraft_cli option" >&2
  exit 1
fi
exec "$cli" mcp
