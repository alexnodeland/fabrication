# The `.claude/` layer

What Claude Code loads in this repository, beside [`CLAUDE.md`](../CLAUDE.md).

| Path | What it does |
|------|--------------|
| `settings.json` | Adds this repository's marketplace (as released on GitHub) and turns its fabrication plugin on: the skills for Gridfinity, FreeCAD builds, fits, slicing and printing, and the Bambu Studio and FreeCAD servers. Lets the `make` targets, ruff, shellcheck and read-only git run without asking (not `make models-publish`, which publishes a release); refuses force pushes. To try skills from this checkout before a release: `claude --plugin-dir plugins/fabrication` |
| `skills/add-a-part/` | How to add a model here: the build, its checks, the standards, the docs, its entry on the website, its files published |

Claude Code asks once whether to trust a repository's marketplace and plugin; the plugin's own options (a local
bambu-studio-mcp checkout, the Blender path) are each person's, in their own settings.
