# fabrication: context for coding agents

A Claude Code plugin marketplace with one plugin, `fabrication`, for 3D modeling and 3D printing: 18 skills, four MCP
servers and a print guard. People read the [README](README.md) and [`docs/`](docs/README.md); contributors read
[CONTRIBUTING.md](CONTRIBUTING.md). This file is the short version for agents.

## Map

| Path | What it is |
| --- | --- |
| `.claude-plugin/marketplace.json` | The marketplace: its own version, and the plugins under `plugins/` with theirs. |
| `plugins/fabrication/.claude-plugin/plugin.json` | The plugin's manifest and its options (`userConfig`). |
| `plugins/fabrication/.mcp.json` | Its MCP servers: `bambu-studio`, `freecad`, `cadcraft`, `blender`. |
| `plugins/fabrication/scripts/` | The MCP launchers (`run-*.sh`), the bambu-studio server's supervisor (`mcp-supervisor.mjs`) and the helper scripts the skills run. |
| `plugins/fabrication/hooks/` | `guard-print.sh`: refuses agent commands that skip a person's confirmation of a print. |
| `plugins/fabrication/skills/<name>/` | One skill each: `SKILL.md`, optional `references/` and `templates/`. |
| `plugins/fabrication/README.md` | The plugin's own short README; it travels with the installed plugin, so its links are absolute. |
| `scripts/check_skills.py` | The skills check: frontmatter, length, references, cross-links, versions. |
| `tests/` | Unit tests (stdlib unittest) for the hooks, launchers, the supervisor (run by Node against a fake MCP server) and helper scripts. |
| `README.md` | The front door: what's inside, quick start, options, updating, how it's built. |
| `docs/` | The user docs, plain Markdown read on GitHub: getting started, skills, servers, printing safely, a first project, helper scripts, troubleshooting. |
| `docs/assets/readme/` | The README's hero, light and dark: static SVG. |
| `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `NOTICE` | Contributing, reporting a vulnerability, conduct, and the third-party servers with their licenses. |
| `.github/` | The CI workflow (`make check`), the issue forms and the pull request template. |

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
   `local/`, which is gitignored. The same goes for the docs: no printer names, home paths or household details.
5. **Versions move together.** A plugin's version in `plugin.json`, its entry in `marketplace.json` and the
   marketplace's own version change together; the skills check enforces the first two. People get a change only
   when the version moves.
6. **Commits are Conventional Commits.**
7. **The docs follow the code, in the same commit.** A change to a skill, a server, an option, a launcher or a helper
   script updates what describes it: the README's tables, `docs/skills.md`, `docs/servers.md`,
   `docs/getting-started.md`, `docs/helper-scripts.md`, and `NOTICE` for a server's source or license. The skills and
   servers counts appear in the README's badges and tables, `plugins/fabrication/README.md`, `docs/` and this file.
8. **Claims in the docs are checked against the files**, and against a third party's own source for its versions and
   licenses. What can't be verified stays out.
