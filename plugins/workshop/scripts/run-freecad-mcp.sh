#!/usr/bin/env bash
# Start freecad-mcp over stdio. It talks to a running FreeCAD through the FreeCADMCP add-on's RPC server
# (port 9875); without it the server runs but its tools fail.
set -euo pipefail
uv="$(command -v uv || true)"
for candidate in "$HOME/.local/bin/uv" /opt/homebrew/bin/uv; do
  if [ -z "$uv" ] && [ -x "$candidate" ]; then
    uv="$candidate"
  fi
done
if [ -z "$uv" ]; then
  echo "freecad: uv not found; install it (https://docs.astral.sh/uv/)" >&2
  exit 1
fi
# `uv tool run`, not `uvx`: a version manager's uvx shim can run plain uv, which rejects uvx's arguments.
exec "$uv" tool run freecad-mcp==0.1.27
