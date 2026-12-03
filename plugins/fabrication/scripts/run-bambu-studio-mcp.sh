#!/usr/bin/env bash
# Start the bambu-studio-mcp server over stdio: from a local, built checkout when the plugin's
# bambu_studio_mcp_dir option names one, otherwise the published package through npx.
#
# The server runs under mcp-supervisor.mjs, which holds Claude Code's connection for the whole session, so a new
# release can replace the server without a reconnect: SIGHUP to the supervisor restarts the server, and
# bambu_studio_mcp_update.py --prepare sends it. The environment, BAMBU_STUDIO_MCP_* included, reaches the server
# unchanged. FABRICATION_MCP_SUPERVISOR=0 runs the server without the supervisor.
set -euo pipefail
dir="${BAMBU_STUDIO_MCP_DIR:-}"
dir="${dir/#\~/$HOME}"
if [ -n "$dir" ]; then
  if [ ! -f "$dir/dist/bin.js" ]; then
    echo "bambu-studio-mcp: no build at $dir/dist/bin.js; run \`make build\` there" >&2
    exit 1
  fi
  server=(node "$dir/dist/bin.js" serve)
else
  server=(npx -y bambu-studio-mcp@0 serve)
fi
if [ "${FABRICATION_MCP_SUPERVISOR:-1}" = 0 ]; then
  exec "${server[@]}"
fi
if ! command -v node >/dev/null 2>&1; then
  echo "bambu-studio-mcp: node not found; install Node.js 20 or later" >&2
  exit 1
fi
# The state folder goes on the supervisor's command line, where the update script reads it from ps.
tmp="${TMPDIR:-/tmp}"
exec node "$(dirname "$0")/mcp-supervisor.mjs" --name bambu-studio --state-dir "${tmp%/}/fabrication-mcp-$(id -u)" \
  -- "${server[@]}"
