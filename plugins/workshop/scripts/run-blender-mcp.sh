#!/usr/bin/env bash
# Start Blender Lab's official MCP server (https://projects.blender.org/lab/blender_mcp) over stdio, pinned to
# a commit. Its Python package is named blender-mcp, like an unrelated server on PyPI, so it is never run by
# name: always from this source. It reaches a running Blender through the MCP add-on (localhost:9876), and
# runs Blender in the background for its *_for_cli tools: the plugin's blender_path option, else blender on
# PATH, else the usual install places.
set -euo pipefail
# v1.0.3, released 2026-09-11.
SOURCE="git+https://projects.blender.org/lab/blender_mcp.git@2cea8d566dde07fbac28a61d698909d69724e853#subdirectory=mcp"

blender="${BLENDER_MCP_BLENDER:-}"
blender="${blender/#\~/$HOME}"
if [ -z "$blender" ]; then
  for candidate in "$(command -v blender || true)" /opt/homebrew/bin/blender /Applications/Blender.app/Contents/MacOS/Blender; do
    if [ -n "$candidate" ] && [ -x "$candidate" ]; then
      blender="$candidate"
      break
    fi
  done
fi
if [ -n "$blender" ]; then
  if [ ! -x "$blender" ]; then
    echo "blender: no Blender at $blender; fix the plugin's blender_path option" >&2
    exit 1
  fi
  export BLENDER_PATH="$blender"
else
  echo "blender: Blender not found; the *_for_cli tools need it (set the plugin's blender_path option)" >&2
fi

uv="$(command -v uv || true)"
for candidate in "$HOME/.local/bin/uv" /opt/homebrew/bin/uv; do
  if [ -z "$uv" ] && [ -x "$candidate" ]; then
    uv="$candidate"
  fi
done
if [ -z "$uv" ]; then
  echo "blender: uv not found; install it (https://docs.astral.sh/uv/)" >&2
  exit 1
fi
# `uv tool run`, not `uvx`: a version manager's uvx shim can run plain uv, which rejects --from.
exec "$uv" tool run --from "$SOURCE" blender-mcp
