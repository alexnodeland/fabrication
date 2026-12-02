# The `.claude/` layer

What Claude Code loads in this repository, beside [`CLAUDE.md`](../CLAUDE.md).

| Path | What it does |
|------|--------------|
| `settings.json` | Adds the [fabrication](https://github.com/alexnodeland/fabrication) marketplace and turns its plugin on: the skills for Gridfinity, FreeCAD builds, fits, slicing and printing, and the Bambu Studio and FreeCAD servers. Lets the `make` targets, ruff, shellcheck and read-only git run without asking; refuses force pushes |
| `skills/add-a-part/` | How to add a bin size or an X2D part here: the build, its checks, the standards, the docs, its entry on the website, what gets committed |

Claude Code asks once whether to trust a repository's marketplace and plugin; the plugin's own options (a local
bambu-studio-mcp checkout, the Blender path) are each person's, in their own settings.
