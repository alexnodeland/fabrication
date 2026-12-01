#!/usr/bin/env bash
# PreToolUse (Bash): a print is sent only after a person confirms it. Through the plugin's MCP server,
# Claude Code itself asks the person before every bambu_send. From the shell, bambu-studio-mcp asks in a
# native dialog; `--yes`, BAMBU_STUDIO_MCP_ALLOW_UNCONFIRMED and BAMBU_STUDIO_MCP_CONFIRM turn that dialog
# off, and are for a person to set, not an agent. Exit 2 refuses the command and tells Claude why.
set -u
cmd="$(python3 -I -c 'import json, sys; print(json.load(sys.stdin).get("tool_input", {}).get("command", ""))' 2>/dev/null || true)"
if printf '%s' "$cmd" | grep -Eq 'BAMBU_STUDIO_MCP_(ALLOW_UNCONFIRMED|CONFIRM)|bambu-studio-mcp[^|;&]*[[:space:]]send[[:space:]][^|;&]*--yes|bin\.(js|ts)[^|;&]*[[:space:]]send[[:space:]][^|;&]*--yes'; then
  echo "A print is sent only after the person confirms it: use the bambu_send tool (Claude Code asks them), or run send without --yes so they click Send in the Mac's confirmation dialog, or ask them to run it." >&2
  exit 2
fi
exit 0
