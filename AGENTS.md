# fabrication: context for coding agents

A Claude Code plugin marketplace with one plugin, `fabrication`, for 3D modeling and 3D printing.

## Map

| Path | What it is |
| --- | --- |
| `.claude-plugin/marketplace.json` | The marketplace: lists the plugins under `plugins/` and their versions. |
| `plugins/fabrication/.claude-plugin/plugin.json` | The plugin's manifest and its options (`userConfig`). |
| `plugins/fabrication/.mcp.json` | Its MCP servers: `bambu-studio`, `freecad`, `cadcraft`, `blender`. |
| `plugins/fabrication/scripts/` | The MCP launchers (`run-*.sh`) and the helper scripts the skills run. |
| `plugins/fabrication/hooks/` | `guard-print.sh`: refuses agent commands that skip a person's confirmation of a print. |
| `plugins/fabrication/skills/<name>/` | One skill each: `SKILL.md`, optional `references/` and `templates/`. |
| `scripts/check_skills.py` | The skills check: frontmatter, length, references, cross-links, versions. |
| `tests/` | Unit tests (stdlib unittest) for the hooks, launchers and helper scripts. |

## Rules

1. **`make check` before every commit.** It runs `claude plugin validate`, the skills check, ShellCheck and
   shfmt, ruff, actionlint, markdownlint and the tests.
2. **A skill is short and concrete.**
   - Frontmatter `name` matches the folder; the `description` says what it does and when to use it.
   - At most 200 lines; detail goes in `references/`.
   - Real numbers from real prints; name sibling skills in backticks.
3. **Printing needs a person.** No skill, script or hook may send a print without the person's go and their
   word that the bed is clear. Never weaken `guard-print.sh`.
4. **Nothing private in git.** Captures of a real machine (printer names, camera frames, paths) stay in
   `local/`, which is gitignored.
5. **Version bumps go in pairs.** A plugin's version in `plugin.json` and its entry in `marketplace.json`
   change together; the skills check enforces it.
6. **Commits are Conventional Commits.**
