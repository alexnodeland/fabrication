# fabrication

A Claude Code plugin marketplace for **3D modeling and 3D printing with Claude**. Its one plugin,
`fabrication`, carries the whole job:

- designing a part in FreeCAD from code;
- checking its fits;
- slicing it;
- printing it on a Bambu Lab printer through Bambu Studio, with a person's go for every print.

## Install

```sh
claude plugin marketplace add <path-or-github-url-of-this-repo>
claude plugin install fabrication@fabrication
```

Or from inside Claude Code: `/plugin marketplace add …`, then `/plugin install fabrication@fabrication`.

## What's in the plugin

### MCP servers

| Server | What it does | Needs |
|--------|--------------|-------|
| `bambu-studio` | Drives Bambu Studio on macOS ([bambu-studio-mcp](https://github.com/alexnodeland/bambu-studio-mcp)). It opens, slices, previews and sends a plate, reads the printer's status, and grabs its camera. | Bambu Studio, plus Accessibility and Screen Recording for the app running Claude. |
| `freecad` | Drives a running FreeCAD (freecad-mcp 0.1.27): create, edit and inspect objects, run Python, take a view. | FreeCAD open with the MCP add-on's server running, and `uv`. |
| `cadcraft` | 2D/3D drafting with AutoCAD-style commands. | `cadcraft-cli`. |
| `blender` | Blender Lab's official server ([blender_mcp](https://projects.blender.org/lab/blender_mcp) 1.0.3): Blender's Python API docs, scenes and meshes in a background Blender, and, with Blender open, its scene, screenshots and thumbnail renders. | Blender 5.1 or later and `uv`; the live tools need Blender open with its MCP add-on. |

Options, set with `/plugin configure fabrication` inside Claude Code, or by piping a JSON object to
`claude plugin configure fabrication --values-stdin`. Both can stay blank:

- **`bambu_studio_mcp_dir`:** a local built checkout of bambu-studio-mcp. Blank uses the published package.
- **`cadcraft_cli`:** the path of `cadcraft-cli`. Blank looks it up on PATH and in `~/.local/bin`.
- **`blender_path`:** the Blender the `blender` server runs in the background. Blank looks for `blender` on PATH,
  then Homebrew's and `/Applications/Blender.app`.

**Updating `bambu-studio`.** A running server keeps the version it started with, and `/reload-plugins`
doesn't restart it. To move to a new release: `/mcp` in Claude Code, `plugin:fabrication:bambu-studio`,
Reconnect. Agents check whether it's needed with `scripts/bambu_studio_mcp_update.py` (the
`fabrication-doctor` skill) and then ask you.

### Skills

| Stage | Skill | For |
|-------|-------|-----|
| Design | `measure-from-photos` | Dimensions without calipers: from product photos, others' models, drawings. |
| | `freecad-build` | A parametric, headless FreeCAD `build.py`: named parameters, checks, STL and STEP, coupons. |
| | `remix-a-model` | Rebuilding someone's 3MF or STL parametrically, proven solid for solid, then changing it. |
| | `design-for-fdm` | Overhangs, gussets, teardrop holes, orientation, walls, bed fit. |
| | `fits-and-tolerances` | Clearances that print, and test pieces before the big print. |
| | `mechanisms` | Clasps, snap fits, hinges, detents, with strain and force estimates. |
| | `boxes-and-enclosures` | Lids, lips, friction fits, sizing for the real contents. |
| | `gridfinity` | The standard's real dimensions, bins and baseplates. |
| | `render-and-review` | Blender renders, exploded and section views, looked at before printing; the Blender API and scenes through the `blender` server. |
| Slice | `bambu-cli-slicing` | Time and grams from Bambu Studio's command-line slicer, and plate layouts. |
| | `keep-project-settings` | Making Bambu Studio keep a sliced project's settings when it opens the file. |
| | `ams-and-colour` | Which AMS slot feeds which filament, and why. |
| | `materials-and-plates` | Plate types and temperatures, and materials. |
| Print | `print-a-plate` | Open, slice, preview, the person's go, send, confirm. |
| | `watch-a-print` | The first layers, through status and the camera. |
| | `fix-a-print` | First-layer adhesion, stringing, warping, spaghetti. |
| Run | `maker-project` | Starting a project folder that stays reproducible. |
| | `fabrication-doctor` | Checking the whole setup: apps, permissions, MCP servers. |

### Safety

- **Printing needs a person.** `bambu_send` is marked so that Claude Code asks you before every send, in
  every permission mode, with no "don't ask again", on Remote Control too, so you can approve from your
  phone. The prompt shows the whole job, and the send refuses unless Bambu Studio's dialog shows exactly
  that.
- **Agents can't bypass that.** No agent can answer Claude Code's prompt, and the plugin's hook refuses
  agent commands that would skip a confirmation (`--yes`, or the server's confirmation settings).
- **The skills ask first.** They ask for the person's go and their word that the bed is clear before
  every print.

## Develop

`make check` runs all of these:

- Claude Code's `claude plugin validate` on the marketplace and every plugin;
- the skills check (`scripts/check_skills.py`);
- ShellCheck and shfmt, ruff, actionlint, markdownlint;
- the unit tests for the hooks, launchers and helper scripts.

See [AGENTS.md](AGENTS.md).

## License

[MIT](LICENSE)

Bambu Lab and Bambu Studio are trademarks of Bambu Lab. This project is not affiliated with or endorsed by
Bambu Lab.
