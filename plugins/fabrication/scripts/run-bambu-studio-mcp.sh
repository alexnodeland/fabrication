#!/usr/bin/env bash
# Start the bambu-studio-mcp server over stdio: from a local, built checkout when the plugin's
# bambu_studio_mcp_dir option names one, otherwise the published package through npx.
set -euo pipefail
dir="${BAMBU_STUDIO_MCP_DIR:-}"
dir="${dir/#\~/$HOME}"
if [ -n "$dir" ]; then
  if [ ! -f "$dir/dist/bin.js" ]; then
    echo "bambu-studio-mcp: no build at $dir/dist/bin.js; run \`make build\` there" >&2
    exit 1
  fi
  exec node "$dir/dist/bin.js" serve
fi
exec npx -y bambu-studio-mcp@0 serve
