# fabrication's documentation

These pages are for people using the `fabrication` plugin, and for anyone deciding whether to. They're plain Markdown,
written to be read on GitHub. The [README](../README.md) is the short version; working on the plugin itself is in
[CONTRIBUTING.md](../CONTRIBUTING.md).

| Page | What's there |
|---|---|
| [Getting started](getting-started.md) | Install the marketplace and the plugin, set up what each MCP server needs, set the options, and run the doctor |
| [Skills](skills.md) | All 18 skills, by stage: when each one starts, what it produces, and which servers and scripts it uses |
| [Servers](servers.md) | The four MCP servers: their tools, what they need, where they come from, their pins, and how to update them |
| [Printing safely](printing-safely.md) | Every check between "print this" and a running print, and what has run on a real print so far |
| [A first project](a-first-project.md) | A walkthrough from an idea to a printed part, through every stage |
| [Helper scripts](helper-scripts.md) | The preset flattener, the project-settings fixer, the update check, and the tools that measure and render someone else's model, with their usage |
| [Troubleshooting](troubleshooting.md) | Servers that won't connect, add-ons, permissions, duplicate tools, slicer traps, error codes |

Start with [getting started](getting-started.md), then [a first project](a-first-project.md). Before your first print,
read [printing safely](printing-safely.md).

## Where things are

| Path | What it is |
|---|---|
| `.claude-plugin/marketplace.json` | The marketplace, which lists the one plugin |
| `plugins/fabrication/.claude-plugin/plugin.json` | The plugin's manifest and its options |
| `plugins/fabrication/.mcp.json` | The four MCP servers, each started by a launcher in `scripts/` |
| `plugins/fabrication/skills/` | One folder per skill: `SKILL.md`, and `references/` and `templates/` where it has them |
| `plugins/fabrication/hooks/` | The print guard |
| `plugins/fabrication/scripts/` | The launchers (`run-*.sh`), the `bambu-studio` server's supervisor and the helper scripts |
| `docs/assets/readme/` | The README's images |

These pages describe the plugin as it is on `main`. When a skill, a server or an option changes, the page that
describes it changes in the same commit.
